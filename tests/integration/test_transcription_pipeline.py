"""Integration tests for complete transcription pipeline"""

import pytest
import ffmpeg
from pathlib import Path
import time

from src.clipper.processors.extractor import VideoExtractor
from src.clipper.processors.transcription import TranscriptionService
from src.clipper.storage.manager import StorageManager
from src.clipper.config.manager import APIConfig, ProcessingConfig
from src.clipper.core.models import Transcript


@pytest.fixture
def integration_video(temp_dir):
    """Generate a longer test video for integration testing"""
    video_path = temp_dir / "integration_test.mp4"
    
    # Generate a 30-second test video with audio
    try:
        video_stream = ffmpeg.input('testsrc=duration=30:size=1280x720:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=30', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', t=30, preset='ultrafast')
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available: {e}")
    
    return video_path


@pytest.fixture
def integration_config():
    """Configuration for integration tests"""
    return {
        'api': APIConfig(
            gemini_api_key="test-api-key",
            whisper_model="tiny",
            whisper_device="cpu",
            whisper_compute_type="int8"
        ),
        'processing': ProcessingConfig()
    }


def test_full_transcription_pipeline(integration_video, temp_dir, integration_config):
    """Test complete pipeline from video to transcript"""
    # Setup components
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    # Step 1: Extract audio
    audio_path = extractor.extract_audio(integration_video)
    assert audio_path.exists()
    assert audio_path.suffix == ".wav"
    
    # Step 2: Transcribe
    transcript = transcription.transcribe(audio_path, use_cache=True)
    
    # Verify complete transcript
    assert isinstance(transcript, Transcript)
    assert transcript.duration > 0
    assert isinstance(transcript.segments, list)
    assert transcript.video_id is not None
    assert transcript.language is not None
    
    # Step 3: Verify cache was populated
    video_hash = transcription._hash_file(audio_path)
    cached = storage.get_cached_transcript(video_hash)
    assert cached is not None
    assert cached.video_id == transcript.video_id


def test_pipeline_with_cache_hit(integration_video, temp_dir, integration_config):
    """Test pipeline uses cache on second run"""
    # Setup
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    # Extract audio
    audio_path = extractor.extract_audio(integration_video)
    
    # First transcription
    start1 = time.time()
    transcript1 = transcription.transcribe(audio_path, use_cache=True)
    elapsed1 = time.time() - start1
    
    # Second transcription (should use cache)
    start2 = time.time()
    transcript2 = transcription.transcribe(audio_path, use_cache=True)
    elapsed2 = time.time() - start2
    
    # Verify cache was used (much faster)
    assert elapsed2 < elapsed1 / 2  # At least 2x faster
    assert transcript1.video_id == transcript2.video_id
    assert len(transcript1.segments) == len(transcript2.segments)


def test_pipeline_with_invalid_video(temp_dir, integration_config):
    """Test pipeline fails gracefully with invalid video"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    
    # Create invalid video file
    invalid_video = temp_dir / "invalid.mp4"
    invalid_video.write_text("This is not a video")
    
    # Should fail during audio extraction
    with pytest.raises(Exception):  # VideoExtractionError
        extractor.extract_audio(invalid_video)


def test_pipeline_preserves_video_metadata(integration_video, temp_dir, integration_config):
    """Test that video metadata is correctly extracted and preserved"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    # Get video info
    video_info = extractor.get_video_info(integration_video)
    assert video_info.duration == pytest.approx(30.0, abs=1.0)
    assert video_info.width == 1280
    assert video_info.height == 720
    
    # Extract and transcribe
    audio_path = extractor.extract_audio(integration_video)
    transcript = transcription.transcribe(audio_path)
    
    # Transcript duration should roughly match video duration
    assert transcript.duration == pytest.approx(video_info.duration, abs=2.0)


def test_pipeline_handles_multiple_videos(temp_dir, integration_config):
    """Test pipeline can process multiple videos sequentially"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    transcripts = []
    
    # Create and process 3 different videos
    for i in range(3):
        video_path = temp_dir / f"video_{i}.mp4"
        
        try:
            # Generate unique video (different duration/frequency)
            duration = 10 + (i * 5)  # 10s, 15s, 20s
            frequency = 440 + (i * 100)  # Different frequencies
            
            video_stream = ffmpeg.input(f'testsrc=duration={duration}:size=640x480:rate=30', f='lavfi')
            audio_stream = ffmpeg.input(f'sine=frequency={frequency}:duration={duration}', f='lavfi')
            (
                ffmpeg
                .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', t=duration, preset='ultrafast')
                .overwrite_output()
                .run(quiet=True)
            )
        except (ffmpeg.Error, FileNotFoundError):
            pytest.skip("FFmpeg not available")
        
        # Process video
        audio_path = extractor.extract_audio(video_path)
        transcript = transcription.transcribe(audio_path)
        transcripts.append(transcript)
    
    # Verify all transcripts are different
    assert len(transcripts) == 3
    assert len(set(t.video_id for t in transcripts)) == 3  # All unique IDs


def test_pipeline_cleanup(integration_video, temp_dir, integration_config):
    """Test that temporary files can be cleaned up"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    # Process video
    audio_path = extractor.extract_audio(integration_video)
    transcript = transcription.transcribe(audio_path)
    
    # Verify audio file exists
    assert audio_path.exists()
    
    # Clean up audio file
    audio_path.unlink()
    
    # Transcript should still be cached
    video_hash = transcription._hash_file_from_video(integration_video)
    # Note: This would require implementing a method to hash from video path
    # For now, we can verify cache independently


def test_pipeline_with_language_detection(integration_video, temp_dir, integration_config):
    """Test pipeline with automatic language detection"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    # Extract audio
    audio_path = extractor.extract_audio(integration_video)
    
    # Transcribe with auto language detection
    transcript_auto = transcription.transcribe(audio_path, language=None, use_cache=False)
    
    # Transcribe with explicit language
    transcript_en = transcription.transcribe(audio_path, language='en', use_cache=False)
    
    # Both should succeed
    assert isinstance(transcript_auto, Transcript)
    assert isinstance(transcript_en, Transcript)
    assert transcript_en.language == 'en'


def test_pipeline_end_to_end_timing(integration_video, temp_dir, integration_config):
    """Test complete pipeline timing for performance baseline"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    # Measure complete pipeline
    start = time.time()
    
    # Extract audio
    audio_path = extractor.extract_audio(integration_video)
    
    # Transcribe
    transcript = transcription.transcribe(audio_path, use_cache=False)
    
    elapsed = time.time() - start
    
    # For a 30-second video with tiny model on CPU, should complete in reasonable time
    # This is a baseline - actual performance may vary
    assert elapsed < 60  # Should complete within 1 minute for 30s video
    
    # Verify output
    assert isinstance(transcript, Transcript)
    assert transcript.duration > 0


@pytest.mark.slow
def test_pipeline_with_longer_video(temp_dir, integration_config):
    """Test pipeline with a longer video (2 minutes)"""
    video_path = temp_dir / "long_video.mp4"
    
    # Generate 2-minute video
    try:
        video_stream = ffmpeg.input('testsrc=duration=120:size=1280x720:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=120', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', t=120, preset='ultrafast')
            .overwrite_output()
            .run(quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError):
        pytest.skip("FFmpeg not available or too slow")
    
    # Process
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    extractor = VideoExtractor(integration_config['processing'])
    transcription = TranscriptionService(integration_config['api'], storage)
    
    audio_path = extractor.extract_audio(video_path)
    transcript = transcription.transcribe(audio_path)
    
    # Verify
    assert isinstance(transcript, Transcript)
    assert transcript.duration == pytest.approx(120.0, abs=2.0)
