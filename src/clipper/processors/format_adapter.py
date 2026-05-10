"""Format adaptation for platform-specific video requirements"""

import ffmpeg
from pathlib import Path
from typing import Dict, Any, Tuple, Optional
from ..core.exceptions import VideoProcessingError
from ..config.manager import ProcessingConfig, PlatformConfig


class FormatAdapter:
    """Handles video format adaptation for different platforms"""
    
    def __init__(self, config: ProcessingConfig):
        """
        Initialize FormatAdapter
        
        Args:
            config: Processing configuration
        """
        self.config = config
    
    def format_for_platform(
        self,
        video_path: Path,
        platform: str,
        output_path: Path,
        platform_config: Optional[PlatformConfig] = None
    ) -> Path:
        """
        Format video for specific platform requirements
        
        Args:
            video_path: Path to source video
            platform: Target platform (instagram, tiktok, youtube)
            output_path: Path where formatted video should be saved
            platform_config: Optional platform configuration override
            
        Returns:
            Path to the formatted video
            
        Raises:
            VideoProcessingError: If formatting fails
        """
        if not video_path.exists():
            raise VideoProcessingError(f"Video not found: {video_path}")
        
        # Get platform configuration
        if platform_config is None:
            # Use default platform settings
            platform_config = self._get_default_platform_config(platform)
        
        # Get current video info
        probe = ffmpeg.probe(str(video_path))
        video_stream = next((s for s in probe['streams'] if s['codec_type'] == 'video'), None)
        
        if not video_stream:
            raise VideoProcessingError("No video stream found in input file")
        
        current_width = int(video_stream['width'])
        current_height = int(video_stream['height'])
        
        # Calculate target dimensions based on aspect ratio
        target_width, target_height = self._calculate_dimensions(
            current_width,
            current_height,
            platform_config.aspect_ratio
        )
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Apply format transformations
            video_stream = ffmpeg.input(str(video_path))['v']
            audio_stream = ffmpeg.input(str(video_path))['a']
            
            # Apply crop/scale based on aspect ratio
            if platform_config.aspect_ratio == "9:16":
                # Portrait mode - crop center for vertical video
                video_stream = self._apply_vertical_format(video_stream, current_width, current_height, target_width, target_height)
            elif platform_config.aspect_ratio == "1:1":
                # Square format
                video_stream = self._apply_square_format(video_stream, current_width, current_height, target_width, target_height)
            else:
                # Default to 16:9 landscape
                video_stream = self._apply_landscape_format(video_stream, current_width, current_height, target_width, target_height)
            
            # Apply platform-specific encoding settings
            output = ffmpeg.output(
                video_stream,
                audio_stream,
                str(output_path),
                **self._get_platform_encoding_params(platform_config)
            )
            
            output.overwrite_output().run(capture_stdout=True, capture_stderr=True, quiet=True)
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to format video for {platform}: {error_msg}")
        except Exception as e:
            raise VideoProcessingError(f"Unexpected error formatting video: {str(e)}")
    
    def convert_to_vertical(
        self,
        video_path: Path,
        output_path: Path,
        width: int = 1080,
        height: int = 1920
    ) -> Path:
        """
        Convert video to vertical 9:16 format
        
        Args:
            video_path: Path to source video
            output_path: Path where converted video should be saved
            width: Target width (default: 1080)
            height: Target height (default: 1920)
            
        Returns:
            Path to the converted video
            
        Raises:
            VideoProcessingError: If conversion fails
        """
        if not video_path.exists():
            raise VideoProcessingError(f"Video not found: {video_path}")
        
        try:
            # Get current video dimensions
            probe = ffmpeg.probe(str(video_path))
            video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
            current_width = int(video_stream['width'])
            current_height = int(video_stream['height'])
            
            # Apply smart crop to center (focus on content)
            video = ffmpeg.input(str(video_path))['v']
            audio = ffmpeg.input(str(video_path))['a']
            video = self._apply_vertical_format(video, current_width, current_height, width, height)
            
            ffmpeg.output(
                video,
                audio,
                str(output_path),
                vcodec='libx264',
                acodec='aac',
                video_bitrate='5000k',
                audio_bitrate='192k'
            ).overwrite_output().run(capture_stdout=True, capture_stderr=True, quiet=True)
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to convert to vertical: {error_msg}")
    
    def resize_video(
        self,
        video_path: Path,
        output_path: Path,
        width: int,
        height: int,
        maintain_aspect: bool = True
    ) -> Path:
        """
        Resize video to specific dimensions
        
        Args:
            video_path: Path to source video
            output_path: Path where resized video should be saved
            width: Target width
            height: Target height
            maintain_aspect: Whether to maintain aspect ratio
            
        Returns:
            Path to the resized video
            
        Raises:
            VideoProcessingError: If resizing fails
        """
        if not video_path.exists():
            raise VideoProcessingError(f"Video not found: {video_path}")
        
        try:
            video = ffmpeg.input(str(video_path))['v']
            audio = ffmpeg.input(str(video_path))['a']
            
            if maintain_aspect:
                # Scale with aspect ratio maintained
                video = video.filter('scale', width, height, force_original_aspect_ratio='decrease')
                video = video.filter('pad', width, height, '(ow-iw)/2', '(oh-ih)/2')
            else:
                # Force exact dimensions
                video = video.filter('scale', width, height)
            
            ffmpeg.output(
                video,
                audio,
                str(output_path),
                vcodec='libx264',
                acodec='aac'
            ).overwrite_output().run(capture_stdout=True, capture_stderr=True, quiet=True)
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to resize video: {error_msg}")
    
    def _apply_vertical_format(
        self,
        stream,
        current_width: int,
        current_height: int,
        target_width: int,
        target_height: int
    ):
        """Apply vertical 9:16 formatting with smart crop"""
        # Calculate crop dimensions to get 9:16 aspect ratio
        current_aspect = current_width / current_height
        target_aspect = 9 / 16
        
        if current_aspect > target_aspect:
            # Video is too wide - crop sides
            crop_width = int(current_height * target_aspect)
            crop_height = current_height
            x_offset = (current_width - crop_width) // 2
            y_offset = 0
        else:
            # Video is too tall - crop top/bottom
            crop_width = current_width
            crop_height = int(current_width / target_aspect)
            x_offset = 0
            y_offset = (current_height - crop_height) // 2
        
        # Crop and scale
        stream = stream.filter('crop', crop_width, crop_height, x_offset, y_offset)
        stream = stream.filter('scale', target_width, target_height)
        
        return stream
    
    def _apply_square_format(
        self,
        stream,
        current_width: int,
        current_height: int,
        target_width: int,
        target_height: int
    ):
        """Apply square 1:1 formatting"""
        # Crop to square
        min_dimension = min(current_width, current_height)
        x_offset = (current_width - min_dimension) // 2
        y_offset = (current_height - min_dimension) // 2
        
        stream = stream.filter('crop', min_dimension, min_dimension, x_offset, y_offset)
        stream = stream.filter('scale', target_width, target_height)
        
        return stream
    
    def _apply_landscape_format(
        self,
        stream,
        current_width: int,
        current_height: int,
        target_width: int,
        target_height: int
    ):
        """Apply landscape 16:9 formatting"""
        # Scale to target dimensions maintaining aspect ratio
        stream = stream.filter('scale', target_width, target_height, force_original_aspect_ratio='decrease')
        stream = stream.filter('pad', target_width, target_height, '(ow-iw)/2', '(oh-ih)/2', color='black')
        
        return stream
    
    def _calculate_dimensions(
        self,
        current_width: int,
        current_height: int,
        aspect_ratio: str
    ) -> Tuple[int, int]:
        """
        Calculate target dimensions based on aspect ratio
        
        Args:
            current_width: Current video width
            current_height: Current video height
            aspect_ratio: Target aspect ratio (e.g., "9:16", "1:1", "16:9")
            
        Returns:
            Tuple of (target_width, target_height)
        """
        # Parse aspect ratio
        if ":" in aspect_ratio:
            w_ratio, h_ratio = map(int, aspect_ratio.split(":"))
        else:
            # Default to 16:9
            w_ratio, h_ratio = 16, 9
        
        # Standard resolutions based on aspect ratio
        if aspect_ratio == "9:16":
            # Vertical (Instagram Stories, TikTok)
            return (1080, 1920)
        elif aspect_ratio == "1:1":
            # Square (Instagram Feed)
            return (1080, 1080)
        else:
            # Landscape (YouTube)
            return (1920, 1080)
    
    def _get_platform_encoding_params(self, platform_config: PlatformConfig) -> Dict[str, Any]:
        """
        Get encoding parameters for platform
        
        Args:
            platform_config: Platform configuration
            
        Returns:
            Dictionary of encoding parameters
        """
        return {
            'vcodec': 'libx264',
            'acodec': 'aac',
            'video_bitrate': '5000k',
            'audio_bitrate': '192k',
            'preset': 'medium',
            'crf': '23',
            'pix_fmt': 'yuv420p',  # Ensure compatibility
            'movflags': '+faststart',
        }
    
    def _get_default_platform_config(self, platform: str) -> PlatformConfig:
        """
        Get default platform configuration
        
        Args:
            platform: Platform name
            
        Returns:
            PlatformConfig object
        """
        platform = platform.lower()
        
        if platform == "instagram":
            return PlatformConfig(
                aspect_ratio="9:16",
                max_duration=90,
                captions_required=True
            )
        elif platform == "tiktok":
            return PlatformConfig(
                aspect_ratio="9:16",
                max_duration=180,
                captions_required=True
            )
        elif platform == "youtube":
            return PlatformConfig(
                aspect_ratio="9:16",
                max_duration=60,
                captions_required=True
            )
        else:
            # Default to Instagram-like settings
            return PlatformConfig(
                aspect_ratio="9:16",
                max_duration=90,
                captions_required=True
            )
