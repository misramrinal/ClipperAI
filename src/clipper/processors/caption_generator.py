"""Caption generation and subtitle handling for videos"""

import ffmpeg
from pathlib import Path
from typing import List, Dict, Any, Optional
from ..core.exceptions import VideoProcessingError
from ..core.models import TranscriptSegment, Word
from ..config.manager import ProcessingConfig


class CaptionGenerator:
    """Handles caption generation and burning for videos"""
    
    def __init__(self, config: ProcessingConfig):
        """
        Initialize CaptionGenerator
        
        Args:
            config: Processing configuration
        """
        self.config = config
    
    def generate_srt(
        self,
        segments: List[TranscriptSegment],
        output_path: Path,
        max_chars_per_line: int = 42,
        max_lines: int = 2
    ) -> Path:
        """
        Generate SRT subtitle file from transcript segments
        
        Args:
            segments: List of transcript segments
            output_path: Path where SRT file should be saved
            max_chars_per_line: Maximum characters per subtitle line
            max_lines: Maximum number of lines per subtitle
            
        Returns:
            Path to the generated SRT file
            
        Raises:
            VideoProcessingError: If SRT generation fails
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, 'w', encoding='utf-8') as f:
                for i, segment in enumerate(segments, start=1):
                    # Format timestamps
                    start_time = self._format_srt_timestamp(segment.start_time)
                    end_time = self._format_srt_timestamp(segment.end_time)
                    
                    # Split text into lines if needed
                    text_lines = self._split_text_into_lines(
                        segment.text,
                        max_chars_per_line,
                        max_lines
                    )
                    
                    # Write subtitle entry
                    f.write(f"{i}\n")
                    f.write(f"{start_time} --> {end_time}\n")
                    f.write(f"{text_lines}\n\n")
            
            return output_path
            
        except Exception as e:
            raise VideoProcessingError(f"Failed to generate SRT file: {str(e)}")
    
    def generate_word_level_srt(
        self,
        segments: List[TranscriptSegment],
        output_path: Path,
        words_per_subtitle: int = 3
    ) -> Path:
        """
        Generate word-level SRT subtitle file (for dynamic captions)
        
        Args:
            segments: List of transcript segments with word-level timestamps
            output_path: Path where SRT file should be saved
            words_per_subtitle: Number of words to group per subtitle
            
        Returns:
            Path to the generated SRT file
            
        Raises:
            VideoProcessingError: If SRT generation fails
        """
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            subtitle_index = 1
            with open(output_path, 'w', encoding='utf-8') as f:
                for segment in segments:
                    # Group words into subtitles
                    words = segment.words
                    for i in range(0, len(words), words_per_subtitle):
                        word_group = words[i:i + words_per_subtitle]
                        
                        if not word_group:
                            continue
                        
                        # Get time range for this group
                        start_time = self._format_srt_timestamp(word_group[0].start_time)
                        end_time = self._format_srt_timestamp(word_group[-1].end_time)
                        
                        # Combine words into text
                        text = ' '.join(word.text for word in word_group)
                        
                        # Write subtitle entry
                        f.write(f"{subtitle_index}\n")
                        f.write(f"{start_time} --> {end_time}\n")
                        f.write(f"{text}\n\n")
                        
                        subtitle_index += 1
            
            return output_path
            
        except Exception as e:
            raise VideoProcessingError(f"Failed to generate word-level SRT: {str(e)}")
    
    def burn_subtitles(
        self,
        video_path: Path,
        srt_path: Path,
        output_path: Path,
        style: Optional[Dict[str, Any]] = None
    ) -> Path:
        """
        Burn subtitles into video
        
        Args:
            video_path: Path to video file
            srt_path: Path to SRT subtitle file
            output_path: Path where video with subtitles should be saved
            style: Optional subtitle styling configuration
            
        Returns:
            Path to the video with burned subtitles
            
        Raises:
            VideoProcessingError: If burning fails
        """
        if not video_path.exists():
            raise VideoProcessingError(f"Video not found: {video_path}")
        
        if not srt_path.exists():
            raise VideoProcessingError(f"SRT file not found: {srt_path}")
        
        # Get default style if not provided
        if style is None:
            style = self._get_default_subtitle_style()
        
        # Build subtitle filter
        subtitle_filter = self._build_subtitle_filter(srt_path, style)
        
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Burn subtitles using ffmpeg
            video = ffmpeg.input(str(video_path))['v']
            audio = ffmpeg.input(str(video_path))['a']
            
            # Apply subtitle filter to video stream
            video = video.filter('subtitles', str(srt_path), **subtitle_filter)
            
            # Combine video and audio
            stream = ffmpeg.output(
                video,
                audio,
                str(output_path),
                vcodec='libx264',
                acodec='aac',  # Re-encode audio to AAC
                preset='medium',
                crf='23'
            )
            
            stream.overwrite_output().run(capture_stdout=True, capture_stderr=True, quiet=True)
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to burn subtitles: {error_msg}")
        except Exception as e:
            raise VideoProcessingError(f"Unexpected error burning subtitles: {str(e)}")
    
    def add_captions_with_style(
        self,
        video_path: Path,
        segments: List[TranscriptSegment],
        output_path: Path,
        platform: str = "instagram",
        word_level: bool = True
    ) -> Path:
        """
        Generate and burn platform-styled captions into video
        
        Args:
            video_path: Path to video file
            segments: List of transcript segments
            output_path: Path where video with captions should be saved
            platform: Target platform for styling (instagram, tiktok, youtube)
            word_level: Whether to use word-level timing
            
        Returns:
            Path to the video with captions
            
        Raises:
            VideoProcessingError: If caption addition fails
        """
        try:
            # Create temporary SRT file
            srt_path = output_path.parent / f"{output_path.stem}_temp.srt"
            
            # Generate SRT
            if word_level:
                self.generate_word_level_srt(segments, srt_path, words_per_subtitle=2)
            else:
                self.generate_srt(segments, srt_path)
            
            # Get platform-specific style
            style = self._get_platform_style(platform)
            
            # Burn subtitles
            result = self.burn_subtitles(video_path, srt_path, output_path, style)
            
            # Clean up temporary SRT file
            if srt_path.exists():
                srt_path.unlink()
            
            return result
            
        except Exception as e:
            raise VideoProcessingError(f"Failed to add captions: {str(e)}")
    
    def _format_srt_timestamp(self, seconds: float) -> str:
        """
        Format timestamp for SRT format (HH:MM:SS,mmm)
        
        Args:
            seconds: Time in seconds
            
        Returns:
            Formatted timestamp string
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        milliseconds = int((seconds % 1) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"
    
    def _split_text_into_lines(
        self,
        text: str,
        max_chars_per_line: int,
        max_lines: int
    ) -> str:
        """
        Split text into multiple lines for subtitles
        
        Args:
            text: Text to split
            max_chars_per_line: Maximum characters per line
            max_lines: Maximum number of lines
            
        Returns:
            Text split into lines
        """
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            word_length = len(word) + (1 if current_line else 0)  # +1 for space
            
            if current_length + word_length <= max_chars_per_line:
                current_line.append(word)
                current_length += word_length
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
                
                if len(lines) >= max_lines:
                    break
        
        if current_line and len(lines) < max_lines:
            lines.append(' '.join(current_line))
        
        return '\n'.join(lines)
    
    def _build_subtitle_filter(
        self,
        srt_path: Path,
        style: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Build FFmpeg subtitle filter parameters
        
        Args:
            srt_path: Path to SRT file
            style: Styling configuration
            
        Returns:
            Dictionary of filter parameters
        """
        # Note: FFmpeg subtitle filter has limited styling options
        # For advanced styling, we'd need to use ASS format or drawtext
        return {
            'force_style': self._format_style_string(style)
        }
    
    def _format_style_string(self, style: Dict[str, Any]) -> str:
        """
        Format style dictionary into FFmpeg style string
        
        Args:
            style: Style configuration
            
        Returns:
            Formatted style string
        """
        style_parts = []
        
        if 'font_name' in style:
            style_parts.append(f"FontName={style['font_name']}")
        if 'font_size' in style:
            style_parts.append(f"FontSize={style['font_size']}")
        if 'primary_color' in style:
            style_parts.append(f"PrimaryColour={style['primary_color']}")
        if 'outline_color' in style:
            style_parts.append(f"OutlineColour={style['outline_color']}")
        if 'bold' in style and style['bold']:
            style_parts.append("Bold=1")
        if 'alignment' in style:
            style_parts.append(f"Alignment={style['alignment']}")
        
        return ','.join(style_parts)
    
    def _get_default_subtitle_style(self) -> Dict[str, Any]:
        """
        Get default subtitle styling
        
        Returns:
            Default style configuration
        """
        return {
            'font_name': 'Arial',
            'font_size': 24,
            'primary_color': '&HFFFFFF',  # White
            'outline_color': '&H000000',  # Black
            'bold': True,
            'alignment': 2,  # Bottom center
        }
    
    def _get_platform_style(self, platform: str) -> Dict[str, Any]:
        """
        Get platform-specific subtitle styling
        
        Args:
            platform: Platform name
            
        Returns:
            Platform-specific style configuration
        """
        platform = platform.lower()
        
        if platform == "instagram":
            return {
                'font_name': 'Arial',
                'font_size': 28,
                'primary_color': '&HFFFFFF',  # White
                'outline_color': '&H000000',  # Black
                'bold': True,
                'alignment': 2,  # Bottom center
            }
        elif platform == "tiktok":
            return {
                'font_name': 'Arial',
                'font_size': 32,
                'primary_color': '&HFFFFFF',  # White
                'outline_color': '&H000000',  # Black
                'bold': True,
                'alignment': 2,  # Bottom center
            }
        elif platform == "youtube":
            return {
                'font_name': 'Arial',
                'font_size': 26,
                'primary_color': '&HFFFFFF',  # White
                'outline_color': '&H000000',  # Black
                'bold': True,
                'alignment': 2,  # Bottom center
            }
        else:
            return self._get_default_subtitle_style()
