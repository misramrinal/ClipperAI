"""Unit tests for pipeline orchestrator"""

import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch
from dataclasses import asdict

from clipper.pipeline.orchestrator import (
    ClipGenerationPipeline,
    PipelineConfig,
    PipelineResult
)
from clipper.config.manager import ConfigManager
from clipper.storage.manager import StorageManager
from clipper.core.exceptions import ClipperError
from clipper.core.models import (
    Transcript, TranscriptSegment, ClipProposal, ClipScores,
    GeneratedClip, ContentMoment, EmotionalMoment, TopicSegment,
    EngagementHook, AnalysisResult
)


@pytest.fixture
def mock_config():
    """Create mock configuration"""
    config = Mock(spec=ConfigManager)
    config.config.processing = Mock()
    config.config.api = Mock()
    config.get_platform_config.return_value = Mock(
        aspect_ratio="9:16",
        max_duration=90,
        min_duration=15
    )
    return config


@pytest.fixture
def mock_storage(tmp_path):
    """Create mock storage"""
    storage = Mock(spec=StorageManager)
    storage.db_path = tmp_path / "test.db"
    storage.cache_dir = tmp_path / "cache"
    return storage


@pytest.fixture
def sample_transcript():
    """Create sample transcript"""
    segments = [
        TranscriptSegment(
            id=0,
            start_time=0.0,
            end_time=10.0,
            text="Hello world",
            words=[]
        ),
        TranscriptSegment(
            id=1,
            start_time=10.0,
            end_time=20.0,
            text="This is a test",
            words=[]
        )
    ]
    
    return Transcript(
        video_id="test123",
        language="en",
        duration=120.0,
        segments=segments
    )


@pytest.fixture
def sample_analysis():
    """Create sample analysis result"""
    return AnalysisResult(
        content_moments=[
            ContentMoment(
                timestamp_range=(5.0, 15.0),
                summary="Important content",
                importance_score=8.5,
                content_type="insight",
                reasoning="High value information"
            )
        ],
        emotional_moments=[
            EmotionalMoment(
                timestamp_range=(10.0, 20.0),
                emotion_type="excitement",
                intensity=7.5,
                virality_potential=8.0,
                reasoning="Engaging moment"
            )
        ],
        topic_segments=[
            TopicSegment(
                start_time=0.0,
                end_time=30.0,
                topic_summary="Introduction",
                coherence_score=8.0,
                is_self_contained=True
            )
        ],
        engagement_hooks=[
            EngagementHook(
                timestamp=15.0,
                hook_type="question",
                engagement_potential=7.5,
                expected_behavior="comment",
                hook_text="What do you think?"
            )
        ]
    )


@pytest.fixture
def sample_proposals():
    """Create sample clip proposals"""
    return [
        ClipProposal(
            clip_id="test_001",
            start_time=10.0,
            end_time=40.0,
            duration=30.0,
            title="Test Clip 1",
            description="First test clip",
            reasoning="High engagement potential",
            scores=ClipScores(
                virality_score=85.0,
                completeness_score=90.0,
                engagement_score=88.0,
                content_density_score=75.0,
                trend_alignment_score=80.0,
                audio_quality_score=95.0
            ),
            key_moments=[]
        ),
        ClipProposal(
            clip_id="test_002",
            start_time=50.0,
            end_time=75.0,
            duration=25.0,
            title="Test Clip 2",
            description="Second test clip",
            reasoning="Good content density",
            scores=ClipScores(
                virality_score=75.0,
                completeness_score=85.0,
                engagement_score=80.0,
                content_density_score=88.0,
                trend_alignment_score=70.0,
                audio_quality_score=90.0
            ),
            key_moments=[]
        )
    ]


class TestPipelineConfig:
    """Test PipelineConfig dataclass"""
    
    def test_pipeline_config_creation(self, tmp_path):
        """Test creating PipelineConfig"""
        config = PipelineConfig(
            video_file=tmp_path / "test.mp4",
            platform="instagram",
            count=5,
            output_dir=tmp_path / "output"
        )
        
        assert config.video_file == tmp_path / "test.mp4"
        assert config.platform == "instagram"
        assert config.count == 5
        assert config.captions is True  # default
        assert config.quality_threshold == 70.0  # default
    
    def test_pipeline_config_with_custom_values(self, tmp_path):
        """Test PipelineConfig with custom values"""
        config = PipelineConfig(
            video_file=tmp_path / "test.mp4",
            platform="tiktok",
            count=3,
            output_dir=tmp_path / "clips",
            captions=False,
            word_level_captions=True,
            quality_threshold=80.0,
            use_cache=False,
            cleanup_intermediate=False
        )
        
        assert config.captions is False
        assert config.word_level_captions is True
        assert config.quality_threshold == 80.0
        assert config.use_cache is False
        assert config.cleanup_intermediate is False


class TestPipelineResult:
    """Test PipelineResult dataclass"""
    
    def test_pipeline_result_success_rate(self, sample_transcript, sample_proposals):
        """Test success_rate property"""
        result = PipelineResult(
            success=True,
            clips=[],
            transcript=sample_transcript,
            proposals=sample_proposals,
            approved_count=2,
            total_proposals=5,
            errors=[]
        )
        
        assert result.success_rate == 0.0  # No clips generated
        
        # Add clips
        result.clips = [Mock(), Mock()]
        assert result.success_rate == 0.4  # 2/5
    
    def test_pipeline_result_with_zero_proposals(self):
        """Test success_rate with zero proposals"""
        result = PipelineResult(
            success=False,
            clips=[],
            transcript=None,
            proposals=[],
            approved_count=0,
            total_proposals=0,
            errors=["No proposals generated"]
        )
        
        assert result.success_rate == 0.0


class TestClipGenerationPipeline:
    """Test ClipGenerationPipeline class"""
    
    @pytest.fixture
    def pipeline(self, mock_config, mock_storage):
        """Create pipeline instance with mocked components"""
        pipeline = ClipGenerationPipeline(
            config_manager=mock_config,
            storage=mock_storage,
            progress_callback=None
        )
        
        # Mock all processors
        pipeline.extractor.extract_audio = Mock(return_value=Path("audio.wav"))
        pipeline.transcription_service.transcribe = Mock()
        pipeline.orchestrator.analyze_transcript = AsyncMock()
        pipeline.proposal_agent.generate_proposals = Mock()
        pipeline.qa_agent.validate_proposals = Mock()
        pipeline.qa_agent.get_approved_proposals = Mock()
        pipeline.video_processor.cut_clip = Mock()
        pipeline.format_adapter.format_for_platform = Mock()
        pipeline.caption_generator.add_captions_with_style = Mock()
        
        return pipeline
    
    def test_pipeline_initialization(self, mock_config, mock_storage):
        """Test pipeline initializes correctly"""
        pipeline = ClipGenerationPipeline(
            config_manager=mock_config,
            storage=mock_storage
        )
        
        assert pipeline.config == mock_config
        assert pipeline.storage == mock_storage
        assert pipeline.extractor is not None
        assert pipeline.transcription_service is not None
        assert pipeline.orchestrator is not None
    
    def test_progress_callback(self, mock_config, mock_storage):
        """Test progress callback is called"""
        callback_calls = []
        
        def callback(stage: str, current: int, total: int):
            callback_calls.append((stage, current, total))
        
        pipeline = ClipGenerationPipeline(
            config_manager=mock_config,
            storage=mock_storage,
            progress_callback=callback
        )
        
        pipeline._report_progress("Test stage", 50, 100)
        
        assert len(callback_calls) == 1
        assert callback_calls[0] == ("Test stage", 50, 100)
    
    @pytest.mark.asyncio
    async def test_extract_audio(self, pipeline, tmp_path):
        """Test audio extraction step"""
        video_file = tmp_path / "test.mp4"
        video_file.touch()
        
        audio_path = await pipeline._extract_audio(video_file)
        
        assert audio_path == Path("audio.wav")
        pipeline.extractor.extract_audio.assert_called_once_with(video_file)
    
    @pytest.mark.asyncio
    async def test_extract_audio_failure(self, pipeline, tmp_path):
        """Test audio extraction handles failure"""
        pipeline.extractor.extract_audio.side_effect = Exception("Extraction failed")
        
        with pytest.raises(ClipperError) as exc_info:
            await pipeline._extract_audio(tmp_path / "test.mp4")
        
        assert "Audio extraction failed" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_transcribe(self, pipeline, sample_transcript):
        """Test transcription step"""
        pipeline.transcription_service.transcribe.return_value = sample_transcript
        
        result = await pipeline._transcribe(Path("audio.wav"), use_cache=True)
        
        assert result == sample_transcript
        pipeline.transcription_service.transcribe.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_analyze_content(self, pipeline, sample_transcript, sample_analysis):
        """Test content analysis step"""
        pipeline.orchestrator.analyze_transcript.return_value = sample_analysis
        
        result = await pipeline._analyze_content(sample_transcript)
        
        assert result == sample_analysis
        pipeline.orchestrator.analyze_transcript.assert_called_once_with(sample_transcript)
    
    @pytest.mark.asyncio
    async def test_generate_proposals(self, pipeline, sample_analysis, sample_proposals):
        """Test proposal generation step"""
        pipeline.proposal_agent.generate_proposals.return_value = sample_proposals
        platform_config = Mock()
        
        result = await pipeline._generate_proposals(
            sample_analysis,
            count=5,
            platform="instagram",
            platform_config=platform_config
        )
        
        assert result == sample_proposals
        pipeline.proposal_agent.generate_proposals.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_validate_proposals(
        self, pipeline, sample_proposals, sample_transcript
    ):
        """Test proposal validation step"""
        pipeline.qa_agent.validate_proposals.return_value = [Mock(), Mock()]
        pipeline.qa_agent.get_approved_proposals.return_value = [sample_proposals[0]]
        
        result = await pipeline._validate_proposals(
            sample_proposals,
            sample_transcript,
            quality_threshold=70.0
        )
        
        assert len(result) == 1
        assert result[0] == sample_proposals[0]
    
    @pytest.mark.asyncio
    async def test_process_single_clip(
        self, pipeline, sample_proposals, sample_transcript, tmp_path
    ):
        """Test processing a single clip"""
        proposal = sample_proposals[0]
        platform_config = Mock()
        
        # Mock file operations
        pipeline.video_processor.cut_clip.return_value = tmp_path / "raw.mp4"
        pipeline.format_adapter.format_for_platform.return_value = tmp_path / "formatted.mp4"
        pipeline.caption_generator.add_captions_with_style.return_value = tmp_path / "final.mp4"
        
        clip = await pipeline._process_single_clip(
            idx=0,
            proposal=proposal,
            video_file=tmp_path / "source.mp4",
            transcript=sample_transcript,
            platform="instagram",
            platform_config=platform_config,
            output_dir=tmp_path / "output",
            captions=True,
            word_level_captions=False,
            cleanup_intermediate=True
        )
        
        assert isinstance(clip, GeneratedClip)
        assert clip.clip_id == proposal.clip_id
        assert clip.platform == "instagram"
    
    @pytest.mark.asyncio
    async def test_full_pipeline_run(
        self,
        pipeline,
        tmp_path,
        sample_transcript,
        sample_analysis,
        sample_proposals
    ):
        """Test complete pipeline execution"""
        # Setup mocks
        pipeline.transcription_service.transcribe.return_value = sample_transcript
        pipeline.orchestrator.analyze_transcript.return_value = sample_analysis
        pipeline.proposal_agent.generate_proposals.return_value = sample_proposals
        pipeline.qa_agent.validate_proposals.return_value = [Mock(), Mock()]
        pipeline.qa_agent.get_approved_proposals.return_value = [sample_proposals[0]]
        
        # Mock video processing
        pipeline.video_processor.cut_clip.return_value = tmp_path / "raw.mp4"
        pipeline.format_adapter.format_for_platform.return_value = tmp_path / "formatted.mp4"
        pipeline.caption_generator.add_captions_with_style.return_value = tmp_path / "final.mp4"
        
        # Create config
        video_file = tmp_path / "test.mp4"
        video_file.touch()
        
        config = PipelineConfig(
            video_file=video_file,
            platform="instagram",
            count=2,
            output_dir=tmp_path / "output"
        )
        
        # Run pipeline
        result = await pipeline.run(config)
        
        # Verify result
        assert result.success is True
        assert result.transcript == sample_transcript
        assert len(result.proposals) == 2
        assert result.approved_count == 1
        assert result.total_proposals == 2
        assert len(result.clips) == 1
    
    @pytest.mark.asyncio
    async def test_pipeline_handles_no_approved_clips(
        self,
        pipeline,
        tmp_path,
        sample_transcript,
        sample_analysis,
        sample_proposals
    ):
        """Test pipeline handles case where no clips are approved"""
        # Setup mocks
        pipeline.transcription_service.transcribe.return_value = sample_transcript
        pipeline.orchestrator.analyze_transcript.return_value = sample_analysis
        pipeline.proposal_agent.generate_proposals.return_value = sample_proposals
        pipeline.qa_agent.validate_proposals.return_value = []
        pipeline.qa_agent.get_approved_proposals.return_value = []
        
        # Create config
        video_file = tmp_path / "test.mp4"
        video_file.touch()
        
        config = PipelineConfig(
            video_file=video_file,
            platform="instagram",
            count=2,
            output_dir=tmp_path / "output",
            quality_threshold=90.0  # Very high threshold
        )
        
        # Should raise error
        with pytest.raises(ClipperError) as exc_info:
            await pipeline.run(config)
        
        assert "No clips met quality threshold" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_pipeline_handles_extraction_error(self, pipeline, tmp_path):
        """Test pipeline handles extraction errors"""
        pipeline.extractor.extract_audio.side_effect = Exception("Extraction failed")
        
        config = PipelineConfig(
            video_file=tmp_path / "test.mp4",
            platform="instagram",
            count=2,
            output_dir=tmp_path / "output"
        )
        
        with pytest.raises(ClipperError) as exc_info:
            await pipeline.run(config)
        
        assert "Audio extraction failed" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_pipeline_handles_clip_processing_errors(
        self,
        pipeline,
        tmp_path,
        sample_transcript,
        sample_analysis,
        sample_proposals
    ):
        """Test pipeline handles errors during clip processing"""
        # Setup mocks
        pipeline.transcription_service.transcribe.return_value = sample_transcript
        pipeline.orchestrator.analyze_transcript.return_value = sample_analysis
        pipeline.proposal_agent.generate_proposals.return_value = sample_proposals
        pipeline.qa_agent.validate_proposals.return_value = [Mock(), Mock()]
        pipeline.qa_agent.get_approved_proposals.return_value = sample_proposals
        
        # Make video processing fail
        pipeline.video_processor.cut_clip.side_effect = Exception("Processing failed")
        
        video_file = tmp_path / "test.mp4"
        video_file.touch()
        
        config = PipelineConfig(
            video_file=video_file,
            platform="instagram",
            count=2,
            output_dir=tmp_path / "output"
        )
        
        # Should complete but with errors
        result = await pipeline.run(config)
        
        assert result.success is True
        assert len(result.clips) == 0  # No clips generated
        assert len(result.errors) > 0  # Errors recorded
    
    @pytest.mark.asyncio
    async def test_pipeline_creates_output_directory(self, pipeline, tmp_path):
        """Test pipeline creates output directory if it doesn't exist"""
        output_dir = tmp_path / "new_output"
        assert not output_dir.exists()
        
        # Setup minimal mocks
        pipeline.transcription_service.transcribe.side_effect = Exception("Stop here")
        
        video_file = tmp_path / "test.mp4"
        video_file.touch()
        
        config = PipelineConfig(
            video_file=video_file,
            platform="instagram",
            count=2,
            output_dir=output_dir
        )
        
        try:
            await pipeline.run(config)
        except ClipperError:
            pass
        
        # Directory should be created
        assert output_dir.exists()
        assert output_dir.is_dir()
