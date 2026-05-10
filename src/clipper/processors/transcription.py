"""Transcription service using faster-whisper"""

from faster_whisper import WhisperModel
from pathlib import Path
from typing import Optional
import hashlib
import uuid

from ..core.models import Transcript, TranscriptSegment, Word
from ..core.exceptions import TranscriptionError
from ..config.manager import APIConfig
from ..storage.manager import StorageManager


class TranscriptionService:
    """Transcribe audio using faster-whisper with caching"""
    
    def __init__(self, config: APIConfig, storage: StorageManager):
        """
        Initialize transcription service
        
        Args:
            config: API configuration
            storage: Storage manager for caching
        """
        self.config = config
        self.storage = storage
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load Whisper model"""
        try:
            # Determine compute type based on device
            if self.config.whisper_device == "cpu":
                compute_type = self.config.whisper_compute_type or "int8"
            else:
                compute_type = self.config.whisper_compute_type or "float16"
            
            self.model = WhisperModel(
                model_size_or_path=self.config.whisper_model,
                device=self.config.whisper_device,
                compute_type=compute_type
            )
        except Exception as e:
            raise TranscriptionError(f"Failed to load Whisper model: {str(e)}")
    
    def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        use_cache: bool = True
    ) -> Transcript:
        """
        Transcribe audio file with word-level timestamps
        
        Args:
            audio_path: Path to audio file
            language: Language code (e.g., 'en') or None for auto-detect
            use_cache: Whether to use cached transcripts
            
        Returns:
            Transcript with word-level timestamps
            
        Raises:
            TranscriptionError: If transcription fails
        """
        if not audio_path.exists():
            raise TranscriptionError(f"Audio file does not exist: {audio_path}")
        
        # Check cache
        if use_cache:
            video_hash = self._hash_file(audio_path)
            cached = self.storage.get_cached_transcript(video_hash)
            if cached:
                return cached
        
        # Transcribe
        try:
            segments, info = self.model.transcribe(
                str(audio_path),
                word_timestamps=True,
                language=language,
                vad_filter=True,  # Voice activity detection
                vad_parameters=dict(min_silence_duration_ms=500)
            )
            
            # Convert to our format
            transcript = self._convert_to_transcript(segments, info, audio_path)
            
            # Cache result
            if use_cache:
                self.storage.cache_transcript(video_hash, transcript)
            
            return transcript
            
        except Exception as e:
            raise TranscriptionError(f"Failed to transcribe audio: {str(e)}")
    
    def _convert_to_transcript(self, segments, info, audio_path: Path) -> Transcript:
        """
        Convert faster-whisper output to our Transcript model
        
        Args:
            segments: faster-whisper segments iterator
            info: Transcription info object
            audio_path: Path to audio file
            
        Returns:
            Transcript object
        """
        transcript_segments = []
        
        try:
            for i, segment in enumerate(segments):
                words = []
                
                # Extract words if available
                if hasattr(segment, 'words') and segment.words:
                    for word in segment.words:
                        words.append(
                            Word(
                                text=word.word.strip(),
                                start_time=word.start,
                                end_time=word.end,
                                confidence=word.probability
                            )
                        )
                
                transcript_segments.append(
                    TranscriptSegment(
                        id=i,
                        start_time=segment.start,
                        end_time=segment.end,
                        text=segment.text.strip(),
                        words=words
                    )
                )
            
            # Generate video ID
            video_id = self._generate_video_id(audio_path)
            
            # Get duration from info or last segment
            if hasattr(info, 'duration') and info.duration:
                duration = info.duration
            elif transcript_segments:
                duration = transcript_segments[-1].end_time
            else:
                duration = 0.0
            
            # Get language
            language = info.language if hasattr(info, 'language') else 'unknown'
            
            return Transcript(
                video_id=video_id,
                language=language,
                duration=duration,
                segments=transcript_segments
            )
            
        except Exception as e:
            raise TranscriptionError(f"Failed to convert transcript format: {str(e)}")
    
    def _hash_file(self, file_path: Path) -> str:
        """
        Generate hash for cache key based on file content
        
        Args:
            file_path: Path to file
            
        Returns:
            SHA256 hash string
        """
        hasher = hashlib.sha256()
        
        try:
            file_size = file_path.stat().st_size
            
            # For small files, hash entire file
            if file_size < 10 * 1024 * 1024:  # 10MB
                hasher.update(file_path.read_bytes())
            else:
                # For large files, hash first 1MB, last 1MB, and size
                with open(file_path, 'rb') as f:
                    # First 1MB
                    hasher.update(f.read(1024 * 1024))
                    
                    # Seek to last 1MB
                    f.seek(max(0, file_size - 1024 * 1024))
                    hasher.update(f.read(1024 * 1024))
                    
                    # Add file size
                    hasher.update(str(file_size).encode())
            
            return hasher.hexdigest()
            
        except Exception as e:
            raise TranscriptionError(f"Failed to hash file: {str(e)}")
    
    def _generate_video_id(self, audio_path: Path) -> str:
        """
        Generate unique video ID
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Unique video ID
        """
        # Use file name and hash for semi-stable ID
        file_hash = self._hash_file(audio_path)
        return f"{audio_path.stem}_{file_hash[:8]}"
