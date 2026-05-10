# Clipper Implementation Plan
## Phase-Wise Development with Agent Boundaries & Testing Strategy

**Document Version**: 1.0  
**Last Updated**: May 7, 2026  
**Estimated Total Duration**: 10-12 weeks  
**Development Approach**: Incremental, Test-Driven Development (TDD)

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture & Agent Boundaries](#architecture--agent-boundaries)
3. [Phase 1: Foundation & Core Infrastructure](#phase-1-foundation--core-infrastructure)
4. [Phase 2: Transcription Layer](#phase-2-transcription-layer)
5. [Phase 3: Analysis Agents](#phase-3-analysis-agents)
6. [Phase 4: Orchestration & Selection](#phase-4-orchestration--selection)
7. [Phase 5: Video Processing & Output](#phase-5-video-processing--output)
8. [Phase 6: Integration & Polish](#phase-6-integration--polish)
9. [Testing Strategy](#testing-strategy)
10. [Deployment & DevOps](#deployment--devops)

---

## Project Overview

### Goals
Build an AI-powered video clip generation system that:
- Transforms long-form videos into platform-optimized short clips
- Uses local faster-whisper for transcription
- Leverages Google Gemini for intelligent content analysis
- Runs entirely on localhost with minimal API costs

### Key Metrics
- **Performance**: Process 1-hour video in <5 minutes (CPU) or <3 minutes (GPU)
- **Quality**: >80% of generated clips should be high quality
- **Cost**: <$0.15 per hour of video processed
- **Test Coverage**: >85% code coverage
- **Reliability**: <1% failure rate

---

## Architecture & Agent Boundaries

### System Components

```mermaid
flowchart TB
    CLI[CLI Interface]
    Config[Configuration Manager]
    
    subgraph Foundation
        VideoExtractor[Video Extractor]
        AudioExtractor[Audio Extractor]
        TranscriptionService[Transcription Service]
    end
    
    subgraph AnalysisAgents [Analysis Agents Layer]
        ContentAgent[Content Analysis Agent]
        EmotionAgent[Emotion Detection Agent]
        TopicAgent[Topic Segmentation Agent]
        EngagementAgent[Engagement Hook Agent]
    end
    
    subgraph Orchestration [Orchestration Layer]
        OrchestratorAgent[Orchestrator Agent]
        ProposalAgent[Clip Proposal Agent]
        QAAgent[Quality Assurance Agent]
    end
    
    subgraph Processing [Processing Layer]
        VideoProcessor[Video Processor]
        FormatAdapter[Format Adapter]
        CaptionGenerator[Caption Generator]
    end
    
    Storage[Storage Manager]
    
    CLI --> Config
    CLI --> VideoExtractor
    VideoExtractor --> AudioExtractor
    AudioExtractor --> TranscriptionService
    TranscriptionService --> OrchestratorAgent
    
    OrchestratorAgent --> ContentAgent
    OrchestratorAgent --> EmotionAgent
    OrchestratorAgent --> TopicAgent
    OrchestratorAgent --> EngagementAgent
    
    ContentAgent --> ProposalAgent
    EmotionAgent --> ProposalAgent
    TopicAgent --> ProposalAgent
    EngagementAgent --> ProposalAgent
    
    ProposalAgent --> QAAgent
    QAAgent --> VideoProcessor
    VideoProcessor --> FormatAdapter
    FormatAdapter --> CaptionGenerator
    
    Storage -.-> TranscriptionService
    Storage -.-> OrchestratorAgent
    Storage -.-> VideoProcessor
```

### Agent Boundaries

Each agent has clearly defined:
- **Input Contract**: Exact data structure it receives
- **Output Contract**: Exact data structure it produces
- **Responsibilities**: What it does (and doesn't do)
- **Dependencies**: What it depends on
- **Error Handling**: How it handles failures

---

## Phase 1: Foundation & Core Infrastructure
**Duration**: 1.5 weeks  
**Goal**: Set up project structure, configuration, and basic utilities

### 1.1 Project Setup (Days 1-2)

#### Tasks
- [ ] Initialize Git repository
- [ ] Set up Python project structure
- [ ] Configure virtual environment
- [ ] Install base dependencies
- [ ] Set up development tools (black, ruff, mypy, pytest)
- [ ] Create initial README and documentation

#### Directory Structure
```
clipper/
├── src/
│   └── clipper/
│       ├── __init__.py
│       ├── cli/              # CLI commands
│       ├── core/             # Core utilities
│       ├── agents/           # AI agents
│       ├── processors/       # Video/audio processing
│       ├── storage/          # Data persistence
│       └── config/           # Configuration
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── docs/
├── scripts/
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── pytest.ini
└── README.md
```

#### Deliverables
- [x] Project repository initialized
- [x] CI/CD pipeline configured (GitHub Actions)
- [x] Development environment documented
- [x] Linting and formatting configured

#### Unit Tests
```python
# tests/unit/test_project_setup.py
def test_python_version():
    """Verify Python 3.10+ is being used"""
    assert sys.version_info >= (3, 10)

def test_all_dependencies_installed():
    """Verify all required packages are available"""
    import typer, rich, pydantic, ffmpeg
    # etc...
```

---

### 1.2 Configuration Manager (Days 2-3)

#### Component: `src/clipper/config/manager.py`

**Responsibilities**:
- Load configuration from YAML/ENV
- Validate configuration
- Provide typed access to config values
- Handle defaults

**Input Contract**:
```python
# Config file path or environment variables
```

**Output Contract**:
```python
@dataclass
class ClipperConfig:
    api: APIConfig
    defaults: DefaultsConfig
    platforms: Dict[str, PlatformConfig]
    agents: AgentConfig
    processing: ProcessingConfig
```

**Implementation**:
```python
from pydantic import BaseSettings, Field
from typing import Optional
import yaml

class APIConfig(BaseSettings):
    gemini_api_key: str = Field(..., env="GEMINI_API_KEY")
    whisper_model: str = "base"
    whisper_device: str = "cpu"
    gemini_model: str = "gemini-1.5-flash"
    
    class Config:
        env_file = ".env"

class ConfigManager:
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._get_default_config_path()
        self.config = self._load_config()
    
    def _load_config(self) -> ClipperConfig:
        """Load and validate configuration"""
        pass
    
    def get_api_config(self) -> APIConfig:
        """Get API configuration"""
        return self.config.api
    
    def get_platform_config(self, platform: str) -> PlatformConfig:
        """Get platform-specific configuration"""
        return self.config.platforms[platform]
```

#### Unit Tests
```python
# tests/unit/config/test_config_manager.py

def test_config_loads_from_yaml():
    """Test configuration loads from YAML file"""
    config = ConfigManager("tests/fixtures/test_config.yaml")
    assert config.get_api_config().whisper_model == "base"

def test_config_loads_from_env(monkeypatch):
    """Test configuration loads from environment"""
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    config = ConfigManager()
    assert config.get_api_config().gemini_api_key == "test-key"

def test_config_validation_fails_on_invalid():
    """Test configuration validation catches errors"""
    with pytest.raises(ValidationError):
        ConfigManager("tests/fixtures/invalid_config.yaml")

def test_config_provides_defaults():
    """Test default values are provided"""
    config = ConfigManager()
    assert config.get_api_config().whisper_model == "base"
    assert config.get_api_config().whisper_device == "cpu"

def test_platform_config_retrieval():
    """Test platform-specific config retrieval"""
    config = ConfigManager()
    instagram = config.get_platform_config("instagram")
    assert instagram.aspect_ratio == "9:16"
    assert instagram.max_duration == 90
```

---

### 1.3 Storage Manager (Days 3-4)

#### Component: `src/clipper/storage/manager.py`

**Responsibilities**:
- Manage SQLite database connections
- Cache transcripts and analysis results
- Store job metadata
- File system operations

**Input Contract**:
```python
# Job data, transcripts, metadata
```

**Output Contract**:
```python
# Stored/retrieved data with type safety
```

**Implementation**:
```python
from pathlib import Path
import sqlite3
from typing import Optional
import json

class StorageManager:
    def __init__(self, db_path: Path, cache_dir: Path):
        self.db_path = db_path
        self.cache_dir = cache_dir
        self._init_database()
    
    def cache_transcript(self, video_hash: str, transcript: Transcript):
        """Cache transcript to avoid re-processing"""
        pass
    
    def get_cached_transcript(self, video_hash: str) -> Optional[Transcript]:
        """Retrieve cached transcript"""
        pass
    
    def save_job_metadata(self, job: JobMetadata):
        """Save job information"""
        pass
    
    def get_job_history(self) -> List[JobMetadata]:
        """Get processing history"""
        pass
```

#### Unit Tests
```python
# tests/unit/storage/test_storage_manager.py

def test_storage_manager_initializes_database(tmp_path):
    """Test database is created and initialized"""
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    assert (tmp_path / "test.db").exists()

def test_cache_transcript(tmp_path, sample_transcript):
    """Test transcript caching works"""
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    storage.cache_transcript("video123", sample_transcript)
    
    retrieved = storage.get_cached_transcript("video123")
    assert retrieved.duration == sample_transcript.duration

def test_cache_returns_none_for_missing(tmp_path):
    """Test cache returns None for non-existent transcript"""
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    assert storage.get_cached_transcript("nonexistent") is None

def test_save_and_retrieve_job_metadata(tmp_path, sample_job):
    """Test job metadata persistence"""
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    storage.save_job_metadata(sample_job)
    
    history = storage.get_job_history()
    assert len(history) == 1
    assert history[0].job_id == sample_job.job_id

def test_job_history_ordered_by_date(tmp_path):
    """Test job history is ordered correctly"""
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    # Add multiple jobs
    # Verify order
```

---

### 1.4 Data Models (Days 4-5)

#### Component: `src/clipper/core/models.py`

**Responsibilities**:
- Define all data structures
- Pydantic models for validation
- Type safety across the system

**Implementation**:
```python
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from enum import Enum

class Word(BaseModel):
    """Single word with timestamp"""
    text: str
    start_time: float = Field(..., ge=0)
    end_time: float = Field(..., ge=0)
    confidence: float = Field(..., ge=0, le=1)

class TranscriptSegment(BaseModel):
    """Sentence-level transcript segment"""
    id: int
    start_time: float
    end_time: float
    text: str
    words: List[Word]

class Transcript(BaseModel):
    """Complete transcript"""
    video_id: str
    language: str
    duration: float
    segments: List[TranscriptSegment]
    
    @property
    def word_count(self) -> int:
        return sum(len(seg.words) for seg in self.segments)

class ContentMoment(BaseModel):
    """High-value content moment"""
    timestamp_range: Tuple[float, float]
    summary: str
    importance_score: float = Field(..., ge=0, le=10)
    content_type: str  # "fact", "quote", "insight", "advice"
    reasoning: str

class EmotionalMoment(BaseModel):
    """Emotional peak or valley"""
    timestamp_range: Tuple[float, float]
    emotion_type: str  # "excitement", "humor", etc.
    intensity: float = Field(..., ge=0, le=10)
    virality_potential: float = Field(..., ge=0, le=10)
    reasoning: str

class TopicSegment(BaseModel):
    """Coherent topic segment"""
    start_time: float
    end_time: float
    topic_summary: str
    coherence_score: float = Field(..., ge=0, le=10)
    is_self_contained: bool

class EngagementHook(BaseModel):
    """Engagement trigger moment"""
    timestamp: float
    hook_type: str  # "question", "cliffhanger", etc.
    engagement_potential: float = Field(..., ge=0, le=10)
    expected_behavior: str
    hook_text: str

class ClipScores(BaseModel):
    """Multi-dimensional clip scores"""
    virality_score: float = Field(..., ge=0, le=100)
    completeness_score: float = Field(..., ge=0, le=100)
    engagement_score: float = Field(..., ge=0, le=100)
    content_density_score: float = Field(..., ge=0, le=100)
    trend_alignment_score: float = Field(..., ge=0, le=100)
    audio_quality_score: float = Field(..., ge=0, le=100)
    
    @property
    def composite_score(self) -> float:
        """Calculate weighted composite score"""
        # Will be calculated based on platform weights
        return 0.0

class ClipProposal(BaseModel):
    """Proposed clip with metadata"""
    clip_id: str
    start_time: float
    end_time: float
    duration: float
    title: str
    description: str
    reasoning: str
    scores: ClipScores
    key_moments: List[Dict]

class ValidationResult(BaseModel):
    """QA validation result"""
    clip_id: str
    completeness_score: float
    context_independence_score: float
    engagement_score: float
    technical_compliance_score: float
    overall_quality_score: float
    approved: bool
    issues: List[str]
    suggestions: List[str]

class GeneratedClip(BaseModel):
    """Final generated clip"""
    clip_id: str
    proposal: ClipProposal
    file_path: str
    platform: str
    metadata: Dict
```

#### Unit Tests
```python
# tests/unit/core/test_models.py

def test_word_model_validation():
    """Test Word model validates correctly"""
    word = Word(text="hello", start_time=1.0, end_time=1.5, confidence=0.95)
    assert word.text == "hello"
    
    # Test validation
    with pytest.raises(ValidationError):
        Word(text="hi", start_time=-1, end_time=1.5, confidence=0.95)

def test_transcript_word_count():
    """Test transcript word count property"""
    transcript = Transcript(
        video_id="test",
        language="en",
        duration=100,
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0,
                end_time=5,
                text="Hello world",
                words=[
                    Word(text="Hello", start_time=0, end_time=0.5, confidence=0.9),
                    Word(text="world", start_time=0.6, end_time=1.0, confidence=0.95)
                ]
            )
        ]
    )
    assert transcript.word_count == 2

def test_clip_scores_validation():
    """Test ClipScores validates ranges"""
    scores = ClipScores(
        virality_score=85,
        completeness_score=90,
        engagement_score=88,
        content_density_score=75,
        trend_alignment_score=70,
        audio_quality_score=95
    )
    assert 0 <= scores.virality_score <= 100
    
    # Test out of range
    with pytest.raises(ValidationError):
        ClipScores(virality_score=150, ...)
```

---

## Phase 2: Transcription Layer
**Duration**: 1.5 weeks  
**Goal**: Implement video/audio extraction and local transcription

### 2.1 Video & Audio Extraction (Days 6-7)

#### Component: `src/clipper/processors/extractor.py`

**Responsibilities**:
- Extract audio from video files
- Validate video files
- Convert audio to required format

**Input Contract**:
```python
video_path: Path  # Path to video file
```

**Output Contract**:
```python
audio_path: Path  # Path to extracted WAV file (16kHz, mono)
video_info: VideoInfo  # Duration, resolution, codec, etc.
```

**Implementation**:
```python
import ffmpeg
from pathlib import Path
from typing import Tuple

class VideoExtractor:
    def __init__(self, config: ProcessingConfig):
        self.config = config
    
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
            raise VideoExtractionError(f"Failed to extract audio: {e.stderr}")
    
    def get_video_info(self, video_path: Path) -> VideoInfo:
        """Get video metadata"""
        probe = ffmpeg.probe(str(video_path))
        video_stream = next(
            s for s in probe['streams'] if s['codec_type'] == 'video'
        )
        audio_stream = next(
            s for s in probe['streams'] if s['codec_type'] == 'audio'
        )
        
        return VideoInfo(
            duration=float(probe['format']['duration']),
            width=video_stream['width'],
            height=video_stream['height'],
            fps=eval(video_stream['r_frame_rate']),
            video_codec=video_stream['codec_name'],
            audio_codec=audio_stream['codec_name']
        )
    
    def validate_video(self, video_path: Path) -> Tuple[bool, Optional[str]]:
        """Validate video file meets requirements"""
        if not video_path.exists():
            return False, "Video file does not exist"
        
        try:
            info = self.get_video_info(video_path)
            
            if info.duration < 300:  # 5 minutes minimum
                return False, "Video too short (minimum 5 minutes)"
            
            if info.duration > 14400:  # 4 hours maximum
                return False, "Video too long (maximum 4 hours)"
            
            return True, None
        except Exception as e:
            return False, f"Invalid video file: {str(e)}"
```

#### Unit Tests
```python
# tests/unit/processors/test_extractor.py

@pytest.fixture
def sample_video(tmp_path):
    """Generate a test video file"""
    video_path = tmp_path / "test.mp4"
    # Use ffmpeg to generate a 10-second test video
    (
        ffmpeg
        .input('testsrc=duration=10:size=1280x720:rate=30', f='lavfi')
        .input('sine=frequency=440:duration=10', f='lavfi')
        .output(str(video_path), vcodec='libx264', acodec='aac')
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True, quiet=True)
    )
    return video_path

def test_extract_audio(sample_video, tmp_path):
    """Test audio extraction from video"""
    extractor = VideoExtractor(ProcessingConfig())
    audio_path = extractor.extract_audio(sample_video)
    
    assert audio_path.exists()
    assert audio_path.suffix == ".wav"
    
    # Verify audio properties
    probe = ffmpeg.probe(str(audio_path))
    audio_stream = probe['streams'][0]
    assert audio_stream['sample_rate'] == '16000'
    assert audio_stream['channels'] == 1

def test_extract_audio_fails_on_invalid_video(tmp_path):
    """Test extraction fails gracefully on invalid file"""
    extractor = VideoExtractor(ProcessingConfig())
    invalid_path = tmp_path / "nonexistent.mp4"
    
    with pytest.raises(VideoExtractionError):
        extractor.extract_audio(invalid_path)

def test_get_video_info(sample_video):
    """Test video metadata extraction"""
    extractor = VideoExtractor(ProcessingConfig())
    info = extractor.get_video_info(sample_video)
    
    assert info.duration == pytest.approx(10.0, abs=0.1)
    assert info.width == 1280
    assert info.height == 720
    assert info.fps == pytest.approx(30.0)

def test_validate_video_rejects_short_videos(tmp_path):
    """Test validation rejects videos < 5 minutes"""
    # Create 2-minute test video
    short_video = tmp_path / "short.mp4"
    # ... create short video ...
    
    extractor = VideoExtractor(ProcessingConfig())
    valid, error = extractor.validate_video(short_video)
    
    assert not valid
    assert "too short" in error.lower()

def test_validate_video_accepts_valid_videos(sample_video):
    """Test validation accepts valid videos"""
    extractor = VideoExtractor(ProcessingConfig())
    valid, error = extractor.validate_video(sample_video)
    
    # Note: sample_video is 10s, would fail real validation
    # In real test, use proper duration video
```

---

### 2.2 Transcription Service (Days 7-9)

#### Component: `src/clipper/processors/transcription.py`

**Responsibilities**:
- Load and manage Whisper models
- Transcribe audio with word-level timestamps
- Handle GPU/CPU device selection
- Cache results

**Input Contract**:
```python
audio_path: Path  # Path to audio file
language: Optional[str] = None  # Language code or None for auto-detect
```

**Output Contract**:
```python
transcript: Transcript  # Timestamped transcript
```

**Implementation**:
```python
from faster_whisper import WhisperModel
from pathlib import Path
from typing import Optional
import hashlib

class TranscriptionService:
    def __init__(self, config: APIConfig, storage: StorageManager):
        self.config = config
        self.storage = storage
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load Whisper model"""
        self.model = WhisperModel(
            model_size_or_path=self.config.whisper_model,
            device=self.config.whisper_device,
            compute_type="int8" if self.config.whisper_device == "cpu" else "float16"
        )
    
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
        """
        # Check cache
        if use_cache:
            video_hash = self._hash_file(audio_path)
            cached = self.storage.get_cached_transcript(video_hash)
            if cached:
                return cached
        
        # Transcribe
        segments, info = self.model.transcribe(
            str(audio_path),
            word_timestamps=True,
            language=language
        )
        
        # Convert to our format
        transcript = self._convert_to_transcript(segments, info)
        
        # Cache result
        if use_cache:
            self.storage.cache_transcript(video_hash, transcript)
        
        return transcript
    
    def _convert_to_transcript(self, segments, info) -> Transcript:
        """Convert faster-whisper output to our Transcript model"""
        transcript_segments = []
        
        for i, segment in enumerate(segments):
            words = [
                Word(
                    text=word.word,
                    start_time=word.start,
                    end_time=word.end,
                    confidence=word.probability
                )
                for word in segment.words
            ]
            
            transcript_segments.append(
                TranscriptSegment(
                    id=i,
                    start_time=segment.start,
                    end_time=segment.end,
                    text=segment.text,
                    words=words
                )
            )
        
        return Transcript(
            video_id=self._generate_video_id(),
            language=info.language,
            duration=info.duration,
            segments=transcript_segments
        )
    
    def _hash_file(self, file_path: Path) -> str:
        """Generate hash for cache key"""
        hasher = hashlib.sha256()
        hasher.update(file_path.read_bytes()[:1024*1024])  # First 1MB
        hasher.update(file_path.read_bytes()[-1024*1024:])  # Last 1MB
        hasher.update(str(file_path.stat().st_size).encode())
        return hasher.hexdigest()
```

#### Unit Tests
```python
# tests/unit/processors/test_transcription.py

@pytest.fixture
def transcription_service(tmp_path):
    """Create transcription service for testing"""
    config = APIConfig(
        gemini_api_key="test",
        whisper_model="tiny",  # Use smallest model for tests
        whisper_device="cpu"
    )
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    return TranscriptionService(config, storage)

@pytest.fixture
def sample_audio(tmp_path):
    """Generate test audio file"""
    audio_path = tmp_path / "test.wav"
    # Generate 5 seconds of audio with speech
    (
        ffmpeg
        .input('sine=frequency=440:duration=5', f='lavfi')
        .output(str(audio_path), acodec='pcm_s16le', ar=16000, ac=1)
        .overwrite_output()
        .run(quiet=True)
    )
    return audio_path

def test_transcription_service_loads_model(transcription_service):
    """Test Whisper model loads successfully"""
    assert transcription_service.model is not None

def test_transcribe_returns_valid_transcript(transcription_service, sample_audio):
    """Test transcription returns proper Transcript object"""
    transcript = transcription_service.transcribe(sample_audio)
    
    assert isinstance(transcript, Transcript)
    assert transcript.duration > 0
    assert len(transcript.segments) > 0
    assert transcript.language in ['en', 'unknown']

def test_transcribe_includes_word_timestamps(transcription_service, sample_audio):
    """Test word-level timestamps are included"""
    transcript = transcription_service.transcribe(sample_audio)
    
    for segment in transcript.segments:
        assert len(segment.words) > 0
        for word in segment.words:
            assert word.start_time >= 0
            assert word.end_time > word.start_time
            assert 0 <= word.confidence <= 1

def test_transcribe_uses_cache(transcription_service, sample_audio):
    """Test caching mechanism works"""
    # First transcription
    transcript1 = transcription_service.transcribe(sample_audio, use_cache=True)
    
    # Second transcription should use cache
    import time
    start = time.time()
    transcript2 = transcription_service.transcribe(sample_audio, use_cache=True)
    elapsed = time.time() - start
    
    # Cached should be much faster (< 0.1s)
    assert elapsed < 0.1
    assert transcript1.video_id == transcript2.video_id

def test_transcribe_bypasses_cache_when_disabled(transcription_service, sample_audio):
    """Test cache can be bypassed"""
    transcript1 = transcription_service.transcribe(sample_audio, use_cache=False)
    transcript2 = transcription_service.transcribe(sample_audio, use_cache=False)
    
    # Both should complete successfully (not using cache)
    assert transcript1.duration == pytest.approx(transcript2.duration, abs=0.1)

def test_transcribe_handles_language_parameter(transcription_service, sample_audio):
    """Test language parameter is respected"""
    transcript = transcription_service.transcribe(sample_audio, language='en')
    assert transcript.language == 'en'
```

---

### Phase 2 Integration Tests

```python
# tests/integration/test_transcription_pipeline.py

def test_full_transcription_pipeline(tmp_path, sample_video):
    """Test complete pipeline from video to transcript"""
    # Setup
    config = load_test_config()
    storage = StorageManager(tmp_path / "test.db", tmp_path / "cache")
    extractor = VideoExtractor(config.processing)
    transcription = TranscriptionService(config.api, storage)
    
    # Extract audio
    audio_path = extractor.extract_audio(sample_video)
    assert audio_path.exists()
    
    # Transcribe
    transcript = transcription.transcribe(audio_path)
    
    # Verify complete transcript
    assert transcript.duration > 0
    assert len(transcript.segments) > 0
    assert transcript.word_count > 0
    
    # Verify cache was populated
    video_hash = transcription._hash_file(audio_path)
    cached = storage.get_cached_transcript(video_hash)
    assert cached is not None

def test_pipeline_with_invalid_video(tmp_path):
    """Test pipeline fails gracefully with invalid video"""
    config = load_test_config()
    extractor = VideoExtractor(config.processing)
    
    invalid_video = tmp_path / "invalid.mp4"
    invalid_video.write_text("not a video")
    
    with pytest.raises(VideoExtractionError):
        extractor.extract_audio(invalid_video)
```

---

## Phase 3: Analysis Agents
**Duration**: 2 weeks  
**Goal**: Implement all LLM-powered analysis agents

### Agent Development Pattern

Each agent follows the same pattern:
1. Receives transcript or segment
2. Constructs LLM prompt
3. Calls Gemini API
4. Parses JSON response
5. Validates output
6. Returns structured data

### 3.1 Base Agent Class (Days 10-11)

#### Component: `src/clipper/agents/base.py`

**Implementation**:
```python
import google.generativeai as genai
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, TypeVar, Generic
from pydantic import BaseModel
import backoff

T = TypeVar('T', bound=BaseModel)

class BaseAgent(ABC, Generic[T]):
    """Base class for all LLM agents"""
    
    def __init__(self, config: APIConfig):
        self.config = config
        genai.configure(api_key=config.gemini_api_key)
        self.model = genai.GenerativeModel(
            model_name=config.gemini_model,
            generation_config={
                "temperature": self.temperature,
                "max_output_tokens": self.max_tokens,
            }
        )
    
    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Name of the agent"""
        pass
    
    @property
    @abstractmethod
    def temperature(self) -> float:
        """LLM temperature for this agent"""
        pass
    
    @property
    @abstractmethod
    def max_tokens(self) -> int:
        """Max tokens for response"""
        pass
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt for this agent"""
        pass
    
    @abstractmethod
    def build_prompt(self, input_data: Any) -> str:
        """Build user prompt from input data"""
        pass
    
    @abstractmethod
    def parse_response(self, response_text: str) -> T:
        """Parse LLM response into structured output"""
        pass
    
    @backoff.on_exception(
        backoff.expo,
        (Exception,),  # Add specific Gemini exceptions
        max_tries=3,
        max_time=60
    )
    def analyze(self, input_data: Any) -> T:
        """
        Main analysis method - calls LLM and returns structured output
        
        Args:
            input_data: Input data for this agent
            
        Returns:
            Structured output (agent-specific)
            
        Raises:
            AgentError: If analysis fails
        """
        try:
            # Build prompt
            user_prompt = self.build_prompt(input_data)
            full_prompt = f"{self.system_prompt}\n\n{user_prompt}"
            
            # Call LLM
            response = self.model.generate_content(full_prompt)
            
            # Parse response
            result = self.parse_response(response.text)
            
            return result
            
        except json.JSONDecodeError as e:
            raise AgentError(f"{self.agent_name} returned invalid JSON: {e}")
        except Exception as e:
            raise AgentError(f"{self.agent_name} failed: {e}")
    
    def _extract_json(self, text: str) -> Dict:
        """Extract JSON from response (handles markdown code blocks)"""
        # Remove markdown code blocks if present
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return json.loads(text.strip())
```

#### Unit Tests
```python
# tests/unit/agents/test_base_agent.py

class TestAgent(BaseAgent[ContentMoment]):
    """Test implementation of BaseAgent"""
    
    @property
    def agent_name(self) -> str:
        return "TestAgent"
    
    @property
    def temperature(self) -> float:
        return 0.5
    
    @property
    def max_tokens(self) -> int:
        return 1000
    
    @property
    def system_prompt(self) -> str:
        return "You are a test agent."
    
    def build_prompt(self, input_data: Any) -> str:
        return f"Analyze: {input_data}"
    
    def parse_response(self, response_text: str) -> ContentMoment:
        data = self._extract_json(response_text)
        return ContentMoment(**data)

def test_base_agent_initialization(test_config):
    """Test agent initializes correctly"""
    agent = TestAgent(test_config.api)
    assert agent.agent_name == "TestAgent"
    assert agent.temperature == 0.5

def test_base_agent_extract_json():
    """Test JSON extraction from various formats"""
    agent = TestAgent(test_config.api)
    
    # Plain JSON
    json_str = '{"key": "value"}'
    assert agent._extract_json(json_str) == {"key": "value"}
    
    # Markdown wrapped
    md_json = '```json\n{"key": "value"}\n```'
    assert agent._extract_json(md_json) == {"key": "value"}

def test_base_agent_retries_on_failure(test_config, mocker):
    """Test agent retries on failure"""
    agent = TestAgent(test_config.api)
    
    # Mock model to fail twice then succeed
    mock_model = mocker.patch.object(agent, 'model')
    mock_model.generate_content.side_effect = [
        Exception("Temp failure"),
        Exception("Temp failure"),
        mocker.Mock(text='{"timestamp_range": [0, 10], ...}')
    ]
    
    result = agent.analyze("test input")
    assert isinstance(result, ContentMoment)
    assert mock_model.generate_content.call_count == 3
```

---

### 3.2 Content Analysis Agent (Days 11-12)

#### Component: `src/clipper/agents/content_agent.py`

**Responsibilities**:
- Identify key statements, facts, insights
- Score importance of content moments
- Extract actionable advice

**Input Contract**:
```python
transcript: Transcript  # Full or segment
```

**Output Contract**:
```python
List[ContentMoment]  # Identified content moments
```

**Implementation**:
```python
from typing import List

class ContentAnalysisAgent(BaseAgent[List[ContentMoment]]):
    @property
    def agent_name(self) -> str:
        return "ContentAnalysisAgent"
    
    @property
    def temperature(self) -> float:
        return 0.5
    
    @property
    def max_tokens(self) -> int:
        return 2000
    
    @property
    def system_prompt(self) -> str:
        return """You are a Content Analysis Expert specializing in identifying valuable moments in video content.
You must respond with valid JSON only - no additional text.
Be precise with timestamps and scores."""
    
    def build_prompt(self, transcript: Transcript) -> str:
        transcript_text = "\n".join([
            f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {seg.text}"
            for seg in transcript.segments
        ])
        
        return f"""Analyze this transcript and identify moments of high information value.

Transcript:
{transcript_text}

Identify moments that contain:
1. Key quotes or statements worth highlighting
2. Important facts, statistics, or data
3. Novel or surprising information
4. Actionable advice or insights
5. Memorable analogies or explanations

For each moment, provide:
- start_time: float (seconds)
- end_time: float (seconds)
- content_summary: string (1-2 sentences)
- importance_score: float (0-10)
- content_type: "quote" | "fact" | "insight" | "advice" | "analogy"
- reasoning: string (why this is valuable)

Output only valid JSON:
{{
  "content_moments": [
    {{
      "timestamp_range": [45.2, 58.7],
      "content_summary": "...",
      "importance_score": 8.5,
      "content_type": "insight",
      "reasoning": "..."
    }}
  ]
}}"""
    
    def parse_response(self, response_text: str) -> List[ContentMoment]:
        data = self._extract_json(response_text)
        moments = []
        for item in data.get("content_moments", []):
            # Convert timestamp_range list to tuple
            item["timestamp_range"] = tuple(item["timestamp_range"])
            moments.append(ContentMoment(**item))
        return moments
```

#### Unit Tests
```python
# tests/unit/agents/test_content_agent.py

@pytest.fixture
def content_agent(test_config):
    return ContentAnalysisAgent(test_config.api)

@pytest.fixture
def sample_transcript():
    return Transcript(
        video_id="test123",
        language="en",
        duration=120.0,
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0.0,
                end_time=5.0,
                text="Welcome to this tutorial on productivity.",
                words=[]
            ),
            TranscriptSegment(
                id=1,
                start_time=5.0,
                end_time=12.0,
                text="The most important thing is to focus on one task at a time.",
                words=[]
            )
        ]
    )

def test_content_agent_builds_correct_prompt(content_agent, sample_transcript):
    """Test prompt includes transcript text"""
    prompt = content_agent.build_prompt(sample_transcript)
    
    assert "Welcome to this tutorial" in prompt
    assert "focus on one task" in prompt
    assert "[0.0s - 5.0s]" in prompt

def test_content_agent_parses_response_correctly(content_agent):
    """Test response parsing"""
    response_json = """{
      "content_moments": [
        {
          "timestamp_range": [5.0, 12.0],
          "content_summary": "Focus on single-tasking",
          "importance_score": 8.5,
          "content_type": "advice",
          "reasoning": "Core productivity principle"
        }
      ]
    }"""
    
    moments = content_agent.parse_response(response_json)
    
    assert len(moments) == 1
    assert moments[0].timestamp_range == (5.0, 12.0)
    assert moments[0].importance_score == 8.5
    assert moments[0].content_type == "advice"

@pytest.mark.integration
def test_content_agent_analyzes_real_transcript(content_agent, sample_transcript):
    """Integration test with real Gemini API"""
    moments = content_agent.analyze(sample_transcript)
    
    assert isinstance(moments, list)
    assert all(isinstance(m, ContentMoment) for m in moments)
    # Should identify at least one moment
    assert len(moments) >= 1
```

---

### 3.3 Emotion Detection Agent (Days 12-13)

#### Component: `src/clipper/agents/emotion_agent.py`

Similar structure to Content Agent, but focused on emotional moments.

**Key Differences**:
- Detects emotional peaks and valleys
- Scores intensity and virality potential
- Identifies humor, excitement, drama

#### Unit Tests
```python
# tests/unit/agents/test_emotion_agent.py

def test_emotion_agent_identifies_excitement():
    """Test agent identifies excited moments"""
    # Test with transcript containing enthusiastic language
    pass

def test_emotion_agent_scores_intensity():
    """Test intensity scores are in valid range"""
    pass

def test_emotion_agent_assigns_virality_potential():
    """Test virality potential is calculated"""
    pass
```

---

### 3.4 Topic Segmentation Agent (Days 13-14)

#### Component: `src/clipper/agents/topic_agent.py`

**Responsibilities**:
- Divide transcript into coherent topics
- Identify topic transitions
- Score topic coherence

---

### 3.5 Engagement Hook Agent (Days 14-15)

#### Component: `src/clipper/agents/engagement_agent.py`

**Responsibilities**:
- Find questions and cliffhangers
- Identify controversial statements
- Detect pattern interrupts

---

### Phase 3 Integration Tests

```python
# tests/integration/test_analysis_agents.py

def test_all_agents_process_same_transcript(test_config, sample_transcript):
    """Test all analysis agents work together"""
    content_agent = ContentAnalysisAgent(test_config.api)
    emotion_agent = EmotionDetectionAgent(test_config.api)
    topic_agent = TopicSegmentationAgent(test_config.api)
    engagement_agent = EngagementHookAgent(test_config.api)
    
    # Run all agents
    content_moments = content_agent.analyze(sample_transcript)
    emotional_moments = emotion_agent.analyze(sample_transcript)
    topic_segments = topic_agent.analyze(sample_transcript)
    engagement_hooks = engagement_agent.analyze(sample_transcript)
    
    # Verify all produced results
    assert len(content_moments) > 0
    assert len(emotional_moments) > 0
    assert len(topic_segments) > 0
    assert len(engagement_hooks) > 0

def test_agents_produce_compatible_timestamps(test_config, sample_transcript):
    """Test all agents produce timestamps within video duration"""
    agents = [
        ContentAnalysisAgent(test_config.api),
        EmotionDetectionAgent(test_config.api),
        TopicSegmentationAgent(test_config.api),
        EngagementHookAgent(test_config.api)
    ]
    
    for agent in agents:
        results = agent.analyze(sample_transcript)
        for result in results:
            # All timestamps should be within video duration
            if hasattr(result, 'timestamp_range'):
                start, end = result.timestamp_range
                assert 0 <= start < sample_transcript.duration
                assert start < end <= sample_transcript.duration
```

---

## Phase 4: Orchestration & Selection
**Duration**: 1.5 weeks  
**Goal**: Implement orchestrator, proposal, and QA agents

### 4.1 Orchestrator Agent (Days 16-17)

#### Component: `src/clipper/agents/orchestrator.py`

**Responsibilities**:
- Coordinate all analysis agents
- Aggregate results
- Provide full context to proposal agent

**Implementation**:
```python
from typing import Dict, Any
import asyncio

class OrchestratorAgent:
    def __init__(self, config: APIConfig):
        self.config = config
        self.content_agent = ContentAnalysisAgent(config)
        self.emotion_agent = EmotionDetectionAgent(config)
        self.topic_agent = TopicSegmentationAgent(config)
        self.engagement_agent = EngagementHookAgent(config)
    
    async def analyze_transcript(self, transcript: Transcript) -> AnalysisResult:
        """
        Coordinate all analysis agents in parallel
        
        Args:
            transcript: Full transcript to analyze
            
        Returns:
            Aggregated analysis from all agents
        """
        # Run agents in parallel
        tasks = [
            asyncio.to_thread(self.content_agent.analyze, transcript),
            asyncio.to_thread(self.emotion_agent.analyze, transcript),
            asyncio.to_thread(self.topic_agent.analyze, transcript),
            asyncio.to_thread(self.engagement_agent.analyze, transcript)
        ]
        
        results = await asyncio.gather(*tasks)
        
        return AnalysisResult(
            content_moments=results[0],
            emotional_moments=results[1],
            topic_segments=results[2],
            engagement_hooks=results[3],
            transcript=transcript
        )
```

#### Unit Tests
```python
# tests/unit/agents/test_orchestrator.py

@pytest.mark.asyncio
async def test_orchestrator_runs_agents_in_parallel(test_config, sample_transcript, mocker):
    """Test agents run concurrently"""
    orchestrator = OrchestratorAgent(test_config.api)
    
    # Mock agents to track call times
    import time
    call_times = []
    
    async def mock_analyze(transcript):
        call_times.append(time.time())
        await asyncio.sleep(0.1)  # Simulate work
        return []
    
    mocker.patch.object(orchestrator.content_agent, 'analyze', side_effect=mock_analyze)
    mocker.patch.object(orchestrator.emotion_agent, 'analyze', side_effect=mock_analyze)
    mocker.patch.object(orchestrator.topic_agent, 'analyze', side_effect=mock_analyze)
    mocker.patch.object(orchestrator.engagement_agent, 'analyze', side_effect=mock_analyze)
    
    result = await orchestrator.analyze_transcript(sample_transcript)
    
    # All agents should start within 0.05s of each other (parallel)
    assert max(call_times) - min(call_times) < 0.05

@pytest.mark.asyncio
async def test_orchestrator_aggregates_results(test_config, sample_transcript):
    """Test orchestrator aggregates all agent results"""
    orchestrator = OrchestratorAgent(test_config.api)
    
    result = await orchestrator.analyze_transcript(sample_transcript)
    
    assert isinstance(result, AnalysisResult)
    assert hasattr(result, 'content_moments')
    assert hasattr(result, 'emotional_moments')
    assert hasattr(result, 'topic_segments')
    assert hasattr(result, 'engagement_hooks')
```

---

### 4.2 Clip Proposal Agent (Days 17-18)

#### Component: `src/clipper/agents/proposal_agent.py`

**Responsibilities**:
- Generate specific clip candidates
- Calculate scores for each clip
- Rank clips by quality

---

### 4.3 Quality Assurance Agent (Days 18-19)

#### Component: `src/clipper/agents/qa_agent.py`

**Responsibilities**:
- Validate proposed clips
- Check completeness and context independence
- Approve or reject clips

---

### Phase 4 Integration Tests

```python
# tests/integration/test_clip_selection_pipeline.py

@pytest.mark.asyncio
async def test_full_selection_pipeline(test_config, sample_transcript):
    """Test complete clip selection pipeline"""
    # Orchestrate analysis
    orchestrator = OrchestratorAgent(test_config.api)
    analysis = await orchestrator.analyze_transcript(sample_transcript)
    
    # Generate proposals
    proposal_agent = ClipProposalAgent(test_config.api)
    proposals = proposal_agent.generate_proposals(analysis, count=5)
    
    assert len(proposals) <= 5
    assert all(isinstance(p, ClipProposal) for p in proposals)
    
    # Validate proposals
    qa_agent = QualityAssuranceAgent(test_config.api)
    validated = qa_agent.validate_proposals(proposals, sample_transcript)
    
    # At least some should pass
    approved = [v for v in validated if v.approved]
    assert len(approved) > 0

def test_proposals_have_valid_scores(test_config, sample_analysis):
    """Test all proposals have complete score information"""
    proposal_agent = ClipProposalAgent(test_config.api)
    proposals = proposal_agent.generate_proposals(sample_analysis, count=5)
    
    for proposal in proposals:
        assert 0 <= proposal.scores.virality_score <= 100
        assert 0 <= proposal.scores.completeness_score <= 100
        assert 0 <= proposal.scores.engagement_score <= 100
        assert 0 <= proposal.scores.composite_score <= 100
```

---

## Phase 5: Video Processing & Output
**Duration**: 1.5 weeks  
**Goal**: Implement video cutting, formatting, and caption generation

### 5.1 Video Processor (Days 20-21)

#### Component: `src/clipper/processors/video_processor.py`

**Responsibilities**:
- Cut clips from source video
- Ensure clean cuts at timestamps
- Maintain A/V sync

**Implementation**:
```python
import ffmpeg
from pathlib import Path

class VideoProcessor:
    def __init__(self, config: ProcessingConfig):
        self.config = config
    
    def cut_clip(
        self,
        source_video: Path,
        start_time: float,
        end_time: float,
        output_path: Path
    ) -> Path:
        """
        Cut a clip from source video
        
        Args:
            source_video: Source video file
            start_time: Start time in seconds
            end_time: End time in seconds
            output_path: Where to save clip
            
        Returns:
            Path to generated clip
        """
        duration = end_time - start_time
        
        # Add padding
        padding = self.config.padding_seconds
        actual_start = max(0, start_time - padding)
        actual_duration = duration + (2 * padding)
        
        try:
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
                .run(capture_stdout=True, capture_stderr=True)
            )
            return output_path
        except ffmpeg.Error as e:
            raise VideoProcessingError(f"Failed to cut clip: {e.stderr}")
    
    def _get_encoding_params(self) -> Dict[str, Any]:
        """Get FFmpeg encoding parameters"""
        return {
            'video_bitrate': '5000k',
            'audio_bitrate': '192k',
            'preset': 'medium'
        }
```

#### Unit Tests
```python
# tests/unit/processors/test_video_processor.py

def test_cut_clip_creates_file(sample_video, tmp_path):
    """Test clip is created successfully"""
    processor = VideoProcessor(ProcessingConfig())
    output = tmp_path / "clip.mp4"
    
    result = processor.cut_clip(sample_video, 2.0, 7.0, output)
    
    assert result.exists()
    assert result == output

def test_cut_clip_has_correct_duration(sample_video, tmp_path):
    """Test clip has expected duration"""
    processor = VideoProcessor(ProcessingConfig())
    output = tmp_path / "clip.mp4"
    
    processor.cut_clip(sample_video, 2.0, 7.0, output)
    
    # Verify duration (5 seconds + padding)
    probe = ffmpeg.probe(str(output))
    duration = float(probe['format']['duration'])
    expected = 5.0 + (2 * 0.5)  # 5s + 2*padding
    assert duration == pytest.approx(expected, abs=0.5)
```

---

### 5.2 Format Adapter (Days 21-22)

#### Component: `src/clipper/processors/format_adapter.py`

**Responsibilities**:
- Convert clips to 9:16 aspect ratio
- Apply platform-specific optimizations
- Smart cropping

---

### 5.3 Caption Generator (Days 22-23)

#### Component: `src/clipper/processors/caption_generator.py`

**Responsibilities**:
- Generate SRT files from transcript
- Burn captions into video
- Platform-specific caption styling

---

### Phase 5 Integration Tests

```python
# tests/integration/test_video_processing_pipeline.py

def test_full_processing_pipeline(sample_video, sample_proposal, tmp_path):
    """Test complete video processing pipeline"""
    config = load_test_config()
    
    # Cut clip
    processor = VideoProcessor(config.processing)
    clip_path = processor.cut_clip(
        sample_video,
        sample_proposal.start_time,
        sample_proposal.end_time,
        tmp_path / "raw_clip.mp4"
    )
    
    # Format for platform
    adapter = FormatAdapter(config.processing)
    formatted_path = adapter.format_for_platform(
        clip_path,
        "instagram",
        tmp_path / "formatted_clip.mp4"
    )
    
    # Add captions
    caption_gen = CaptionGenerator(config.processing)
    final_path = caption_gen.add_captions(
        formatted_path,
        sample_proposal.transcript_excerpt,
        tmp_path / "final_clip.mp4"
    )
    
    # Verify final output
    assert final_path.exists()
    probe = ffmpeg.probe(str(final_path))
    video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    
    # Verify 9:16 aspect ratio
    width, height = int(video_stream['width']), int(video_stream['height'])
    aspect = width / height
    assert aspect == pytest.approx(9/16, abs=0.01)
```

---

## Phase 6: Integration & Polish
**Duration**: 2 weeks  
**Goal**: CLI interface, end-to-end testing, optimization

### 6.1 CLI Implementation (Days 24-26)

#### Component: `src/clipper/cli/commands.py`

**Implementation using Typer**:
```python
import typer
from rich.console import Console
from rich.progress import Progress
from pathlib import Path

app = typer.Typer(name="clipper")
console = Console()

@app.command()
def generate(
    video_file: Path = typer.Argument(..., help="Input video file"),
    platform: str = typer.Option("instagram", help="Target platform"),
    count: int = typer.Option(5, help="Number of clips"),
    min_duration: int = typer.Option(15, help="Min clip duration (seconds)"),
    max_duration: int = typer.Option(60, help="Max clip duration (seconds)"),
    output_dir: Path = typer.Option("./output", help="Output directory"),
    verbose: bool = typer.Option(False, help="Verbose output")
):
    """Generate clips from a video"""
    console.print(f"🎬 Clipper - AI-Powered Video Clip Generator\n")
    console.print(f"📁 Input: {video_file.name}")
    console.print(f"🎯 Platform: {platform}")
    console.print(f"📊 Target: {count} clips ({min_duration}-{max_duration}s each)\n")
    
    with Progress() as progress:
        # Create progress tasks
        overall = progress.add_task("[cyan]Overall Progress", total=6)
        
        # Execute pipeline
        # ... (implementation)
```

#### CLI Tests
```python
# tests/integration/test_cli.py

from typer.testing import CliRunner

runner = CliRunner()

def test_generate_command_basic(sample_video):
    """Test basic generate command"""
    result = runner.invoke(app, ["generate", str(sample_video)])
    
    assert result.exit_code == 0
    assert "Clipper" in result.stdout

def test_generate_command_with_options(sample_video):
    """Test generate with custom options"""
    result = runner.invoke(app, [
        "generate", str(sample_video),
        "--platform", "tiktok",
        "--count", "3",
        "--min-duration", "20"
    ])
    
    assert result.exit_code == 0
    assert "tiktok" in result.stdout.lower()

def test_generate_command_validates_input():
    """Test command validates file exists"""
    result = runner.invoke(app, ["generate", "nonexistent.mp4"])
    
    assert result.exit_code != 0
    assert "not found" in result.stdout.lower() or "does not exist" in result.stdout.lower()
```

---

### 6.2 End-to-End System Tests (Days 26-28)

```python
# tests/e2e/test_complete_pipeline.py

@pytest.mark.e2e
@pytest.mark.slow
def test_complete_video_to_clips_pipeline(real_video_10min, tmp_path):
    """
    End-to-end test: real 10-minute video → final clips
    
    This test:
    1. Extracts audio from video
    2. Transcribes with Whisper
    3. Analyzes with all agents
    4. Generates clip proposals
    5. Validates proposals
    6. Cuts and formats clips
    7. Adds captions
    8. Verifies outputs
    """
    config = load_production_config()
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    
    # Initialize all components
    extractor = VideoExtractor(config.processing)
    transcription = TranscriptionService(config.api, storage)
    orchestrator = OrchestratorAgent(config.api)
    proposal_agent = ClipProposalAgent(config.api)
    qa_agent = QualityAssuranceAgent(config.api)
    video_processor = VideoProcessor(config.processing)
    format_adapter = FormatAdapter(config.processing)
    caption_generator = CaptionGenerator(config.processing)
    
    # Step 1: Extract audio
    audio_path = extractor.extract_audio(real_video_10min)
    assert audio_path.exists()
    
    # Step 2: Transcribe
    transcript = transcription.transcribe(audio_path)
    assert len(transcript.segments) > 0
    
    # Step 3: Analyze
    analysis = await orchestrator.analyze_transcript(transcript)
    assert len(analysis.content_moments) > 0
    
    # Step 4: Generate proposals
    proposals = proposal_agent.generate_proposals(analysis, count=5)
    assert len(proposals) > 0
    
    # Step 5: Validate
    validations = qa_agent.validate_proposals(proposals, transcript)
    approved = [p for p, v in zip(proposals, validations) if v.approved]
    assert len(approved) >= 3  # At least 3 should pass
    
    # Step 6-8: Process each clip
    final_clips = []
    for i, proposal in enumerate(approved):
        # Cut clip
        raw_clip = video_processor.cut_clip(
            real_video_10min,
            proposal.start_time,
            proposal.end_time,
            output_dir / f"raw_{i}.mp4"
        )
        
        # Format
        formatted = format_adapter.format_for_platform(
            raw_clip,
            "instagram",
            output_dir / f"formatted_{i}.mp4"
        )
        
        # Add captions
        final = caption_generator.add_captions(
            formatted,
            proposal.transcript_excerpt,
            output_dir / f"clip_{i:03d}_instagram.mp4"
        )
        
        final_clips.append(final)
    
    # Verify all outputs
    assert len(final_clips) >= 3
    
    for clip_path in final_clips:
        assert clip_path.exists()
        
        # Verify video properties
        probe = ffmpeg.probe(str(clip_path))
        video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        
        # Check aspect ratio
        width = int(video_stream['width'])
        height = int(video_stream['height'])
        assert width / height == pytest.approx(9/16, abs=0.01)
        
        # Check duration
        duration = float(probe['format']['duration'])
        assert 15 <= duration <= 90  # Instagram range
    
    # Verify metadata was saved
    metadata_file = output_dir / "metadata.json"
    assert metadata_file.exists()

@pytest.mark.e2e
def test_batch_processing(real_videos_dir, tmp_path):
    """Test batch processing of multiple videos"""
    # Process all videos in directory
    # Verify all complete successfully
    pass

@pytest.mark.e2e
def test_error_recovery(corrupted_video, tmp_path):
    """Test system handles errors gracefully"""
    # Try to process corrupted video
    # Verify appropriate error messages
    # Verify no partial files left behind
    pass
```

---

### 6.3 Performance Optimization (Days 28-30)

#### Tasks
- [ ] Profile code and identify bottlenecks
- [ ] Implement parallel clip processing
- [ ] Optimize cache strategy
- [ ] Add progress tracking
- [ ] Memory leak testing
- [ ] Stress testing with large videos

#### Performance Tests
```python
# tests/performance/test_performance.py

@pytest.mark.performance
def test_processing_time_within_limits(real_video_1hour):
    """Test 1-hour video processes in <5 minutes (CPU)"""
    start = time.time()
    
    # Process video
    result = process_video_complete(real_video_1hour)
    
    elapsed = time.time() - start
    
    # Should complete in under 5 minutes
    assert elapsed < 300, f"Processing took {elapsed}s, expected <300s"

@pytest.mark.performance
def test_memory_usage_stays_within_bounds(real_video_1hour):
    """Test memory usage doesn't exceed 4GB"""
    import psutil
    import os
    
    process = psutil.Process(os.getpid())
    initial_memory = process.memory_info().rss / 1024 / 1024  # MB
    
    # Process video
    result = process_video_complete(real_video_1hour)
    
    final_memory = process.memory_info().rss / 1024 / 1024
    memory_used = final_memory - initial_memory
    
    # Should not use more than 4GB
    assert memory_used < 4096, f"Used {memory_used}MB, expected <4096MB"

@pytest.mark.performance
def test_concurrent_processing(multiple_videos):
    """Test multiple videos can be processed concurrently"""
    # Process 3 videos simultaneously
    # Verify all complete successfully
    # Verify reasonable resource usage
    pass
```

---

## Testing Strategy

### Test Pyramid

```
        /\
       /  \
      / E2E\ (5%)
     /------\
    /        \
   /Integration\ (25%)
  /------------\
 /              \
/__Unit Tests___\ (70%)
```

### Test Categories

#### 1. Unit Tests (70% of tests)
- **Target**: Individual functions and classes
- **Speed**: Fast (<1s per test)
- **Isolation**: Fully mocked dependencies
- **Coverage**: >85% code coverage

**Example**:
```python
def test_word_model_validates_timestamps():
    """Unit test for Word model"""
    with pytest.raises(ValidationError):
        Word(text="test", start_time=10, end_time=5, confidence=0.9)
```

#### 2. Integration Tests (25% of tests)
- **Target**: Component interactions
- **Speed**: Medium (1-10s per test)
- **Isolation**: Real dependencies, mocked external APIs
- **Coverage**: Critical paths

**Example**:
```python
def test_transcription_to_analysis_pipeline():
    """Integration test for transcript → analysis"""
    # Real transcript, real agents, real analysis
```

#### 3. End-to-End Tests (5% of tests)
- **Target**: Complete workflows
- **Speed**: Slow (30s-5min per test)
- **Isolation**: No mocks, real everything
- **Coverage**: Happy path + critical error paths

**Example**:
```python
@pytest.mark.e2e
def test_video_to_clips_complete_workflow():
    """E2E test with real video"""
```

### Test Fixtures

```python
# tests/conftest.py

@pytest.fixture(scope="session")
def test_config():
    """Test configuration"""
    return ClipperConfig(
        api=APIConfig(
            gemini_api_key=os.getenv("TEST_GEMINI_API_KEY"),
            whisper_model="tiny",
            whisper_device="cpu",
            gemini_model="gemini-1.5-flash"
        ),
        # ... other config
    )

@pytest.fixture(scope="session")
def sample_video(tmp_path_factory):
    """10-minute test video (generated once per session)"""
    video_path = tmp_path_factory.mktemp("videos") / "sample_10min.mp4"
    # Generate test video
    return video_path

@pytest.fixture
def sample_transcript():
    """Sample transcript for testing"""
    return Transcript(...)

@pytest.fixture
def sample_analysis():
    """Sample analysis result for testing"""
    return AnalysisResult(...)
```

### Continuous Integration

#### GitHub Actions Workflow

```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install FFmpeg
      run: sudo apt-get update && sudo apt-get install -y ffmpeg
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r requirements-dev.txt
    
    - name: Run unit tests
      run: pytest tests/unit -v --cov=clipper --cov-report=xml
    
    - name: Run integration tests
      run: pytest tests/integration -v
      env:
        GEMINI_API_KEY: ${{ secrets.TEST_GEMINI_API_KEY }}
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

---

## Deployment & DevOps

### Local Development Setup

```bash
# Setup script
./scripts/setup_dev.sh

# Content:
#!/bin/bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
pre-commit install
```

### Pre-commit Hooks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/psf/black
    rev: 24.4.2
    hooks:
      - id: black
  
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.4.3
    hooks:
      - id: ruff
        args: [--fix]
  
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
```

---

## Success Criteria

### Phase-Level Acceptance

Each phase is considered complete when:
- [ ] All unit tests pass (>85% coverage)
- [ ] Integration tests pass for that phase
- [ ] Code review completed
- [ ] Documentation updated
- [ ] No critical bugs

### System-Level Acceptance

System is ready for release when:
- [ ] All E2E tests pass
- [ ] Performance targets met (<5 min for 1hr video)
- [ ] Cost targets met (<$0.15 per video)
- [ ] Quality targets met (>80% good clips)
- [ ] Documentation complete
- [ ] User testing successful

---

## Risk Management

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Gemini API changes | High | Low | Abstract API calls, version locking |
| Whisper model issues | High | Medium | Support multiple models, fallbacks |
| Performance below target | Medium | Medium | Early performance testing, optimization |
| Test coverage gaps | Medium | Medium | Strict code review, coverage tracking |
| Scope creep | Medium | High | Phased approach, clear requirements |

---

## Timeline Summary

| Phase | Duration | Key Deliverables |
|-------|----------|------------------|
| Phase 1: Foundation | 1.5 weeks | Config, storage, data models |
| Phase 2: Transcription | 1.5 weeks | Audio extraction, Whisper integration |
| Phase 3: Analysis | 2 weeks | All 4 analysis agents |
| Phase 4: Orchestration | 1.5 weeks | Orchestrator, proposal, QA agents |
| Phase 5: Processing | 1.5 weeks | Video cutting, formatting, captions |
| Phase 6: Integration | 2 weeks | CLI, E2E tests, optimization |
| **Total** | **10-12 weeks** | **Production-ready system** |

---

## Appendix: Testing Checklist

### Pre-Release Checklist

- [ ] All unit tests pass (>85% coverage)
- [ ] All integration tests pass
- [ ] All E2E tests pass
- [ ] Performance tests pass
- [ ] Manual testing on real videos
- [ ] Cross-platform testing (Windows, Mac, Linux)
- [ ] GPU and CPU testing
- [ ] Documentation reviewed
- [ ] CHANGELOG updated
- [ ] Version tagged

---

**Document Status**: Ready for Implementation  
**Next Steps**: Begin Phase 1 - Foundation & Core Infrastructure

