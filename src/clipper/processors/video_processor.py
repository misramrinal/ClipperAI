"""Video processing for cutting and manipulating clips"""

import ffmpeg
from pathlib import Path
from typing import Dict, Any, Optional
from ..core.exceptions import VideoProcessingError
from ..config.manager import ProcessingConfig


class VideoProcessor:
    """Handles video cutting and manipulation operations"""
    
    def __init__(self, config: ProcessingConfig):
        """
        Initialize VideoProcessor
        
        Args:
            config: Processing configuration
        """
        self.config = config
    
    def cut_clip(
        self,
        source_video: Path,
        start_time: float,
        end_time: float,
        output_path: Path,
        add_padding: bool = True
    ) -> Path:
        """
        Cut a clip from source video at specified timestamps
        
        Args:
            source_video: Path to source video file
            start_time: Start time in seconds
            end_time: End time in seconds
            output_path: Path where clip should be saved
            add_padding: Whether to add padding around the clip
            
        Returns:
            Path to the generated clip
            
        Raises:
            VideoProcessingError: If clip cutting fails
        """
        if not source_video.exists():
            raise VideoProcessingError(f"Source video not found: {source_video}")
        
        if start_time >= end_time:
            raise VideoProcessingError(
                f"Invalid time range: start ({start_time}s) >= end ({end_time}s)"
            )
        
        # Calculate actual timestamps with padding
        duration = end_time - start_time
        padding = self.config.padding_seconds if add_padding else 0.0
        
        actual_start = max(0, start_time - padding)
        actual_duration = duration + (2 * padding)
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Cut the clip using ffmpeg
            (
                ffmpeg
                .input(str(source_video), ss=actual_start, t=actual_duration)
                .output(
                    str(output_path),
                    vcodec='libx264',
                    acodec='aac',
                    **self._get_encoding_params()
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True, quiet=True)
            )
            
            if not output_path.exists():
                raise VideoProcessingError("Clip was not created successfully")
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to cut clip: {error_msg}")
        except Exception as e:
            raise VideoProcessingError(f"Unexpected error cutting clip: {str(e)}")
    
    def concatenate_clips(
        self,
        clip_paths: list[Path],
        output_path: Path
    ) -> Path:
        """
        Concatenate multiple clips into a single video
        
        Args:
            clip_paths: List of paths to clips to concatenate
            output_path: Path where concatenated video should be saved
            
        Returns:
            Path to the concatenated video
            
        Raises:
            VideoProcessingError: If concatenation fails
        """
        if not clip_paths:
            raise VideoProcessingError("No clips provided for concatenation")
        
        for clip_path in clip_paths:
            if not clip_path.exists():
                raise VideoProcessingError(f"Clip not found: {clip_path}")
        
        # Create concat file
        concat_file = output_path.parent / "concat_list.txt"
        try:
            with open(concat_file, 'w') as f:
                for clip_path in clip_paths:
                    # FFmpeg concat requires absolute paths with forward slashes
                    abs_path = str(clip_path.resolve()).replace('\\', '/')
                    f.write(f"file '{abs_path}'\n")
            
            # Concatenate using concat demuxer
            (
                ffmpeg
                .input(str(concat_file), format='concat', safe=0)
                .output(
                    str(output_path),
                    c='copy'  # Copy streams without re-encoding
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True, quiet=True)
            )
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to concatenate clips: {error_msg}")
        except Exception as e:
            raise VideoProcessingError(f"Unexpected error concatenating: {str(e)}")
        finally:
            # Clean up concat file
            if concat_file.exists():
                concat_file.unlink()
    
    def trim_to_duration(
        self,
        video_path: Path,
        max_duration: float,
        output_path: Path
    ) -> Path:
        """
        Trim video to maximum duration
        
        Args:
            video_path: Path to video to trim
            max_duration: Maximum duration in seconds
            output_path: Path where trimmed video should be saved
            
        Returns:
            Path to the trimmed video
            
        Raises:
            VideoProcessingError: If trimming fails
        """
        if not video_path.exists():
            raise VideoProcessingError(f"Video not found: {video_path}")
        
        try:
            (
                ffmpeg
                .input(str(video_path), t=max_duration)
                .output(
                    str(output_path),
                    vcodec='copy',
                    acodec='copy'
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True, quiet=True)
            )
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to trim video: {error_msg}")
    
    def extract_frame(
        self,
        video_path: Path,
        timestamp: float,
        output_path: Path
    ) -> Path:
        """
        Extract a single frame from video at specified timestamp
        
        Args:
            video_path: Path to video file
            timestamp: Timestamp in seconds
            output_path: Path where frame should be saved (as image)
            
        Returns:
            Path to the extracted frame
            
        Raises:
            VideoProcessingError: If frame extraction fails
        """
        if not video_path.exists():
            raise VideoProcessingError(f"Video not found: {video_path}")
        
        try:
            (
                ffmpeg
                .input(str(video_path), ss=timestamp)
                .output(
                    str(output_path),
                    vframes=1,
                    format='image2'
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True, quiet=True)
            )
            
            return output_path
            
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode() if e.stderr else str(e)
            raise VideoProcessingError(f"Failed to extract frame: {error_msg}")
    
    def _get_encoding_params(self) -> Dict[str, Any]:
        """
        Get FFmpeg encoding parameters
        
        Returns:
            Dictionary of encoding parameters
        """
        return {
            'video_bitrate': '5000k',
            'audio_bitrate': '192k',
            'preset': 'medium',
            'crf': '23',  # Constant Rate Factor (quality: 0=best, 51=worst)
            'movflags': '+faststart',  # Enable streaming
        }
