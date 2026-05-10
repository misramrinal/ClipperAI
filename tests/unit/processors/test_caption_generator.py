"""Unit tests for CaptionGenerator"""

import pytest
import ffmpeg
from pathlib import Path

from src.clipper.processors.caption_generator import CaptionGenerator
from src.clipper.core.exceptions import VideoProcessingError
from src.clipper.core.models import TranscriptSegment, Word
from src.clipper.config.manager import ProcessingConfig


@pytest.fixture
def caption_generator():
    """Create CaptionGenerator instance"""
    config = ProcessingConfig()
    return CaptionGenerator(config)


@pytest.fixture
def sample_video(temp_dir):
    """Generate a test video file"""
    video_path = temp_dir / "test.mp4"
    
    try:
        video_stream = ffmpeg.input('testsrc=duration=30:size=1280x720:rate=30', f='lavfi')
        audio_stream = ffmpeg.input('sine=frequency=440:duration=30', f='lavfi')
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
def sample_segments():
    """Create sample transcript segments for testing"""
    return [
        TranscriptSegment(
            id=0,
            start_time=0.0,
            end_time=3.5,
            text="Welcome to this video tutorial.",
            words=[
                Word(text="Welcome", start_time=0.0, end_time=0.5, confidence=0.95),
                Word(text="to", start_time=0.6, end_time=0.7, confidence=0.98),
                Word(text="this", start_time=0.8, end_time=1.0, confidence=0.97),
                Word(text="video", start_time=1.1, end_time=1.5, confidence=0.96),
                Word(text="tutorial", start_time=1.6, end_time=2.3, confidence=0.94),
            ]
        ),
        TranscriptSegment(
            id=1,
            start_time=3.5,
            end_time=7.2,
            text="Today we will learn about AI and machine learning.",
            words=[
                Word(text="Today", start_time=3.5, end_time=3.8, confidence=0.97),
                Word(text="we", start_time=3.9, end_time=4.0, confidence=0.99),
                Word(text="will", start_time=4.1, end_time=4.3, confidence=0.98),
                Word(text="learn", start_time=4.4, end_time=4.7, confidence=0.96),
                Word(text="about", start_time=4.8, end_time=5.1, confidence=0.97),
                Word(text="AI", start_time=5.2, end_time=5.5, confidence=0.95),
                Word(text="and", start_time=5.6, end_time=5.7, confidence=0.99),
                Word(text="machine", start_time=5.8, end_time=6.2, confidence=0.96),
                Word(text="learning", start_time=6.3, end_time=6.8, confidence=0.95),
            ]
        ),
        TranscriptSegment(
            id=2,
            start_time=7.2,
            end_time=10.5,
            text="Let's get started with the basics.",
            words=[
                Word(text="Let's", start_time=7.2, end_time=7.5, confidence=0.94),
                Word(text="get", start_time=7.6, end_time=7.8, confidence=0.98),
                Word(text="started", start_time=7.9, end_time=8.4, confidence=0.97),
                Word(text="with", start_time=8.5, end_time=8.7, confidence=0.99),
                Word(text="the", start_time=8.8, end_time=8.9, confidence=0.99),
                Word(text="basics", start_time=9.0, end_time=9.5, confidence=0.96),
            ]
        ),
    ]


# Test Initialization
def test_caption_generator_initialization(caption_generator):
    """Test CaptionGenerator initializes correctly"""
    assert caption_generator is not None
    assert caption_generator.config is not None


# Test generate_srt
def test_generate_srt_creates_file(caption_generator, sample_segments, temp_dir):
    """Test SRT generation creates output file"""
    output_path = temp_dir / "subtitles.srt"
    
    result = caption_generator.generate_srt(sample_segments, output_path)
    
    assert result.exists()
    assert result == output_path


def test_generate_srt_correct_format(caption_generator, sample_segments, temp_dir):
    """Test generated SRT has correct format"""
    output_path = temp_dir / "subtitles.srt"
    
    caption_generator.generate_srt(sample_segments, output_path)
    
    content = output_path.read_text(encoding='utf-8')
    
    # Check SRT format elements
    assert "1\n" in content  # Subtitle index
    assert "00:00:00,000 --> 00:00:03,500" in content  # Timestamp
    assert "Welcome to this video tutorial." in content  # Text
    assert "2\n" in content  # Second subtitle


def test_generate_srt_correct_timestamp_format(caption_generator, sample_segments, temp_dir):
    """Test SRT timestamps are correctly formatted"""
    output_path = temp_dir / "subtitles.srt"
    
    caption_generator.generate_srt(sample_segments, output_path)
    
    content = output_path.read_text(encoding='utf-8')
    
    # Verify timestamp format (HH:MM:SS,mmm)
    assert "00:00:00,000" in content
    assert "00:00:03,500" in content
    assert "00:00:07,200" in content


def test_generate_srt_text_wrapping(caption_generator, temp_dir):
    """Test SRT text wrapping for long lines"""
    long_segment = TranscriptSegment(
        id=0,
        start_time=0.0,
        end_time=5.0,
        text="This is a very long subtitle that should be wrapped into multiple lines because it exceeds the maximum character limit per line.",
        words=[]
    )
    
    output_path = temp_dir / "wrapped.srt"
    caption_generator.generate_srt([long_segment], output_path, max_chars_per_line=42, max_lines=2)
    
    content = output_path.read_text(encoding='utf-8')
    
    # Text should be split into lines
    lines = content.split('\n')
    subtitle_lines = [line for line in lines if line and not line.isdigit() and '-->' not in line]
    
    # Check that no line exceeds max length
    for line in subtitle_lines:
        assert len(line) <= 45  # Small margin for word boundaries


def test_generate_srt_creates_directory(caption_generator, sample_segments, temp_dir):
    """Test SRT generation creates output directory if needed"""
    output_path = temp_dir / "nested" / "dir" / "subtitles.srt"
    
    result = caption_generator.generate_srt(sample_segments, output_path)
    
    assert result.exists()
    assert output_path.parent.exists()


# Test generate_word_level_srt
def test_generate_word_level_srt_creates_file(caption_generator, sample_segments, temp_dir):
    """Test word-level SRT generation creates output file"""
    output_path = temp_dir / "word_subtitles.srt"
    
    result = caption_generator.generate_word_level_srt(sample_segments, output_path, words_per_subtitle=3)
    
    assert result.exists()


def test_generate_word_level_srt_groups_words(caption_generator, sample_segments, temp_dir):
    """Test word-level SRT groups words correctly"""
    output_path = temp_dir / "word_subtitles.srt"
    
    caption_generator.generate_word_level_srt(sample_segments, output_path, words_per_subtitle=2)
    
    content = output_path.read_text(encoding='utf-8')
    
    # Should have multiple subtitles
    assert "1\n" in content
    assert "2\n" in content
    
    # Check word grouping (e.g., "Welcome to")
    assert "Welcome to" in content or "Welcome" in content


def test_generate_word_level_srt_different_groupings(caption_generator, sample_segments, temp_dir):
    """Test different word groupings"""
    for words_per_subtitle in [1, 2, 3, 5]:
        output_path = temp_dir / f"word_subtitles_{words_per_subtitle}.srt"
        
        result = caption_generator.generate_word_level_srt(
            sample_segments,
            output_path,
            words_per_subtitle=words_per_subtitle
        )
        
        assert result.exists()


# Test burn_subtitles
def test_burn_subtitles_creates_video(caption_generator, sample_video, sample_segments, temp_dir):
    """Test burning subtitles creates output video"""
    # First generate SRT
    srt_path = temp_dir / "subtitles.srt"
    caption_generator.generate_srt(sample_segments, srt_path)
    
    # Burn subtitles
    output_path = temp_dir / "video_with_subs.mp4"
    result = caption_generator.burn_subtitles(sample_video, srt_path, output_path)
    
    assert result.exists()


def test_burn_subtitles_preserves_duration(caption_generator, sample_video, sample_segments, temp_dir):
    """Test video with burned subtitles has same duration"""
    # First generate SRT
    srt_path = temp_dir / "subtitles.srt"
    caption_generator.generate_srt(sample_segments, srt_path)
    
    # Get original duration
    original_probe = ffmpeg.probe(str(sample_video))
    original_duration = float(original_probe['format']['duration'])
    
    # Burn subtitles
    output_path = temp_dir / "video_with_subs.mp4"
    caption_generator.burn_subtitles(sample_video, srt_path, output_path)
    
    # Check new duration
    new_probe = ffmpeg.probe(str(output_path))
    new_duration = float(new_probe['format']['duration'])
    
    assert new_duration == pytest.approx(original_duration, abs=0.5)


def test_burn_subtitles_with_custom_style(caption_generator, sample_video, sample_segments, temp_dir):
    """Test burning subtitles with custom styling"""
    # Generate SRT
    srt_path = temp_dir / "subtitles.srt"
    caption_generator.generate_srt(sample_segments, srt_path)
    
    # Custom style
    style = {
        'font_name': 'Arial',
        'font_size': 32,
        'primary_color': '&HFFFFFF',
        'bold': True
    }
    
    # Burn subtitles
    output_path = temp_dir / "video_styled_subs.mp4"
    result = caption_generator.burn_subtitles(sample_video, srt_path, output_path, style=style)
    
    assert result.exists()


def test_burn_subtitles_fails_on_nonexistent_video(caption_generator, sample_segments, temp_dir):
    """Test burning fails for non-existent video"""
    # Generate SRT
    srt_path = temp_dir / "subtitles.srt"
    caption_generator.generate_srt(sample_segments, srt_path)
    
    nonexistent = temp_dir / "nonexistent.mp4"
    output_path = temp_dir / "video_with_subs.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        caption_generator.burn_subtitles(nonexistent, srt_path, output_path)


def test_burn_subtitles_fails_on_nonexistent_srt(caption_generator, sample_video, temp_dir):
    """Test burning fails for non-existent SRT"""
    nonexistent_srt = temp_dir / "nonexistent.srt"
    output_path = temp_dir / "video_with_subs.mp4"
    
    with pytest.raises(VideoProcessingError, match="not found"):
        caption_generator.burn_subtitles(sample_video, nonexistent_srt, output_path)


# Test add_captions_with_style
def test_add_captions_with_style_word_level(caption_generator, sample_video, sample_segments, temp_dir):
    """Test adding captions with platform styling (word-level)"""
    output_path = temp_dir / "video_captioned.mp4"
    
    result = caption_generator.add_captions_with_style(
        sample_video,
        sample_segments,
        output_path,
        platform="instagram",
        word_level=True
    )
    
    assert result.exists()


def test_add_captions_with_style_sentence_level(caption_generator, sample_video, sample_segments, temp_dir):
    """Test adding captions with platform styling (sentence-level)"""
    output_path = temp_dir / "video_captioned_sentence.mp4"
    
    result = caption_generator.add_captions_with_style(
        sample_video,
        sample_segments,
        output_path,
        platform="tiktok",
        word_level=False
    )
    
    assert result.exists()


def test_add_captions_different_platforms(caption_generator, sample_video, sample_segments, temp_dir):
    """Test adding captions for different platforms"""
    platforms = ["instagram", "tiktok", "youtube"]
    
    for platform in platforms:
        output_path = temp_dir / f"video_{platform}.mp4"
        
        result = caption_generator.add_captions_with_style(
            sample_video,
            sample_segments,
            output_path,
            platform=platform
        )
        
        assert result.exists()


def test_add_captions_cleans_up_temp_files(caption_generator, sample_video, sample_segments, temp_dir):
    """Test temporary SRT file is cleaned up"""
    output_path = temp_dir / "video_captioned.mp4"
    
    caption_generator.add_captions_with_style(
        sample_video,
        sample_segments,
        output_path
    )
    
    # Check that temp SRT file doesn't exist
    temp_srt = output_path.parent / f"{output_path.stem}_temp.srt"
    assert not temp_srt.exists()


# Test helper methods
def test_format_srt_timestamp(caption_generator):
    """Test SRT timestamp formatting"""
    # Test various timestamps
    assert caption_generator._format_srt_timestamp(0.0) == "00:00:00,000"
    assert caption_generator._format_srt_timestamp(3.5) == "00:00:03,500"
    assert caption_generator._format_srt_timestamp(65.250) == "00:01:05,250"
    assert caption_generator._format_srt_timestamp(3725.123) == "01:02:05,123"


def test_split_text_into_lines(caption_generator):
    """Test text splitting into lines"""
    text = "This is a sample text that needs to be split into multiple lines."
    
    result = caption_generator._split_text_into_lines(text, max_chars_per_line=25, max_lines=3)
    
    lines = result.split('\n')
    assert len(lines) <= 3
    for line in lines:
        assert len(line) <= 27  # Small margin


def test_split_text_respects_max_lines(caption_generator):
    """Test text splitting respects maximum lines"""
    long_text = "Word " * 50  # Very long text
    
    result = caption_generator._split_text_into_lines(long_text, max_chars_per_line=20, max_lines=2)
    
    lines = result.split('\n')
    assert len(lines) <= 2


def test_get_default_subtitle_style(caption_generator):
    """Test default subtitle style"""
    style = caption_generator._get_default_subtitle_style()
    
    assert 'font_name' in style
    assert 'font_size' in style
    assert 'primary_color' in style
    assert style['bold'] == True


def test_get_platform_style_instagram(caption_generator):
    """Test Instagram-specific styling"""
    style = caption_generator._get_platform_style("instagram")
    
    assert 'font_name' in style
    assert 'font_size' in style
    assert style['font_size'] == 28


def test_get_platform_style_tiktok(caption_generator):
    """Test TikTok-specific styling"""
    style = caption_generator._get_platform_style("tiktok")
    
    assert style['font_size'] == 32


def test_get_platform_style_unknown(caption_generator):
    """Test fallback to default style for unknown platform"""
    style = caption_generator._get_platform_style("unknown_platform")
    
    assert 'font_name' in style
    assert 'font_size' in style


def test_format_style_string(caption_generator):
    """Test formatting style dictionary to string"""
    style = {
        'font_name': 'Arial',
        'font_size': 28,
        'bold': True
    }
    
    style_string = caption_generator._format_style_string(style)
    
    assert 'FontName=Arial' in style_string
    assert 'FontSize=28' in style_string
    assert 'Bold=1' in style_string


# Edge cases
def test_generate_srt_empty_segments(caption_generator, temp_dir):
    """Test SRT generation with empty segments list"""
    output_path = temp_dir / "empty.srt"
    
    result = caption_generator.generate_srt([], output_path)
    
    assert result.exists()
    # File should be empty or minimal
    content = output_path.read_text(encoding='utf-8')
    assert len(content) < 10


def test_generate_srt_single_segment(caption_generator, temp_dir):
    """Test SRT generation with single segment"""
    segment = TranscriptSegment(
        id=0,
        start_time=0.0,
        end_time=2.0,
        text="Hello world",
        words=[]
    )
    
    output_path = temp_dir / "single.srt"
    result = caption_generator.generate_srt([segment], output_path)
    
    assert result.exists()
    content = output_path.read_text(encoding='utf-8')
    assert "Hello world" in content


def test_generate_word_level_srt_segment_without_words(caption_generator, temp_dir):
    """Test word-level SRT with segment that has no words"""
    segment = TranscriptSegment(
        id=0,
        start_time=0.0,
        end_time=2.0,
        text="Hello world",
        words=[]  # No words
    )
    
    output_path = temp_dir / "no_words.srt"
    result = caption_generator.generate_word_level_srt([segment], output_path)
    
    assert result.exists()
