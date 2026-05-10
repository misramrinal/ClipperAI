"""Unit tests for VideoProcessor"""

import pytest
import ffmpeg
from pathlib import Path
import time

from src.clipper.processors.video_processor import VideoProcessor
from src.clipper.core.exceptions import VideoProcessingError
from src.clipper.config.manager import ProcessingConfig


@pytest.fixture
def video_processor():
    """Create VideoProcessor instance"""
    config = ProcessingConfig()
    return VideoProcessor(config)


@pytest.fixture
def sample_video(temp_dir):
    """Generate a test video file"""
    video_path = temp_dir / "test.mp4"
    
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
        pytest.skip(f"FFmpeg not available or failed to generate test video: {e}")
    
    return video_path


@pytest.fixture
def multiple_clips(temp_dir):
    """Generate multiple test clips for concatenation"""
    clips = []
    for i in range(3):
        clip_path = temp_dir / f"clip_{i}.mp4"
        try:
            video_stream = ffmpeg.input(f'testsrc=duration=5:size=1280x720:rate=30', f='lavfi')
            audio_stream = ffmpeg.input(f'sine=frequency={(440+i*100)}:duration=5', f='lavfi')
            (
                ffmpeg
                .output(video_stream, audio_stream, str(clip_path), vcodec='libx264', acodec='aac', preset='ultrafast')
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True, quiet=True)
            )
            clips.append(clip_path)
        except (ffmpeg.Error, FileNotFoundError) as e:
            pytest.skip(f"FFmpeg not available: {e}")
    
    return clips


# Test Initialization
def test_video_processor_initialization(video_processor):
    """Test VideoProcessor initializes correctly"""
    assert video_processor is not None
    assert video_processor.config is not None


# Test cut_clip
def test_cut_clip_creates_file(video_processor, sample_video, temp_dir):
    """Test clip cutting creates output file"""
    output_path = temp_dir / "clip.mp4"
    
    result = video_processor.cut_clip(sample_video, 5.0, 15.0, output_path, add_padding=False)
    
    assert result.exists()
    assert result == output_path


def test_cut_clip_correct_duration(video_processor, sample_video, temp_dir):
    """Test cut clip has expected duration"""
    output_path = temp_dir / "clip.mp4"
    
    video_processor.cut_clip(sample_video, 5.0, 15.0, output_path, add_padding=False)
    
    # Verify duration
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    expected = 10.0  # 15 - 5 = 10 seconds
    
    assert duration == pytest.approx(expected, abs=0.5)


def test_cut_clip_with_padding(video_processor, sample_video, temp_dir):
    """Test clip cutting with padding"""
    output_path = temp_dir / "clip_padded.mp4"
    
    video_processor.cut_clip(sample_video, 5.0, 15.0, output_path, add_padding=True)
    
    # Verify duration includes padding
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    expected = 10.0 + (2 * 0.5)  # 10s + 2*padding
    
    assert duration == pytest.approx(expected, abs=0.5)


def test_cut_clip_fails_on_nonexistent_video(video_processor, temp_dir):
    """Test cutting fails gracefully for non-existent video"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "clip.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        video_processor.cut_clip(nonexistent, 0.0, 10.0, output_path)


def test_cut_clip_fails_on_invalid_time_range(video_processor, sample_video, temp_dir):
    """Test cutting fails for invalid time range"""
    output_path = temp_dir / "clip.mp4"
    
    # Start time >= end time
    with pytest.raises(VideoProcessingError, match="Invalid time range"):
        video_processor.cut_clip(sample_video, 15.0, 10.0, output_path)


def test_cut_clip_at_video_start(video_processor, sample_video, temp_dir):
    """Test cutting from video start"""
    output_path = temp_dir / "clip_start.mp4"
    
    result = video_processor.cut_clip(sample_video, 0.0, 5.0, output_path, add_padding=False)
    
    assert result.exists()
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    assert duration == pytest.approx(5.0, abs=0.5)


def test_cut_clip_creates_output_directory(video_processor, sample_video, temp_dir):
    """Test output directory is created if it doesn't exist"""
    output_path = temp_dir / "nested" / "dir" / "clip.mp4"
    
    result = video_processor.cut_clip(sample_video, 5.0, 10.0, output_path)
    
    assert result.exists()
    assert output_path.parent.exists()


# Test concatenate_clips
def test_concatenate_clips_creates_file(video_processor, multiple_clips, temp_dir):
    """Test clip concatenation creates output file"""
    output_path = temp_dir / "concatenated.mp4"
    
    result = video_processor.concatenate_clips(multiple_clips, output_path)
    
    assert result.exists()
    assert result == output_path


def test_concatenate_clips_correct_duration(video_processor, multiple_clips, temp_dir):
    """Test concatenated clip has combined duration"""
    output_path = temp_dir / "concatenated.mp4"
    
    video_processor.concatenate_clips(multiple_clips, output_path)
    
    # Verify duration is sum of all clips (3 clips * 5 seconds each)
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    expected = 15.0  # 3 clips * 5 seconds
    
    assert duration == pytest.approx(expected, abs=1.0)


def test_concatenate_clips_fails_on_empty_list(video_processor, temp_dir):
    """Test concatenation fails for empty clip list"""
    output_path = temp_dir / "concatenated.mp4"
    
    with pytest.raises(VideoProcessingError, match="No clips"):
        video_processor.concatenate_clips([], output_path)


def test_concatenate_clips_fails_on_nonexistent_clip(video_processor, temp_dir):
    """Test concatenation fails if any clip doesn't exist"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "concatenated.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        video_processor.concatenate_clips([nonexistent], output_path)


# Test trim_to_duration
def test_trim_to_duration_creates_file(video_processor, sample_video, temp_dir):
    """Test trimming creates output file"""
    output_path = temp_dir / "trimmed.mp4"
    
    result = video_processor.trim_to_duration(sample_video, 10.0, output_path)
    
    assert result.exists()


def test_trim_to_duration_correct_duration(video_processor, sample_video, temp_dir):
    """Test trimmed video has correct duration"""
    output_path = temp_dir / "trimmed.mp4"
    
    video_processor.trim_to_duration(sample_video, 10.0, output_path)
    
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    
    assert duration == pytest.approx(10.0, abs=0.5)


def test_trim_to_duration_fails_on_nonexistent_video(video_processor, temp_dir):
    """Test trimming fails for non-existent video"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "trimmed.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        video_processor.trim_to_duration(nonexistent, 10.0, output_path)


# Test extract_frame
def test_extract_frame_creates_file(video_processor, sample_video, temp_dir):
    """Test frame extraction creates output file"""
    output_path = temp_dir / "frame.jpg"
    
    result = video_processor.extract_frame(sample_video, 5.0, output_path)
    
    assert result.exists()
    assert result.suffix in ['.jpg', '.jpeg', '.png']


def test_extract_frame_from_different_timestamps(video_processor, sample_video, temp_dir):
    """Test extracting frames from different timestamps"""
    timestamps = [0.0, 10.0, 20.0]
    
    for i, timestamp in enumerate(timestamps):
        output_path = temp_dir / f"frame_{i}.jpg"
        result = video_processor.extract_frame(sample_video, timestamp, output_path)
        assert result.exists()


def test_extract_frame_fails_on_nonexistent_video(video_processor, temp_dir):
    """Test frame extraction fails for non-existent video"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "frame.jpg"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        video_processor.extract_frame(nonexistent, 5.0, output_path)


# Test encoding parameters
def test_get_encoding_params(video_processor):
    """Test encoding parameters are returned correctly"""
    params = video_processor._get_encoding_params()
    
    assert 'video_bitrate' in params
    assert 'audio_bitrate' in params
    assert 'preset' in params
    assert 'crf' in params
    assert params['video_bitrate'] == '5000k'
    assert params['audio_bitrate'] == '192k'


# Test edge cases
def test_cut_clip_very_short_duration(video_processor, sample_video, temp_dir):
    """Test cutting very short clips (< 1 second)"""
    output_path = temp_dir / "short_clip.mp4"
    
    result = video_processor.cut_clip(sample_video, 5.0, 5.5, output_path, add_padding=False)
    
    assert result.exists()
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    assert duration == pytest.approx(0.5, abs=0.3)


def test_cut_clip_near_video_end(video_processor, sample_video, temp_dir):
    """Test cutting clip near the end of video"""
    output_path = temp_dir / "end_clip.mp4"
    
    # Sample video is 30 seconds, cut last 5 seconds
    result = video_processor.cut_clip(sample_video, 25.0, 30.0, output_path, add_padding=False)
    
    assert result.exists()
    probe = ffmpeg.probe(str(output_path))
    duration = float(probe['format']['duration'])
    assert duration == pytest.approx(5.0, abs=0.5)


# Performance tests
@pytest.mark.slow
def test_cut_clip_performance(video_processor, sample_video, temp_dir):
    """Test clip cutting completes in reasonable time"""
    output_path = temp_dir / "perf_clip.mp4"
    
    start_time = time.time()
    video_processor.cut_clip(sample_video, 5.0, 15.0, output_path)
    elapsed = time.time() - start_time
    
    # Should complete in less than 10 seconds on most systems
    assert elapsed < 10.0
