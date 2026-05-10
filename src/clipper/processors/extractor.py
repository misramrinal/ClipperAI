"""Video and audio extraction processor"""

import ffmpeg
import os
from pathlib import Path
from typing import Tuple, Optional

from ..core.models import VideoInfo
from ..core.exceptions import VideoExtractionError
from ..config.manager import ProcessingConfig


class VideoExtractor:
    """Extract audio from video and get video metadata"""
    
    def __init__(self, config: ProcessingConfig):
        """
        Initialize video extractor
        
        Args:
            config: Processing configuration
        """
        self.config = config
        self._setup_ffmpeg_path()
    
    def _setup_ffmpeg_path(self):
        """Setup FFmpeg path if specified in environment or config"""
        ffmpeg_path = os.getenv('FFMPEG_PATH')
        if ffmpeg_path:
            # Convert relative path to absolute if needed
            ffmpeg_bin = Path(ffmpeg_path)
            if not ffmpeg_bin.is_absolute():
                # Resolve relative to project root (where .env is)
                ffmpeg_bin = Path.cwd() / ffmpeg_bin
            
            if ffmpeg_bin.exists():
                os.environ['PATH'] = str(ffmpeg_bin.absolute()) + os.pathsep + os.environ.get('PATH', '')
    
    def extract_audio(self, video_path: Path) -> Path:
        """
        Extract audio from video as 16kHz mono WAV
        
        Args:
            video_path: Path to input video
            
        Returns:
            Path to extracted audio file
            
        Raises:
            VideoExtractionError: If extraction fails
        """
        if not video_path.exists():
            raise VideoExtractionError(f"Video file does not exist: {video_path}")
        
        output_path = video_path.parent / f"{video_path.stem}_audio.wav"
        
        try:
            (
                ffmpeg
                .input(str(video_path))
                .output(
                    str(output_path),
                    acodec='pcm_s16le',
                    ac=1,  # mono
                    ar=16000  # 16kHz sample rate
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            return output_path
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode('utf-8') if e.stderr else str(e)
            raise VideoExtractionError(f"Failed to extract audio: {error_msg}")
        except Exception as e:
            raise VideoExtractionError(f"Unexpected error during audio extraction: {str(e)}")
    
    def get_video_info(self, video_path: Path) -> VideoInfo:
        """
        Get video metadata
        
        Args:
            video_path: Path to video file
            
        Returns:
            VideoInfo with metadata
            
        Raises:
            VideoExtractionError: If probe fails
        """
        if not video_path.exists():
            raise VideoExtractionError(f"Video file does not exist: {video_path}")
        
        try:
            probe = ffmpeg.probe(str(video_path))
            
            # Find video and audio streams
            video_stream = None
            audio_stream = None
            
            for stream in probe.get('streams', []):
                if stream['codec_type'] == 'video' and video_stream is None:
                    video_stream = stream
                elif stream['codec_type'] == 'audio' and audio_stream is None:
                    audio_stream = stream
            
            if not video_stream:
                raise VideoExtractionError("No video stream found in file")
            
            if not audio_stream:
                raise VideoExtractionError("No audio stream found in file")
            
            # Calculate FPS
            fps_str = video_stream.get('r_frame_rate', '30/1')
            if '/' in fps_str:
                num, denom = fps_str.split('/')
                fps = float(num) / float(denom)
            else:
                fps = float(fps_str)
            
            return VideoInfo(
                duration=float(probe['format']['duration']),
                width=int(video_stream['width']),
                height=int(video_stream['height']),
                fps=fps,
                video_codec=video_stream['codec_name'],
                audio_codec=audio_stream['codec_name']
            )
        except ffmpeg.Error as e:
            error_msg = e.stderr.decode('utf-8') if e.stderr else str(e)
            raise VideoExtractionError(f"Failed to probe video: {error_msg}")
        except KeyError as e:
            raise VideoExtractionError(f"Missing required video metadata: {str(e)}")
        except Exception as e:
            raise VideoExtractionError(f"Unexpected error probing video: {str(e)}")
    
    def validate_video(self, video_path: Path) -> Tuple[bool, Optional[str]]:
        """
        Validate video file meets requirements
        
        Args:
            video_path: Path to video file
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not video_path.exists():
            return False, "Video file does not exist"
        
        try:
            info = self.get_video_info(video_path)
            
            # Check duration constraints
            if info.duration < 300:  # 5 minutes minimum
                return False, f"Video too short (minimum 5 minutes, got {info.duration:.1f}s)"
            
            if info.duration > 14400:  # 4 hours maximum
                return False, f"Video too long (maximum 4 hours, got {info.duration:.1f}s)"
            
            # Check resolution constraints
            if info.width < 640 or info.height < 360:
                return False, f"Video resolution too low (minimum 640x360, got {info.width}x{info.height})"
            
            return True, None
            
        except VideoExtractionError as e:
            return False, f"Invalid video file: {str(e)}"
        except Exception as e:
            return False, f"Validation error: {str(e)}"
