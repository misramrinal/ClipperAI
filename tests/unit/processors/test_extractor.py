"""Unit tests for VideoExtractor"""

import pytest
import ffmpeg
from pathlib import Path

from src.clipper.processors.extractor import VideoExtractor
from src.clipper.core.exceptions import VideoExtractionError
from src.clipper.core.models import VideoInfo
from src.clipper.config.manager import ProcessingConfig


@pytest.fixture
def video_extractor():
    """Create VideoExtractor instance"""
    config = ProcessingConfig()
    return VideoExtractor(config)


@pytest.fixture
def sample_video(temp_dir):
    """Generate a test video file"""
    video_path = temp_dir / "test.mp4"
    
    # Generate a 10-second test video with audio
    try:
        video_stream = ffmpeg.input('testsrc=duration=10:size=1280x720:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=10', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', t=10)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available or failed to generate test video: {e}")
    
    return video_path


@pytest.fixture
def long_video(temp_dir):
    """Generate a longer test video (for validation tests)"""
    video_path = temp_dir / "long_test.mp4"
    
    # Generate a 6-minute test video (360 seconds)
    try:
        video_stream = ffmpeg.input('testsrc=duration=360:size=1280x720:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=360', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', t=360, preset='ultrafast')
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available or failed to generate test video: {e}")
    
    return video_path


def test_video_extractor_initialization(video_extractor):
    """Test VideoExtractor initializes correctly"""
    assert video_extractor is not None
    assert video_extractor.config is not None


def test_extract_audio_creates_wav_file(video_extractor, sample_video):
    """Test audio extraction creates WAV file"""
    audio_path = video_extractor.extract_audio(sample_video)
    
    assert audio_path.exists()
    assert audio_path.suffix == ".wav"
    assert audio_path.stem == sample_video.stem + "_audio"


def test_extract_audio_correct_format(video_extractor, sample_video):
    """Test extracted audio has correct format (16kHz mono)"""
    audio_path = video_extractor.extract_audio(sample_video)
    
    # Verify audio properties using ffprobe
    probe = ffmpeg.probe(str(audio_path))
    audio_stream = probe['streams'][0]
    
    assert audio_stream['codec_name'] == 'pcm_s16le'
    assert audio_stream['sample_rate'] == '16000'
    assert audio_stream['channels'] == 1


def test_extract_audio_fails_on_nonexistent_file(video_extractor, temp_dir):
    """Test extraction fails gracefully on non-existent file"""
    nonexistent_path = temp_dir / "nonexistent.mp4"
    
    with pytest.raises(VideoExtractionError, match="does not exist"):
        video_extractor.extract_audio(nonexistent_path)


def test_extract_audio_fails_on_invalid_file(video_extractor, temp_dir):
    """Test extraction fails gracefully on invalid video file"""
    invalid_path = temp_dir / "invalid.mp4"
    invalid_path.write_text("This is not a video file")
    
    with pytest.raises(VideoExtractionError):
        video_extractor.extract_audio(invalid_path)


def test_get_video_info_returns_correct_metadata(video_extractor, sample_video):
    """Test video metadata extraction"""
    info = video_extractor.get_video_info(sample_video)
    
    assert isinstance(info, VideoInfo)
    assert info.duration == pytest.approx(10.0, abs=0.5)
    assert info.width == 1280
    assert info.height == 720
    assert info.fps == pytest.approx(30.0, abs=1.0)
    assert info.video_codec == "h264"
    assert info.audio_codec == "aac"


def test_get_video_info_fails_on_nonexistent_file(video_extractor, temp_dir):
    """Test video info fails on non-existent file"""
    nonexistent_path = temp_dir / "nonexistent.mp4"
    
    with pytest.raises(VideoExtractionError, match="does not exist"):
        video_extractor.get_video_info(nonexistent_path)


def test_get_video_info_fails_on_invalid_file(video_extractor, temp_dir):
    """Test video info fails on invalid file"""
    invalid_path = temp_dir / "invalid.mp4"
    invalid_path.write_text("This is not a video file")
    
    with pytest.raises(VideoExtractionError):
        video_extractor.get_video_info(invalid_path)


def test_validate_video_accepts_valid_video(video_extractor, long_video):
    """Test validation accepts valid videos (>5 min)"""
    valid, error = video_extractor.validate_video(long_video)
    
    assert valid is True
    assert error is None


def test_validate_video_rejects_short_videos(video_extractor, sample_video):
    """Test validation rejects videos < 5 minutes"""
    valid, error = video_extractor.validate_video(sample_video)
    
    assert valid is False
    assert "too short" in error.lower()
    assert "minimum 5 minutes" in error.lower()


def test_validate_video_rejects_nonexistent_file(video_extractor, temp_dir):
    """Test validation rejects non-existent files"""
    nonexistent_path = temp_dir / "nonexistent.mp4"
    
    valid, error = video_extractor.validate_video(nonexistent_path)
    
    assert valid is False
    assert "does not exist" in error.lower()


def test_validate_video_rejects_invalid_file(video_extractor, temp_dir):
    """Test validation rejects invalid video files"""
    invalid_path = temp_dir / "invalid.mp4"
    invalid_path.write_text("This is not a video file")
    
    valid, error = video_extractor.validate_video(invalid_path)
    
    assert valid is False
    assert "invalid" in error.lower()


def test_extract_audio_overwrites_existing(video_extractor, sample_video):
    """Test that extract_audio overwrites existing audio file"""
    # Extract audio once
    audio_path = video_extractor.extract_audio(sample_video)
    first_mtime = audio_path.stat().st_mtime
    
    import time
    time.sleep(0.1)  # Ensure different timestamp
    
    # Extract again
    audio_path2 = video_extractor.extract_audio(sample_video)
    second_mtime = audio_path2.stat().st_mtime
    
    assert audio_path == audio_path2
    assert second_mtime > first_mtime


def test_video_info_handles_various_codecs(video_extractor, temp_dir):
    """Test video info works with various codecs"""
    # Create video with different codec (if possible)
    video_path = temp_dir / "test_various.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=10:size=640x480:rate=25', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=1000:duration=10', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='mpeg4', acodec='mp3', t=10)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError):
        pytest.skip("Unable to create video with different codecs or FFmpeg not available")
    
    info = video_extractor.get_video_info(video_path)
    
    assert info.width == 640
    assert info.height == 480
    assert info.fps == pytest.approx(25.0, abs=1.0)
