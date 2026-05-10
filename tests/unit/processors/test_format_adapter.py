"""Unit tests for FormatAdapter"""

import pytest
import ffmpeg
from pathlib import Path

from src.clipper.processors.format_adapter import FormatAdapter
from src.clipper.core.exceptions import VideoProcessingError
from src.clipper.config.manager import ProcessingConfig, PlatformConfig


@pytest.fixture
def format_adapter():
    """Create FormatAdapter instance"""
    config = ProcessingConfig()
    return FormatAdapter(config)


@pytest.fixture
def landscape_video(temp_dir):
    """Generate a landscape (16:9) test video"""
    video_path = temp_dir / "landscape.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=10:size=1920x1080:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=10', f='lavfi')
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
def portrait_video(temp_dir):
    """Generate a portrait (9:16) test video"""
    video_path = temp_dir / "portrait.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=10:size=1080x1920:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=10', f='lavfi')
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
def square_video(temp_dir):
    """Generate a square (1:1) test video"""
    video_path = temp_dir / "square.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=10:size=1080x1080:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=10', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', preset='ultrafast')
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available: {e}")
    
    return video_path


# Test Initialization
def test_format_adapter_initialization(format_adapter):
    """Test FormatAdapter initializes correctly"""
    assert format_adapter is not None
    assert format_adapter.config is not None


# Test format_for_platform
def test_format_for_instagram(format_adapter, landscape_video, temp_dir):
    """Test formatting for Instagram (9:16 portrait)"""
    output_path = temp_dir / "instagram.mp4"
    
    result = format_adapter.format_for_platform(landscape_video, "instagram", output_path)
    
    assert result.exists()
    
    # Verify dimensions
    probe = ffmpeg.probe(str(output_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    assert width == 1080
    assert height == 1920


def test_format_for_tiktok(format_adapter, landscape_video, temp_dir):
    """Test formatting for TikTok (9:16 portrait)"""
    output_path = temp_dir / "tiktok.mp4"
    
    result = format_adapter.format_for_platform(landscape_video, "tiktok", output_path)
    
    assert result.exists()
    
    # Verify dimensions
    probe = ffmpeg.probe(str(output_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    assert width == 1080
    assert height == 1920


def test_format_for_youtube(format_adapter, landscape_video, temp_dir):
    """Test formatting for YouTube Shorts (9:16 portrait)"""
    output_path = temp_dir / "youtube.mp4"
    
    result = format_adapter.format_for_platform(landscape_video, "youtube", output_path)
    
    assert result.exists()


def test_format_for_platform_with_custom_config(format_adapter, landscape_video, temp_dir):
    """Test formatting with custom platform configuration"""
    output_path = temp_dir / "custom.mp4"
    
    custom_config = PlatformConfig(
        aspect_ratio="1:1",
        max_duration=60,
        captions_required=True
    )
    
    result = format_adapter.format_for_platform(
        landscape_video, 
        "custom", 
        output_path, 
        platform_config=custom_config
    )
    
    assert result.exists()


def test_format_for_platform_fails_on_nonexistent_video(format_adapter, temp_dir):
    """Test formatting fails for non-existent video"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "formatted.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        format_adapter.format_for_platform(nonexistent, "instagram", output_path)


def test_format_creates_output_directory(format_adapter, landscape_video, temp_dir):
    """Test output directory is created if it doesn't exist"""
    output_path = temp_dir / "nested" / "dir" / "formatted.mp4"
    
    result = format_adapter.format_for_platform(landscape_video, "instagram", output_path)
    
    assert result.exists()
    assert output_path.parent.exists()


# Test convert_to_vertical
def test_convert_to_vertical(format_adapter, landscape_video, temp_dir):
    """Test converting landscape to vertical"""
    output_path = temp_dir / "vertical.mp4"
    
    result = format_adapter.convert_to_vertical(landscape_video, output_path)
    
    assert result.exists()
    
    # Verify aspect ratio
    probe = ffmpeg.probe(str(output_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    aspect_ratio = width / height
    expected_ratio = 9 / 16
    
    assert aspect_ratio == pytest.approx(expected_ratio, abs=0.01)


def test_convert_to_vertical_custom_dimensions(format_adapter, landscape_video, temp_dir):
    """Test converting to vertical with custom dimensions"""
    output_path = temp_dir / "vertical_custom.mp4"
    
    result = format_adapter.convert_to_vertical(landscape_video, output_path, width=720, height=1280)
    
    assert result.exists()
    
    probe = ffmpeg.probe(str(output_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    assert width == 720
    assert height == 1280


def test_convert_to_vertical_fails_on_nonexistent_video(format_adapter, temp_dir):
    """Test vertical conversion fails for non-existent video"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "vertical.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        format_adapter.convert_to_vertical(nonexistent, output_path)


# Test resize_video
def test_resize_video_with_aspect_maintained(format_adapter, landscape_video, temp_dir):
    """Test resizing video while maintaining aspect ratio"""
    output_path = temp_dir / "resized.mp4"
    
    result = format_adapter.resize_video(landscape_video, output_path, 1280, 720, maintain_aspect=True)
    
    assert result.exists()
    
    probe = ffmpeg.probe(str(output_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    # Dimensions should be within target or smaller (aspect maintained)
    assert width <= 1280
    assert height <= 720


def test_resize_video_forced_dimensions(format_adapter, landscape_video, temp_dir):
    """Test resizing video to exact dimensions (no aspect ratio maintained)"""
    output_path = temp_dir / "resized_forced.mp4"
    
    result = format_adapter.resize_video(landscape_video, output_path, 800, 600, maintain_aspect=False)
    
    assert result.exists()
    
    probe = ffmpeg.probe(str(output_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    width = int(video_stream['width'])
    height = int(video_stream['height'])
    
    assert width == 800
    assert height == 600


def test_resize_video_fails_on_nonexistent_video(format_adapter, temp_dir):
    """Test resizing fails for non-existent video"""
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "resized.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        format_adapter.resize_video(nonexistent, output_path, 1280, 720)


# Test dimension calculation
def test_calculate_dimensions_vertical(format_adapter):
    """Test dimension calculation for vertical aspect ratio"""
    width, height = format_adapter._calculate_dimensions(1920, 1080, "9:16")
    
    assert width == 1080
    assert height == 1920


def test_calculate_dimensions_square(format_adapter):
    """Test dimension calculation for square aspect ratio"""
    width, height = format_adapter._calculate_dimensions(1920, 1080, "1:1")
    
    assert width == 1080
    assert height == 1080


def test_calculate_dimensions_landscape(format_adapter):
    """Test dimension calculation for landscape aspect ratio"""
    width, height = format_adapter._calculate_dimensions(1920, 1080, "16:9")
    
    assert width == 1920
    assert height == 1080


# Test default platform configurations
def test_get_default_platform_config_instagram(format_adapter):
    """Test getting default Instagram configuration"""
    config = format_adapter._get_default_platform_config("instagram")
    
    assert config.aspect_ratio == "9:16"
    assert config.max_duration == 90


def test_get_default_platform_config_tiktok(format_adapter):
    """Test getting default TikTok configuration"""
    config = format_adapter._get_default_platform_config("tiktok")
    
    assert config.aspect_ratio == "9:16"
    assert config.max_duration == 180


def test_get_default_platform_config_youtube(format_adapter):
    """Test getting default YouTube configuration"""
    config = format_adapter._get_default_platform_config("youtube")
    
    assert config.aspect_ratio == "9:16"
    assert config.max_duration == 60


def test_get_default_platform_config_unknown(format_adapter):
    """Test getting default config for unknown platform"""
    config = format_adapter._get_default_platform_config("unknown")
    
    assert config.aspect_ratio == "9:16"
    assert config.max_duration == 90


# Test encoding parameters
def test_get_platform_encoding_params(format_adapter):
    """Test platform encoding parameters"""
    platform_config = PlatformConfig(
        name="test",
        aspect_ratio="9:16",
        min_duration=15,
        max_duration=90,
        resolution="1080x1920",
        frame_rate=30,
        bitrate="5000k"
    )
    
    params = format_adapter._get_platform_encoding_params(platform_config)
    
    assert 'vcodec' in params
    assert 'acodec' in params
    assert params['vcodec'] == 'libx264'
    assert params['acodec'] == 'aac'


# Test different input aspect ratios
def test_format_portrait_video_for_instagram(format_adapter, portrait_video, temp_dir):
    """Test formatting already portrait video for Instagram"""
    output_path = temp_dir / "instagram_portrait.mp4"
    
    result = format_adapter.format_for_platform(portrait_video, "instagram", output_path)
    
    assert result.exists()


def test_format_square_video_for_instagram(format_adapter, square_video, temp_dir):
    """Test formatting square video for Instagram"""
    output_path = temp_dir / "instagram_square.mp4"
    
    result = format_adapter.format_for_platform(square_video, "instagram", output_path)
    
    assert result.exists()


# Edge cases
def test_format_very_wide_video(format_adapter, temp_dir):
    """Test formatting ultra-wide video"""
    # Create ultra-wide video (21:9)
    video_path = temp_dir / "ultrawide.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=5:size=2560x1080:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=5', f='lavfi')
        (
            ffmpeg
            .output(video_stream, audio_stream, str(video_path), vcodec='libx264', acodec='aac', preset='ultrafast')
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
    except (ffmpeg.Error, FileNotFoundError) as e:
        pytest.skip(f"FFmpeg not available: {e}")
    
    output_path = temp_dir / "ultrawide_formatted.mp4"
    result = format_adapter.format_for_platform(video_path, "instagram", output_path)
    
    assert result.exists()
