"""Unit tests for OrchestratorAgent"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
import time

from clipper.agents.orchestrator import OrchestratorAgent
from clipper.core.models import (
    AnalysisResult,
    ContentMoment,
    EmotionalMoment,
    TopicSegment,
    EngagementHook,
    Transcript,
    TranscriptSegment,
    Word,
)
from clipper.config.manager import APIConfig


@pytest.fixture
def api_config():
    """Create test API configuration"""
    return APIConfig(
        gemini_api_key="test-key-12345",
        whisper_model="tiny",
        whisper_device="cpu",
        gemini_model="gemini-1.5-flash"
    )


@pytest.fixture
def orchestrator(api_config):
    """Create OrchestratorAgent instance with mocked agents"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            return OrchestratorAgent(api_config)


@pytest.fixture
def sample_transcript():
    """Create sample transcript for testing"""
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
                words=[
                    Word(text="Welcome", start_time=0.0, end_time=0.5, confidence=0.95),
                ]
            ),
            TranscriptSegment(
                id=1,
                start_time=5.0,
                end_time=12.0,
                text="The most important thing is to focus on one task at a time.",
                words=[
                    Word(text="The", start_time=5.0, end_time=5.2, confidence=0.96),
                ]
            )
        ]
    )


@pytest.fixture
def mock_content_moments():
    """Mock content moments"""
    return [
        ContentMoment(
            timestamp_range=(5.0, 12.0),
            summary="Focus on single-tasking",
            importance_score=8.5,
            content_type="advice",
            reasoning="Core productivity principle"
        )
    ]


@pytest.fixture
def mock_emotional_moments():
    """Mock emotional moments"""
    return [
        EmotionalMoment(
            timestamp_range=(5.0, 12.0),
            emotion_type="excitement",
            intensity=7.5,
            virality_potential=8.0,
            description="Enthusiastic delivery of advice",
            reasoning="High energy and conviction"
        )
    ]


@pytest.fixture
def mock_topic_segments():
    """Mock topic segments"""
    return [
        TopicSegment(
            start_time=0.0,
            end_time=12.0,
            topic_summary="Introduction to productivity",
            coherence_score=9.0,
            is_self_contained=True
        )
    ]


@pytest.fixture
def mock_engagement_hooks():
    """Mock engagement hooks"""
    return [
        EngagementHook(
            timestamp=5.0,
            hook_type="question",
            engagement_potential=8.5,
            expected_behavior="audience reflection",
            hook_text="What's stopping you from being productive?"
        )
    ]


# ===== Basic Initialization Tests =====

def test_orchestrator_initializes_all_agents(orchestrator):
    """Test orchestrator creates all required agents"""
    assert orchestrator.content_agent is not None
    assert orchestrator.emotion_agent is not None
    assert orchestrator.topic_agent is not None
    assert orchestrator.engagement_agent is not None


def test_orchestrator_stores_config(orchestrator, api_config):
    """Test orchestrator stores configuration"""
    assert orchestrator.config == api_config


# ===== Async Orchestration Tests =====

@pytest.mark.asyncio
async def test_orchestrator_runs_agents_in_parallel(
    orchestrator,
    sample_transcript,
    mock_content_moments,
    mock_emotional_moments,
    mock_topic_segments,
    mock_engagement_hooks
):
    """Test agents run concurrently, not sequentially"""
    # Track call times to verify parallel execution
    call_times = []
    
    async def mock_analyze(agent_name):
        def analyze_func(transcript):
            call_times.append((agent_name, time.time()))
            time.sleep(0.1)  # Simulate work
            return {
                "content": mock_content_moments,
                "emotion": mock_emotional_moments,
                "topic": mock_topic_segments,
                "engagement": mock_engagement_hooks
            }[agent_name]
        return analyze_func
    
    # Mock all agents
    orchestrator.content_agent.analyze = await mock_analyze("content")
    orchestrator.emotion_agent.analyze = await mock_analyze("emotion")
    orchestrator.topic_agent.analyze = await mock_analyze("topic")
    orchestrator.engagement_agent.analyze = await mock_analyze("engagement")
    
    result = await orchestrator.analyze_transcript(sample_transcript)
    
    # Verify all agents were called
    assert len(call_times) == 4
    
    # Verify they started close together (parallel execution)
    # All calls should start within 0.05s of each other
    start_times = [t[1] for t in call_times]
    time_spread = max(start_times) - min(start_times)
    assert time_spread < 0.05, f"Agents did not run in parallel (spread: {time_spread}s)"


@pytest.mark.asyncio
async def test_orchestrator_aggregates_all_results(
    orchestrator,
    sample_transcript,
    mock_content_moments,
    mock_emotional_moments,
    mock_topic_segments,
    mock_engagement_hooks
):
    """Test orchestrator properly aggregates results from all agents"""
    # Mock agent responses
    with patch.object(orchestrator.content_agent, 'analyze', return_value=mock_content_moments):
        with patch.object(orchestrator.emotion_agent, 'analyze', return_value=mock_emotional_moments):
            with patch.object(orchestrator.topic_agent, 'analyze', return_value=mock_topic_segments):
                with patch.object(orchestrator.engagement_agent, 'analyze', return_value=mock_engagement_hooks):
                    result = await orchestrator.analyze_transcript(sample_transcript)
    
    # Verify result structure
    assert isinstance(result, AnalysisResult)
    assert result.content_moments == mock_content_moments
    assert result.emotional_moments == mock_emotional_moments
    assert result.topic_segments == mock_topic_segments
    assert result.engagement_hooks == mock_engagement_hooks
    assert result.transcript == sample_transcript


@pytest.mark.asyncio
async def test_orchestrator_returns_analysis_result(
    orchestrator,
    sample_transcript,
    mock_content_moments,
    mock_emotional_moments,
    mock_topic_segments,
    mock_engagement_hooks
):
    """Test orchestrator returns valid AnalysisResult"""
    # Mock agent responses
    with patch.object(orchestrator.content_agent, 'analyze', return_value=mock_content_moments):
        with patch.object(orchestrator.emotion_agent, 'analyze', return_value=mock_emotional_moments):
            with patch.object(orchestrator.topic_agent, 'analyze', return_value=mock_topic_segments):
                with patch.object(orchestrator.engagement_agent, 'analyze', return_value=mock_engagement_hooks):
                    result = await orchestrator.analyze_transcript(sample_transcript)
    
    assert isinstance(result, AnalysisResult)
    assert hasattr(result, 'content_moments')
    assert hasattr(result, 'emotional_moments')
    assert hasattr(result, 'topic_segments')
    assert hasattr(result, 'engagement_hooks')
    assert hasattr(result, 'transcript')


# ===== Synchronous Wrapper Tests =====

def test_orchestrator_sync_wrapper_works(
    orchestrator,
    sample_transcript,
    mock_content_moments,
    mock_emotional_moments,
    mock_topic_segments,
    mock_engagement_hooks
):
    """Test synchronous wrapper for analyze_transcript"""
    # Mock agent responses
    with patch.object(orchestrator.content_agent, 'analyze', return_value=mock_content_moments):
        with patch.object(orchestrator.emotion_agent, 'analyze', return_value=mock_emotional_moments):
            with patch.object(orchestrator.topic_agent, 'analyze', return_value=mock_topic_segments):
                with patch.object(orchestrator.engagement_agent, 'analyze', return_value=mock_engagement_hooks):
                    result = orchestrator.analyze_transcript_sync(sample_transcript)
    
    # Verify result
    assert isinstance(result, AnalysisResult)
    assert result.content_moments == mock_content_moments
    assert result.emotional_moments == mock_emotional_moments
    assert result.topic_segments == mock_topic_segments
    assert result.engagement_hooks == mock_engagement_hooks


# ===== Error Handling Tests =====

@pytest.mark.asyncio
async def test_orchestrator_handles_agent_failure(orchestrator, sample_transcript):
    """Test orchestrator propagates agent failures"""
    # Make one agent fail
    with patch.object(orchestrator.content_agent, 'analyze', side_effect=Exception("Agent failed")):
        with pytest.raises(Exception, match="Agent failed"):
            await orchestrator.analyze_transcript(sample_transcript)


@pytest.mark.asyncio
async def test_orchestrator_handles_empty_transcript(orchestrator):
    """Test orchestrator handles transcript with no segments"""
    empty_transcript = Transcript(
        video_id="empty",
        language="en",
        duration=0.0,
        segments=[]
    )
    
    # Mock agents to return empty results
    with patch.object(orchestrator.content_agent, 'analyze', return_value=[]):
        with patch.object(orchestrator.emotion_agent, 'analyze', return_value=[]):
            with patch.object(orchestrator.topic_agent, 'analyze', return_value=[]):
                with patch.object(orchestrator.engagement_agent, 'analyze', return_value=[]):
                    result = await orchestrator.analyze_transcript(empty_transcript)
    
    assert isinstance(result, AnalysisResult)
    assert len(result.content_moments) == 0
    assert len(result.emotional_moments) == 0
    assert len(result.topic_segments) == 0
    assert len(result.engagement_hooks) == 0


# ===== Integration-Style Tests =====

@pytest.mark.asyncio
async def test_orchestrator_passes_correct_transcript_to_agents(
    orchestrator,
    sample_transcript
):
    """Test orchestrator passes transcript to each agent"""
    # Create mock that records what it receives
    received_transcripts = []
    
    def mock_analyze(transcript):
        received_transcripts.append(transcript)
        return []
    
    # Mock all agents
    with patch.object(orchestrator.content_agent, 'analyze', side_effect=mock_analyze):
        with patch.object(orchestrator.emotion_agent, 'analyze', side_effect=mock_analyze):
            with patch.object(orchestrator.topic_agent, 'analyze', side_effect=mock_analyze):
                with patch.object(orchestrator.engagement_agent, 'analyze', side_effect=mock_analyze):
                    await orchestrator.analyze_transcript(sample_transcript)
    
    # Verify all agents received the same transcript
    assert len(received_transcripts) == 4
    assert all(t == sample_transcript for t in received_transcripts)


@pytest.mark.asyncio
async def test_orchestrator_performance_benefit(
    orchestrator,
    sample_transcript,
    mock_content_moments,
    mock_emotional_moments,
    mock_topic_segments,
    mock_engagement_hooks
):
    """Test parallel execution provides performance benefit"""
    delay = 0.1  # Each agent takes 0.1s
    
    def slow_analyze(result):
        def analyze_func(transcript):
            time.sleep(delay)
            return result
        return analyze_func
    
    # Mock agents with delays
    with patch.object(orchestrator.content_agent, 'analyze', side_effect=slow_analyze(mock_content_moments)):
        with patch.object(orchestrator.emotion_agent, 'analyze', side_effect=slow_analyze(mock_emotional_moments)):
            with patch.object(orchestrator.topic_agent, 'analyze', side_effect=slow_analyze(mock_topic_segments)):
                with patch.object(orchestrator.engagement_agent, 'analyze', side_effect=slow_analyze(mock_engagement_hooks)):
                    start = time.time()
                    await orchestrator.analyze_transcript(sample_transcript)
                    elapsed = time.time() - start
    
    # Parallel should take ~0.1s, sequential would take ~0.4s
    # Allow some overhead but should be < 0.2s
    assert elapsed < 0.2, f"Parallel execution too slow: {elapsed}s (expected < 0.2s)"


# ===== Edge Cases =====

@pytest.mark.asyncio
async def test_orchestrator_handles_agents_returning_many_results(
    orchestrator,
    sample_transcript
):
    """Test orchestrator handles agents returning many results"""
    # Create many results
    many_content = [
        ContentMoment(
            timestamp_range=(i, i+5),
            summary=f"Content {i}",
            importance_score=7.0,
            content_type="fact",
            reasoning="Test"
        )
        for i in range(20)
    ]
    
    with patch.object(orchestrator.content_agent, 'analyze', return_value=many_content):
        with patch.object(orchestrator.emotion_agent, 'analyze', return_value=[]):
            with patch.object(orchestrator.topic_agent, 'analyze', return_value=[]):
                with patch.object(orchestrator.engagement_agent, 'analyze', return_value=[]):
                    result = await orchestrator.analyze_transcript(sample_transcript)
    
    assert len(result.content_moments) == 20


def test_orchestrator_config_accessible(orchestrator, api_config):
    """Test orchestrator exposes config property"""
    assert orchestrator.config == api_config
    assert orchestrator.config.gemini_api_key == "test-key-12345"
