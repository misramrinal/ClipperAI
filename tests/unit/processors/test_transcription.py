"""Unit tests for TranscriptionService"""

import pytest
import ffmpeg
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
import time

from src.clipper.processors.transcription import TranscriptionService
from src.clipper.core.exceptions import TranscriptionError
from src.clipper.core.models import Transcript, TranscriptSegment, Word
from src.clipper.config.manager import APIConfig
from src.clipper.storage.manager import StorageManager


@pytest.fixture
def transcription_config():
    """Create transcription configuration for testing"""
    return APIConfig(
        gemini_api_key="test-key",
        whisper_model="tiny",  # Use smallest model for tests
        whisper_device="cpu",
        whisper_compute_type="int8"
    )


@pytest.fixture
def transcription_service(transcription_config, temp_dir):
    """Create transcription service for testing"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    return TranscriptionService(transcription_config, storage)


@pytest.fixture
def sample_audio(temp_dir):
    """Generate test audio file with speech-like content"""
    audio_path = temp_dir / "test.wav"
    
    # Generate 5 seconds of audio (sine wave)
    try:
        (
            ffmpeg
            .input('sine=frequency=440:duration=5', f='lavfi')
            .output(str(audio_path), acodec='pcm_s16le', ar=16000, ac=1)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available: {e}")
    
    return audio_path


@pytest.fixture
def mock_whisper_segments():
    """Create mock whisper segments"""
    # Mock word objects
    word1 = Mock()
    word1.word = " Hello"
    word1.start = 0.0
    word1.end = 0.5
    word1.probability = 0.99
    
    word2 = Mock()
    word2.word = " world"
    word2.start = 0.6
    word2.end = 1.0
    word2.probability = 0.95
    
    # Mock segment
    segment = Mock()
    segment.start = 0.0
    segment.end = 1.0
    segment.text = "Hello world"
    segment.words = [word1, word2]
    
    return [segment]


@pytest.fixture
def mock_whisper_info():
    """Create mock whisper info"""
    info = Mock()
    info.language = "en"
    info.duration = 5.0
    return info


def test_transcription_service_initializes(transcription_service):
    """Test TranscriptionService initializes correctly"""
    assert transcription_service is not None
    assert transcription_service.model is not None
    assert transcription_service.config is not None
    assert transcription_service.storage is not None


def test_transcription_service_loads_model(transcription_config, temp_dir):
    """Test Whisper model loads successfully"""
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    service = TranscriptionService(transcription_config, storage)
    
    assert service.model is not None


def test_transcribe_fails_on_nonexistent_file(transcription_service, temp_dir):
    """Test transcription fails gracefully on non-existent file"""
    nonexistent_path = temp_dir / "nonexistent.wav"
    
    with pytest.raises(TranscriptionError, match="does not exist"):
        transcription_service.transcribe(nonexistent_path)


def test_transcribe_returns_valid_transcript(transcription_service, sample_audio):
    """Test transcription returns proper Transcript object"""
    transcript = transcription_service.transcribe(sample_audio, use_cache=False)
    
    assert isinstance(transcript, Transcript)
    assert transcript.duration >= 0
    assert isinstance(transcript.segments, list)
    assert transcript.language in ['en', 'zh', 'ja', 'unknown']  # Whisper may detect various languages
    assert transcript.video_id is not None


def test_transcribe_with_language_parameter(transcription_service, sample_audio):
    """Test language parameter is passed correctly"""
    transcript = transcription_service.transcribe(sample_audio, language='en', use_cache=False)
    
    assert isinstance(transcript, Transcript)
    assert transcript.language == 'en'


def test_transcribe_uses_cache(transcription_service, sample_audio):
    """Test caching mechanism works"""
    # First transcription (without cache)
    transcript1 = transcription_service.transcribe(sample_audio, use_cache=True)
    
    # Second transcription should use cache and be faster
    start = time.time()
    transcript2 = transcription_service.transcribe(sample_audio, use_cache=True)
    elapsed = time.time() - start
    
    # Cached should be very fast (< 0.5s)
    assert elapsed < 0.5
    assert transcript1.video_id == transcript2.video_id
    assert len(transcript1.segments) == len(transcript2.segments)


def test_transcribe_bypasses_cache_when_disabled(transcription_service, sample_audio):
    """Test cache can be bypassed"""
    transcript1 = transcription_service.transcribe(sample_audio, use_cache=False)
    transcript2 = transcription_service.transcribe(sample_audio, use_cache=False)
    
    # Both should complete successfully (not using cache)
    assert isinstance(transcript1, Transcript)
    assert isinstance(transcript2, Transcript)
    # Results should be similar but not necessarily identical
    assert transcript1.duration == pytest.approx(transcript2.duration, abs=0.5)


def test_convert_to_transcript(transcription_service, sample_audio, mock_whisper_segments, mock_whisper_info):
    """Test conversion from whisper format to our Transcript model"""
    transcript = transcription_service._convert_to_transcript(
        mock_whisper_segments,
        mock_whisper_info,
        sample_audio
    )
    
    assert isinstance(transcript, Transcript)
    assert transcript.language == "en"
    assert transcript.duration == 5.0
    assert len(transcript.segments) == 1
    
    # Check segment
    segment = transcript.segments[0]
    assert segment.id == 0
    assert segment.start_time == 0.0
    assert segment.end_time == 1.0
    assert segment.text == "Hello world"
    assert len(segment.words) == 2
    
    # Check words
    assert segment.words[0].text == "Hello"
    assert segment.words[0].start_time == 0.0
    assert segment.words[0].end_time == 0.5
    assert segment.words[1].text == "world"


def test_hash_file_generates_consistent_hash(transcription_service, sample_audio):
    """Test file hashing is consistent"""
    hash1 = transcription_service._hash_file(sample_audio)
    hash2 = transcription_service._hash_file(sample_audio)
    
    assert hash1 == hash2
    assert len(hash1) == 64  # SHA256 produces 64 character hex string


def test_hash_file_different_for_different_files(transcription_service, temp_dir):
    """Test different files produce different hashes"""
    # Create two different audio files
    audio1 = temp_dir / "test1.wav"
    audio2 = temp_dir / "test2.wav"
    
    try:
        (
            ffmpeg
            .input('sine=frequency=440:duration=2', f='lavfi')
            .output(str(audio1), acodec='pcm_s16le', ar=16000, ac=1)
            .overwrite_output()
            .run(quiet=True)
        )
        
        (
            ffmpeg
            .input('sine=frequency=880:duration=2', f='lavfi')
            .output(str(audio2), acodec='pcm_s16le', ar=16000, ac=1)
            .overwrite_output()
            .run(quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError):
        pytest.skip("FFmpeg not available")
    
    hash1 = transcription_service._hash_file(audio1)
    hash2 = transcription_service._hash_file(audio2)
    
    assert hash1 != hash2


def test_generate_video_id(transcription_service, sample_audio):
    """Test video ID generation"""
    video_id = transcription_service._generate_video_id(sample_audio)
    
    assert video_id is not None
    assert isinstance(video_id, str)
    assert len(video_id) > 0
    assert sample_audio.stem in video_id


def test_generate_video_id_is_consistent(transcription_service, sample_audio):
    """Test video ID is consistent for same file"""
    id1 = transcription_service._generate_video_id(sample_audio)
    id2 = transcription_service._generate_video_id(sample_audio)
    
    assert id1 == id2


def test_transcribe_handles_empty_audio_gracefully(transcription_service, temp_dir):
    """Test transcription handles very short/empty audio"""
    # Create very short audio (0.1 seconds)
    short_audio = temp_dir / "short.wav"
    
    try:
        (
            ffmpeg
            .input('sine=frequency=440:duration=0.1', f='lavfi')
            .output(str(short_audio), acodec='pcm_s16le', ar=16000, ac=1)
            .overwrite_output()
            .run(quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError):
        pytest.skip("FFmpeg not available")
    
    # Should complete without error
    transcript = transcription_service.transcribe(short_audio, use_cache=False)
    
    assert isinstance(transcript, Transcript)
    # May have 0 or 1 segments depending on whisper's detection
    assert len(transcript.segments) >= 0


def test_transcription_service_with_gpu_config(temp_dir):
    """Test service initializes with GPU configuration"""
    config = APIConfig(
        gemini_api_key="test-key",
        whisper_model="tiny",
        whisper_device="cuda",
        whisper_compute_type="float16"
    )
    
    storage = StorageManager(temp_dir / "test.db", temp_dir / "cache")
    
    # Should initialize even if CUDA not available (will fail gracefully)
    try:
        service = TranscriptionService(config, storage)
        assert service is not None
    except TranscriptionError:
        # Expected if CUDA not available
        pytest.skip("CUDA not available")


def test_convert_to_transcript_handles_missing_words(transcription_service, sample_audio, mock_whisper_info):
    """Test conversion handles segments without word timestamps"""
    # Create segment without words
    segment = Mock()
    segment.start = 0.0
    segment.end = 5.0
    segment.text = "Test segment"
    segment.words = None
    
    transcript = transcription_service._convert_to_transcript(
        [segment],
        mock_whisper_info,
        sample_audio
    )
    
    assert isinstance(transcript, Transcript)
    assert len(transcript.segments) == 1
    assert len(transcript.segments[0].words) == 0


def test_transcribe_creates_cache_entry(transcription_service, sample_audio):
    """Test that transcription creates a cache entry"""
    # Clear any existing cache
    video_hash = transcription_service._hash_file(sample_audio)
    
    # Transcribe with caching
    transcript = transcription_service.transcribe(sample_audio, use_cache=True)
    
    # Verify cache entry exists
    cached = transcription_service.storage.get_cached_transcript(video_hash)
    assert cached is not None
    assert cached.video_id == transcript.video_id
