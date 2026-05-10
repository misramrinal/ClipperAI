"""Integration tests for Phase 5 - Video Processing & Output"""

import pytest
import ffmpeg
from pathlib import Path

from src.clipper.processors.video_processor import VideoProcessor
from src.clipper.processors.format_adapter import FormatAdapter
from src.clipper.processors.caption_generator import CaptionGenerator
from src.clipper.core.models import TranscriptSegment, Word, ClipProposal, ClipScores
from src.clipper.config.manager import ProcessingConfig


@pytest.fixture
def processing_config():
    """Create processing configuration"""
    return ProcessingConfig()


@pytest.fixture
def video_processor(processing_config):
    """Create VideoProcessor instance"""
    return VideoProcessor(processing_config)


@pytest.fixture
def format_adapter(processing_config):
    """Create FormatAdapter instance"""
    return FormatAdapter(processing_config)


@pytest.fixture
def caption_generator(processing_config):
    """Create CaptionGenerator instance"""
    return CaptionGenerator(processing_config)


@pytest.fixture
def sample_video(temp_dir):
    """Generate a test video file (1 minute)"""
    video_path = temp_dir / "source_video.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=60:size=1920x1080:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=60', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', preset='ultrafast')
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available: {e}")
    
    return video_path


@pytest.fixture
def sample_clip_proposal():
    """Create a sample clip proposal"""
    return ClipProposal(
        clip_id="test_clip_001",
        start_time=10.0,
        end_time=25.0,
        duration=15.0,
        title="Test Clip",
        description="A test clip for integration testing",
        reasoning="This is a test clip",
        scores=ClipScores(
            virality_score=85.0,
            completeness_score=90.0,
            engagement_score=88.0,
            content_density_score=80.0,
            trend_alignment_score=75.0,
            audio_quality_score=95.0
        ),
        key_moments=[]
    )


@pytest.fixture
def sample_transcript_segments():
    """Create sample transcript segments for testing"""
    return [
        TranscriptSegment(
            id=0,
            start_time=10.0,
            end_time=13.0,
            text="This is the beginning of our clip.",
            words=[
                Word(text="This", start_time=10.0, end_time=10.2, confidence=0.95),
                Word(text="is", start_time=10.3, end_time=10.4, confidence=0.98),
                Word(text="the", start_time=10.5, end_time=10.6, confidence=0.97),
                Word(text="beginning", start_time=10.7, end_time=11.1, confidence=0.96),
                Word(text="of", start_time=11.2, end_time=11.3, confidence=0.99),
                Word(text="our", start_time=11.4, end_time=11.5, confidence=0.98),
                Word(text="clip", start_time=11.6, end_time=11.9, confidence=0.97),
            ]
        ),
        TranscriptSegment(
            id=1,
            start_time=13.0,
            end_time=18.0,
            text="Here we demonstrate the main concept in detail.",
            words=[
                Word(text="Here", start_time=13.0, end_time=13.2, confidence=0.96),
                Word(text="we", start_time=13.3, end_time=13.4, confidence=0.99),
                Word(text="demonstrate", start_time=13.5, end_time=14.0, confidence=0.95),
                Word(text="the", start_time=14.1, end_time=14.2, confidence=0.98),
                Word(text="main", start_time=14.3, end_time=14.6, confidence=0.97),
                Word(text="concept", start_time=14.7, end_time=15.1, confidence=0.96),
                Word(text="in", start_time=15.2, end_time=15.3, confidence=0.99),
                Word(text="detail", start_time=15.4, end_time=15.8, confidence=0.95),
            ]
        ),
        TranscriptSegment(
            id=2,
            start_time=18.0,
            end_time=25.0,
            text="And that concludes this section perfectly.",
            words=[
                Word(text="And", start_time=18.0, end_time=18.2, confidence=0.98),
                Word(text="that", start_time=18.3, end_time=18.5, confidence=0.97),
                Word(text="concludes", start_time=18.6, end_time=19.1, confidence=0.96),
                Word(text="this", start_time=19.2, end_time=19.4, confidence=0.98),
                Word(text="section", start_time=19.5, end_time=19.9, confidence=0.97),
                Word(text="perfectly", start_time=20.0, end_time=20.5, confidence=0.96),
            ]
        ),
    ]


# Test: Complete clip generation pipeline
@pytest.mark.integration
def test_complete_clip_generation_pipeline(
    video_processor,
    format_adapter,
    caption_generator,
    sample_video,
    sample_clip_proposal,
    sample_transcript_segments,
    temp_dir
):
    """
    Test complete pipeline: cut -> format -> add captions
    This simulates the full Phase 5 workflow
    """
    # Step 1: Cut clip from source video
    raw_clip_path = temp_dir / "raw_clip.mp4"
    cut_result = video_processor.cut_clip(
        sample_video,
        sample_clip_proposal.start_time,
        sample_clip_proposal.end_time,
        raw_clip_path,
        add_padding=True
    )
    
    assert cut_result.exists()
    
    # Verify cut clip duration
    probe = ffmpeg.probe(str(cut_result))
    duration = float(probe['format']['duration'])
    expected_duration = sample_clip_proposal.duration + 1.0  # +1.0 for padding
    assert duration == pytest.approx(expected_duration, abs=1.0)
    
    # Step 2: Format for Instagram (9:16 vertical)
    formatted_clip_path = temp_dir / "formatted_clip.mp4"
    format_result = format_adapter.format_for_platform(
        raw_clip_path,
        "instagram",
        formatted_clip_path
    )
    
    assert format_result.exists()
    
    # Verify aspect ratio
    probe = ffmpeg.probe(str(format_result))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    aspect_ratio = width / height
    
    assert aspect_ratio == pytest.approx(9/16, abs=0.01)
    
    # Step 3: Add captions
    final_clip_path = temp_dir / "final_clip.mp4"
    caption_result = caption_generator.add_captions_with_style(
        formatted_clip_path,
        sample_transcript_segments,
        final_clip_path,
        platform="instagram",
        word_level=True
    )
    
    assert caption_result.exists()
    
    # Verify final clip exists and has reasonable size
    assert final_clip_path.stat().st_size > 1000  # At least 1KB


# Test: Multiple clips processing
@pytest.mark.integration
def test_process_multiple_clips(
    video_processor,
    format_adapter,
    sample_video,
    temp_dir
):
    """Test processing multiple clips from same source video"""
    clip_ranges = [
        (5.0, 15.0),
        (20.0, 30.0),
        (35.0, 50.0)
    ]
    
    processed_clips = []
    
    for i, (start, end) in enumerate(clip_ranges):
        # Cut clip
        clip_path = temp_dir / f"clip_{i}.mp4"
        video_processor.cut_clip(sample_video, start, end, clip_path)
        
        # Format clip
        formatted_path = temp_dir / f"clip_{i}_formatted.mp4"
        format_adapter.format_for_platform(clip_path, "instagram", formatted_path)
        
        processed_clips.append(formatted_path)
    
    # Verify all clips were created
    assert len(processed_clips) == 3
    for clip_path in processed_clips:
        assert clip_path.exists()


# Test: Different platform formats
@pytest.mark.integration
def test_format_for_different_platforms(
    video_processor,
    format_adapter,
    sample_video,
    temp_dir
):
    """Test formatting same clip for different platforms"""
    # Cut a clip
    clip_path = temp_dir / "source_clip.mp4"
    video_processor.cut_clip(sample_video, 10.0, 25.0, clip_path)
    
    platforms = ["instagram", "tiktok", "youtube"]
    formatted_clips = {}
    
    for platform in platforms:
        output_path = temp_dir / f"clip_{platform}.mp4"
        format_adapter.format_for_platform(clip_path, platform, output_path)
        formatted_clips[platform] = output_path
    
    # Verify all platform-specific clips were created
    for platform, clip_path in formatted_clips.items():
        assert clip_path.exists()
        
        # All should be 9:16 for short-form content
        probe = ffmpeg.probe(str(clip_path))
        video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        width = int(video_stream['width'])
        height = int(video_stream['height'])
        
        assert width == 1080
        assert height == 1920


# Test: Caption styles for different platforms
@pytest.mark.integration
def test_captions_for_different_platforms(
    caption_generator,
    sample_video,
    sample_transcript_segments,
    temp_dir
):
    """Test adding captions with different platform styles"""
    platforms = ["instagram", "tiktok", "youtube"]
    
    for platform in platforms:
        output_path = temp_dir / f"video_with_{platform}_captions.mp4"
        
        result = caption_generator.add_captions_with_style(
            sample_video,
            sample_transcript_segments,
            output_path,
            platform=platform,
            word_level=True
        )
        
        assert result.exists()
        
        # Verify duration is preserved
        original_probe = ffmpeg.probe(str(sample_video))
        original_duration = float(original_probe['format']['duration'])
        
        new_probe = ffmpeg.probe(str(output_path))
        new_duration = float(new_probe['format']['duration'])
        
        assert new_duration == pytest.approx(original_duration, abs=1.0)


# Test: Word-level vs sentence-level captions
@pytest.mark.integration
def test_word_vs_sentence_level_captions(
    caption_generator,
    sample_video,
    sample_transcript_segments,
    temp_dir
):
    """Test both word-level and sentence-level captioning"""
    # Word-level
    word_level_path = temp_dir / "word_level.mp4"
    caption_generator.add_captions_with_style(
        sample_video,
        sample_transcript_segments,
        word_level_path,
        platform="instagram",
        word_level=True
    )
    
    # Sentence-level
    sentence_level_path = temp_dir / "sentence_level.mp4"
    caption_generator.add_captions_with_style(
        sample_video,
        sample_transcript_segments,
        sentence_level_path,
        platform="instagram",
        word_level=False
    )
    
    # Both should exist
    assert word_level_path.exists()
    assert sentence_level_path.exists()


# Test: Clip concatenation workflow
@pytest.mark.integration
def test_concatenate_multiple_clips(
    video_processor,
    sample_video,
    temp_dir
):
    """Test concatenating multiple clips into highlights reel"""
    # Cut multiple clips
    clip_paths = []
    clip_ranges = [(5.0, 10.0), (20.0, 25.0), (40.0, 45.0)]
    
    for i, (start, end) in enumerate(clip_ranges):
        clip_path = temp_dir / f"segment_{i}.mp4"
        video_processor.cut_clip(sample_video, start, end, clip_path, add_padding=False)
        clip_paths.append(clip_path)
    
    # Concatenate clips
    final_path = temp_dir / "highlights.mp4"
    video_processor.concatenate_clips(clip_paths, final_path)
    
    assert final_path.exists()
    
    # Verify combined duration
    probe = ffmpeg.probe(str(final_path))
    duration = float(probe['format']['duration'])
    expected_duration = sum(end - start for start, end in clip_ranges)
    
    assert duration == pytest.approx(expected_duration, abs=1.0)


# Test: Extract frame for thumbnail
@pytest.mark.integration
def test_extract_thumbnail_for_clip(
    video_processor,
    sample_video,
    temp_dir
):
    """Test extracting thumbnail frame from clip"""
    # Cut a clip
    clip_path = temp_dir / "clip.mp4"
    video_processor.cut_clip(sample_video, 10.0, 20.0, clip_path)
    
    # Extract thumbnail from middle of clip
    thumbnail_path = temp_dir / "thumbnail.jpg"
    video_processor.extract_frame(clip_path, 15.0, thumbnail_path)
    
    assert thumbnail_path.exists()
    assert thumbnail_path.suffix in ['.jpg', '.jpeg']


# Test: Pipeline with very short clip
@pytest.mark.integration
def test_process_very_short_clip(
    video_processor,
    format_adapter,
    caption_generator,
    sample_video,
    temp_dir
):
    """Test processing a very short clip (< 5 seconds)"""
    # Cut very short clip
    clip_path = temp_dir / "short_clip.mp4"
    video_processor.cut_clip(sample_video, 10.0, 13.0, clip_path)
    
    # Format it
    formatted_path = temp_dir / "short_formatted.mp4"
    format_adapter.format_for_platform(clip_path, "instagram", formatted_path)
    
    # Add minimal captions
    minimal_segment = TranscriptSegment(
        id=0,
        start_time=10.0,
        end_time=13.0,
        text="Quick message",
        words=[
            Word(text="Quick", start_time=10.0, end_time=10.5, confidence=0.95),
            Word(text="message", start_time=10.6, end_time=11.0, confidence=0.96),
        ]
    )
    
    final_path = temp_dir / "short_final.mp4"
    caption_generator.add_captions_with_style(
        formatted_path,
        [minimal_segment],
        final_path,
        platform="instagram"
    )
    
    assert final_path.exists()


# Test: Error recovery in pipeline
@pytest.mark.integration
def test_pipeline_error_handling(
    video_processor,
    format_adapter,
    temp_dir
):
    """Test error handling in processing pipeline"""
    # Try to process non-existent video
    nonexistent = temp_dir / "nonexistent.mp4"
    output = temp_dir / "output.mp4"
    
    from src.clipper.core.exceptions import VideoProcessingError
    
    # Should fail gracefully
    with pytest.raises(VideoProcessingError):
        video_processor.cut_clip(nonexistent, 0.0, 10.0, output)
    
    # Output should not be created
    assert not output.exists()


# Test: Quality preservation through pipeline
@pytest.mark.integration
def test_quality_preservation(
    video_processor,
    format_adapter,
    sample_video,
    temp_dir
):
    """Test that video quality is maintained through processing"""
    # Cut clip
    clip_path = temp_dir / "clip.mp4"
    video_processor.cut_clip(sample_video, 10.0, 25.0, clip_path)
    
    # Format clip
    formatted_path = temp_dir / "formatted.mp4"
    format_adapter.format_for_platform(clip_path, "instagram", formatted_path)
    
    # Check final clip has reasonable bitrate
    probe = ffmpeg.probe(str(formatted_path))
    bitrate = int(probe['format']['bit_rate'])
    
    # Should be at least 1 Mbps
    assert bitrate > 1_000_000


# Test: Batch processing simulation
@pytest.mark.integration
@pytest.mark.slow
def test_batch_clip_processing(
    video_processor,
    format_adapter,
    caption_generator,
    sample_video,
    sample_transcript_segments,
    temp_dir
):
    """Test processing multiple clips in batch"""
    clip_specs = [
        {"start": 5.0, "end": 15.0, "platform": "instagram"},
        {"start": 20.0, "end": 30.0, "platform": "tiktok"},
        {"start": 35.0, "end": 50.0, "platform": "youtube"},
    ]
    
    final_clips = []
    
    for i, spec in enumerate(clip_specs):
        # Cut
        clip_path = temp_dir / f"batch_clip_{i}.mp4"
        video_processor.cut_clip(sample_video, spec["start"], spec["end"], clip_path)
        
        # Format
        formatted_path = temp_dir / f"batch_formatted_{i}.mp4"
        format_adapter.format_for_platform(clip_path, spec["platform"], formatted_path)
        
        # Add captions
        final_path = temp_dir / f"batch_final_{i}.mp4"
        caption_generator.add_captions_with_style(
            formatted_path,
            sample_transcript_segments,
            final_path,
            platform=spec["platform"]
        )
        
        final_clips.append(final_path)
    
    # Verify all clips were created
    assert len(final_clips) == 3
    for clip_path in final_clips:
        assert clip_path.exists()
        assert clip_path.stat().st_size > 1000
