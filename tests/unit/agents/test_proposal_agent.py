"""Unit tests for ClipProposalAgent"""

import pytest
from unittest.mock import Mock, patch
import json

from clipper.agents.proposal_agent import ClipProposalAgent
from clipper.core.models import (
    ClipProposal,
    ClipScores,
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
def proposal_agent(api_config):
    """Create ClipProposalAgent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            return ClipProposalAgent(api_config, min_duration=15.0, max_duration=90.0)


@pytest.fixture
def sample_transcript():
    """Create sample transcript"""
    return Transcript(
        video_id="test123",
        language="en",
        duration=120.0,
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0.0,
                end_time=5.0,
                text="Welcome to this tutorial.",
                words=[Word(text="Welcome", start_time=0.0, end_time=0.5, confidence=0.95)]
            ),
            TranscriptSegment(
                id=1,
                start_time=5.0,
                end_time=12.0,
                text="Today we'll learn about productivity.",
                words=[Word(text="Today", start_time=5.0, end_time=5.5, confidence=0.96)]
            )
        ]
    )


@pytest.fixture
def sample_analysis(sample_transcript):
    """Create sample analysis result"""
    return AnalysisResult(
        content_moments=[
            ContentMoment(
                timestamp_range=(5.0, 12.0),
                summary="Introduction to productivity",
                importance_score=8.0,
                content_type="insight",
                reasoning="Strong opening hook"
            ),
            ContentMoment(
                timestamp_range=(30.0, 45.0),
                summary="Key productivity principle",
                importance_score=9.0,
                content_type="advice",
                reasoning="Actionable advice"
            )
        ],
        emotional_moments=[
            EmotionalMoment(
                timestamp_range=(30.0, 45.0),
                emotion_type="excitement",
                intensity=8.5,
                virality_potential=9.0,
                description="High energy delivery",
                reasoning="Enthusiastic tone"
            )
        ],
        topic_segments=[
            TopicSegment(
                start_time=0.0,
                end_time=50.0,
                topic_summary="Productivity fundamentals",
                coherence_score=9.0,
                is_self_contained=True
            )
        ],
        engagement_hooks=[
            EngagementHook(
                timestamp=5.0,
                hook_type="question",
                engagement_potential=8.0,
                expected_behavior="audience curiosity",
                hook_text="Want to be more productive?"
            )
        ],
        transcript=sample_transcript
    )


# ===== Basic Initialization Tests =====

def test_proposal_agent_initializes(proposal_agent):
    """Test agent initializes correctly"""
    assert proposal_agent.agent_name == "ClipProposalAgent"
    assert proposal_agent.min_duration == 15.0
    assert proposal_agent.max_duration == 90.0


def test_proposal_agent_properties(proposal_agent):
    """Test agent properties are set correctly"""
    assert proposal_agent.temperature == 0.7
    assert proposal_agent.max_tokens == 3000
    assert "Clip Proposal Expert" in proposal_agent.system_prompt


def test_proposal_agent_custom_duration_constraints():
    """Test agent accepts custom duration constraints"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            config = APIConfig(gemini_api_key="test", gemini_model="gemini-1.5-flash")
            agent = ClipProposalAgent(config, min_duration=30.0, max_duration=60.0)
            assert agent.min_duration == 30.0
            assert agent.max_duration == 60.0


# ===== Prompt Building Tests =====

def test_proposal_agent_builds_prompt_with_analysis(proposal_agent, sample_analysis):
    """Test prompt building includes all analysis data"""
    prompt = proposal_agent._build_prompt_impl(sample_analysis, count=5)
    
    # Verify prompt includes all sections
    assert "Video Duration: 120.0s" in prompt
    assert "Content Moments" in prompt
    assert "Emotional Moments" in prompt
    assert "Topic Segments" in prompt
    assert "Engagement Hooks" in prompt
    assert "Generate 5 clip proposals" in prompt


def test_proposal_agent_includes_content_moments_in_prompt(proposal_agent, sample_analysis):
    """Test content moments are formatted in prompt"""
    prompt = proposal_agent._build_prompt_impl(sample_analysis, count=3)
    
    assert "Introduction to productivity" in prompt
    assert "importance: 8.0/10" in prompt


def test_proposal_agent_includes_emotional_moments_in_prompt(proposal_agent, sample_analysis):
    """Test emotional moments are formatted in prompt"""
    prompt = proposal_agent._build_prompt_impl(sample_analysis, count=3)
    
    assert "excitement" in prompt
    assert "intensity: 8.5/10" in prompt
    assert "virality: 9.0/10" in prompt


def test_proposal_agent_includes_topic_segments_in_prompt(proposal_agent, sample_analysis):
    """Test topic segments are formatted in prompt"""
    prompt = proposal_agent._build_prompt_impl(sample_analysis, count=3)
    
    assert "Productivity fundamentals" in prompt
    assert "coherence: 9.0/10" in prompt


def test_proposal_agent_includes_engagement_hooks_in_prompt(proposal_agent, sample_analysis):
    """Test engagement hooks are formatted in prompt"""
    prompt = proposal_agent._build_prompt_impl(sample_analysis, count=3)
    
    assert "question" in prompt
    assert "Want to be more productive?" in prompt


def test_proposal_agent_includes_duration_constraints(proposal_agent, sample_analysis):
    """Test duration constraints are in prompt"""
    prompt = proposal_agent._build_prompt_impl(sample_analysis, count=3)
    
    assert "15.0s - 90.0s" in prompt
    assert "Clip Duration Constraints" in prompt


# ===== Response Parsing Tests =====

def test_proposal_agent_parses_valid_response(proposal_agent):
    """Test parsing valid JSON response"""
    response_json = """{
        "proposals": [
            {
                "start_time": 30.0,
                "end_time": 60.0,
                "title": "Productivity Power Tips",
                "description": "Learn the secret to 10x productivity",
                "reasoning": "Combines high-value content with emotional peak",
                "scores": {
                    "virality_score": 85.0,
                    "completeness_score": 90.0,
                    "engagement_score": 88.0,
                    "content_density_score": 80.0,
                    "trend_alignment_score": 75.0,
                    "audio_quality_score": 95.0
                },
                "key_moments": [
                    {"timestamp": 32.0, "type": "content", "description": "Key insight"},
                    {"timestamp": 45.0, "type": "emotion", "description": "Excitement peak"}
                ]
            }
        ]
    }"""
    
    proposals = proposal_agent.parse_response(response_json)
    
    assert len(proposals) == 1
    assert isinstance(proposals[0], ClipProposal)
    assert proposals[0].start_time == 30.0
    assert proposals[0].end_time == 60.0
    assert proposals[0].duration == 30.0
    assert proposals[0].title == "Productivity Power Tips"
    assert isinstance(proposals[0].scores, ClipScores)
    assert proposals[0].scores.virality_score == 85.0
    assert len(proposals[0].key_moments) == 2


def test_proposal_agent_parses_multiple_proposals(proposal_agent):
    """Test parsing multiple proposals"""
    response_json = """{
        "proposals": [
            {
                "start_time": 10.0,
                "end_time": 30.0,
                "title": "Clip 1",
                "description": "First clip",
                "reasoning": "Good content",
                "scores": {
                    "virality_score": 80.0,
                    "completeness_score": 85.0,
                    "engagement_score": 75.0,
                    "content_density_score": 70.0,
                    "trend_alignment_score": 80.0,
                    "audio_quality_score": 90.0
                },
                "key_moments": []
            },
            {
                "start_time": 40.0,
                "end_time": 70.0,
                "title": "Clip 2",
                "description": "Second clip",
                "reasoning": "Great emotion",
                "scores": {
                    "virality_score": 90.0,
                    "completeness_score": 88.0,
                    "engagement_score": 92.0,
                    "content_density_score": 85.0,
                    "trend_alignment_score": 87.0,
                    "audio_quality_score": 95.0
                },
                "key_moments": []
            }
        ]
    }"""
    
    proposals = proposal_agent.parse_response(response_json)
    
    assert len(proposals) == 2
    assert all(isinstance(p, ClipProposal) for p in proposals)
    assert proposals[0].title == "Clip 1"
    assert proposals[1].title == "Clip 2"


def test_proposal_agent_generates_unique_clip_ids(proposal_agent):
    """Test each proposal gets unique clip_id"""
    response_json = """{
        "proposals": [
            {
                "start_time": 10.0,
                "end_time": 30.0,
                "title": "Clip 1",
                "description": "First",
                "reasoning": "Good",
                "scores": {
                    "virality_score": 80.0,
                    "completeness_score": 85.0,
                    "engagement_score": 75.0,
                    "content_density_score": 70.0,
                    "trend_alignment_score": 80.0,
                    "audio_quality_score": 90.0
                },
                "key_moments": []
            },
            {
                "start_time": 40.0,
                "end_time": 70.0,
                "title": "Clip 2",
                "description": "Second",
                "reasoning": "Great",
                "scores": {
                    "virality_score": 90.0,
                    "completeness_score": 88.0,
                    "engagement_score": 92.0,
                    "content_density_score": 85.0,
                    "trend_alignment_score": 87.0,
                    "audio_quality_score": 95.0
                },
                "key_moments": []
            }
        ]
    }"""
    
    proposals = proposal_agent.parse_response(response_json)
    
    # All clip_ids should be unique
    clip_ids = [p.clip_id for p in proposals]
    assert len(clip_ids) == len(set(clip_ids))
    
    # All should be valid UUIDs (non-empty strings)
    assert all(len(cid) > 0 for cid in clip_ids)


def test_proposal_agent_calculates_duration(proposal_agent):
    """Test duration is calculated from start/end times"""
    response_json = """{
        "proposals": [
            {
                "start_time": 25.5,
                "end_time": 50.5,
                "title": "Test Clip",
                "description": "Test",
                "reasoning": "Test",
                "scores": {
                    "virality_score": 80.0,
                    "completeness_score": 85.0,
                    "engagement_score": 75.0,
                    "content_density_score": 70.0,
                    "trend_alignment_score": 80.0,
                    "audio_quality_score": 90.0
                },
                "key_moments": []
            }
        ]
    }"""
    
    proposals = proposal_agent.parse_response(response_json)
    
    assert proposals[0].duration == 25.0  # 50.5 - 25.5


# ===== Platform-Specific Tests =====

def test_proposal_agent_adjusts_for_instagram(proposal_agent, sample_analysis):
    """Test duration constraints adjust for Instagram"""
    with patch.object(proposal_agent, 'analyze', return_value=[]):
        proposal_agent.generate_proposals(sample_analysis, count=3, platform="instagram")
        
        assert proposal_agent.min_duration == 15
        assert proposal_agent.max_duration == 90


def test_proposal_agent_adjusts_for_tiktok(proposal_agent, sample_analysis):
    """Test duration constraints adjust for TikTok"""
    with patch.object(proposal_agent, 'analyze', return_value=[]):
        proposal_agent.generate_proposals(sample_analysis, count=3, platform="tiktok")
        
        assert proposal_agent.min_duration == 15
        assert proposal_agent.max_duration == 180


def test_proposal_agent_adjusts_for_youtube(proposal_agent, sample_analysis):
    """Test duration constraints adjust for YouTube"""
    with patch.object(proposal_agent, 'analyze', return_value=[]):
        proposal_agent.generate_proposals(sample_analysis, count=3, platform="youtube")
        
        assert proposal_agent.min_duration == 30
        assert proposal_agent.max_duration == 60


def test_proposal_agent_handles_unknown_platform(proposal_agent, sample_analysis):
    """Test unknown platform keeps default constraints"""
    original_min = proposal_agent.min_duration
    original_max = proposal_agent.max_duration
    
    with patch.object(proposal_agent, 'analyze', return_value=[]):
        proposal_agent.generate_proposals(sample_analysis, count=3, platform="unknown")
        
        # Should keep original values
        assert proposal_agent.min_duration == original_min
        assert proposal_agent.max_duration == original_max


# ===== Error Handling Tests =====

def test_proposal_agent_handles_empty_proposals(proposal_agent):
    """Test handling empty proposals list"""
    response_json = '{"proposals": []}'
    
    proposals = proposal_agent.parse_response(response_json)
    
    assert len(proposals) == 0
    assert isinstance(proposals, list)


def test_proposal_agent_handles_missing_key_moments(proposal_agent):
    """Test handling proposals without key_moments"""
    response_json = """{
        "proposals": [
            {
                "start_time": 10.0,
                "end_time": 30.0,
                "title": "Test",
                "description": "Test",
                "reasoning": "Test",
                "scores": {
                    "virality_score": 80.0,
                    "completeness_score": 85.0,
                    "engagement_score": 75.0,
                    "content_density_score": 70.0,
                    "trend_alignment_score": 80.0,
                    "audio_quality_score": 90.0
                }
            }
        ]
    }"""
    
    proposals = proposal_agent.parse_response(response_json)
    
    assert len(proposals) == 1
    assert proposals[0].key_moments == []


# ===== Input Handling Tests =====

def test_proposal_agent_handles_dict_input(proposal_agent, sample_analysis):
    """Test agent handles dict input format"""
    prompt = proposal_agent.build_prompt({"analysis": sample_analysis, "count": 5})
    
    assert "Generate 5 clip proposals" in prompt
    assert isinstance(prompt, str)


def test_proposal_agent_handles_direct_analysis_input(proposal_agent, sample_analysis):
    """Test agent handles direct AnalysisResult input"""
    prompt = proposal_agent.build_prompt(sample_analysis)
    
    # Should default to 5 proposals
    assert "Generate 5 clip proposals" in prompt


# ===== Edge Cases =====

def test_proposal_agent_handles_analysis_with_no_moments(proposal_agent, sample_transcript):
    """Test agent handles analysis with empty results"""
    empty_analysis = AnalysisResult(
        content_moments=[],
        emotional_moments=[],
        topic_segments=[],
        engagement_hooks=[],
        transcript=sample_transcript
    )
    
    prompt = proposal_agent._build_prompt_impl(empty_analysis, count=3)
    
    assert "None identified" in prompt or "None" in prompt


def test_proposal_agent_validates_scores_in_range(proposal_agent):
    """Test proposals have scores in valid range (0-100)"""
    response_json = """{
        "proposals": [
            {
                "start_time": 10.0,
                "end_time": 30.0,
                "title": "Test",
                "description": "Test",
                "reasoning": "Test",
                "scores": {
                    "virality_score": 85.0,
                    "completeness_score": 90.0,
                    "engagement_score": 88.0,
                    "content_density_score": 75.0,
                    "trend_alignment_score": 80.0,
                    "audio_quality_score": 95.0
                },
                "key_moments": []
            }
        ]
    }"""
    
    proposals = proposal_agent.parse_response(response_json)
    scores = proposals[0].scores
    
    # All scores should be 0-100
    assert 0 <= scores.virality_score <= 100
    assert 0 <= scores.completeness_score <= 100
    assert 0 <= scores.engagement_score <= 100
    assert 0 <= scores.content_density_score <= 100
    assert 0 <= scores.trend_alignment_score <= 100
    assert 0 <= scores.audio_quality_score <= 100
