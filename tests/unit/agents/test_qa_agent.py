"""Unit tests for QualityAssuranceAgent"""

import pytest
from unittest.mock import Mock, patch

from clipper.agents.qa_agent import QualityAssuranceAgent
from clipper.core.models import (
    ValidationResult,
    ClipProposal,
    ClipScores,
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
def qa_agent(api_config):
    """Create QualityAssuranceAgent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            return QualityAssuranceAgent(api_config, approval_threshold=70.0)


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
            ),
            TranscriptSegment(
                id=2,
                start_time=30.0,
                end_time=45.0,
                text="The key is to focus on one task at a time. This eliminates distractions.",
                words=[Word(text="The", start_time=30.0, end_time=30.2, confidence=0.97)]
            )
        ]
    )


@pytest.fixture
def sample_proposal():
    """Create sample clip proposal"""
    return ClipProposal(
        clip_id="test-clip-001",
        start_time=30.0,
        end_time=60.0,
        duration=30.0,
        title="Productivity Power Tips",
        description="Learn the secret to 10x productivity",
        reasoning="Combines high-value content with emotional peak",
        scores=ClipScores(
            virality_score=85.0,
            completeness_score=90.0,
            engagement_score=88.0,
            content_density_score=80.0,
            trend_alignment_score=75.0,
            audio_quality_score=95.0
        ),
        key_moments=[
            {"timestamp": 32.0, "type": "content", "description": "Key insight"},
            {"timestamp": 45.0, "type": "emotion", "description": "Excitement peak"}
        ]
    )


@pytest.fixture
def low_quality_proposal():
    """Create low-quality proposal that should fail validation"""
    return ClipProposal(
        clip_id="test-clip-002",
        start_time=5.0,
        end_time=12.0,
        duration=7.0,  # Too short
        title="Quick Intro",
        description="Just a quick intro",
        reasoning="Beginning of video",
        scores=ClipScores(
            virality_score=40.0,
            completeness_score=50.0,
            engagement_score=45.0,
            content_density_score=30.0,
            trend_alignment_score=35.0,
            audio_quality_score=60.0
        ),
        key_moments=[]
    )


# ===== Basic Initialization Tests =====

def test_qa_agent_initializes(qa_agent):
    """Test agent initializes correctly"""
    assert qa_agent.agent_name == "QualityAssuranceAgent"
    assert qa_agent.approval_threshold == 70.0


def test_qa_agent_properties(qa_agent):
    """Test agent properties are set correctly"""
    assert qa_agent.temperature == 0.3  # Lower for consistent evaluation
    assert qa_agent.max_tokens == 2500
    assert "Quality Assurance Expert" in qa_agent.system_prompt


def test_qa_agent_custom_threshold():
    """Test agent accepts custom approval threshold"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            config = APIConfig(gemini_api_key="test", gemini_model="gemini-1.5-flash")
            agent = QualityAssuranceAgent(config, approval_threshold=80.0)
            assert agent.approval_threshold == 80.0


# ===== Prompt Building Tests =====

def test_qa_agent_builds_prompt_with_proposals(qa_agent, sample_proposal, sample_transcript):
    """Test prompt building includes proposal details"""
    prompt = qa_agent.build_prompt({"proposals": [sample_proposal], "transcript": sample_transcript})
    
    # Verify prompt includes proposal info
    assert "test-clip-001" in prompt
    assert "Productivity Power Tips" in prompt
    assert "30.0s - 60.0s" in prompt
    assert "Duration: 30.0s" in prompt


def test_qa_agent_includes_all_scores_in_prompt(qa_agent, sample_proposal, sample_transcript):
    """Test all proposal scores are included"""
    prompt = qa_agent.build_prompt({"proposals": [sample_proposal], "transcript": sample_transcript})
    
    assert "Virality: 85.0/100" in prompt
    assert "Completeness: 90.0/100" in prompt
    assert "Engagement: 88.0/100" in prompt
    assert "Content Density: 80.0/100" in prompt
    assert "Trend Alignment: 75.0/100" in prompt
    assert "Audio Quality: 95.0/100" in prompt


def test_qa_agent_includes_transcript_for_context(qa_agent, sample_proposal, sample_transcript):
    """Test transcript is included for validation context"""
    prompt = qa_agent.build_prompt({"proposals": [sample_proposal], "transcript": sample_transcript})
    
    assert "Transcript (for context)" in prompt
    assert "Welcome to this tutorial" in prompt
    assert "Today we'll learn about productivity" in prompt


def test_qa_agent_includes_evaluation_criteria(qa_agent, sample_proposal, sample_transcript):
    """Test evaluation criteria are in prompt"""
    prompt = qa_agent.build_prompt({"proposals": [sample_proposal], "transcript": sample_transcript})
    
    assert "Completeness Score" in prompt
    assert "Context Independence Score" in prompt
    assert "Engagement Score" in prompt
    assert "Technical Compliance Score" in prompt
    assert "Overall Quality Score" in prompt


def test_qa_agent_includes_approval_threshold(qa_agent, sample_proposal, sample_transcript):
    """Test approval threshold is mentioned in prompt"""
    prompt = qa_agent.build_prompt({"proposals": [sample_proposal], "transcript": sample_transcript})
    
    assert "70.0" in prompt or "70" in prompt


# ===== Response Parsing Tests =====

def test_qa_agent_parses_valid_response(qa_agent):
    """Test parsing valid JSON response"""
    response_json = """{
        "validations": [
            {
                "clip_id": "test-clip-001",
                "completeness_score": 85.0,
                "context_independence_score": 90.0,
                "engagement_score": 88.0,
                "technical_compliance_score": 95.0,
                "overall_quality_score": 89.5,
                "approved": true,
                "issues": [],
                "suggestions": ["Could improve hook", "Consider trimming end"]
            }
        ]
    }"""
    
    validations = qa_agent.parse_response(response_json)
    
    assert len(validations) == 1
    assert isinstance(validations[0], ValidationResult)
    assert validations[0].clip_id == "test-clip-001"
    assert validations[0].completeness_score == 85.0
    assert validations[0].context_independence_score == 90.0
    assert validations[0].engagement_score == 88.0
    assert validations[0].technical_compliance_score == 95.0
    assert validations[0].overall_quality_score == 89.5
    assert validations[0].approved is True
    assert len(validations[0].issues) == 0
    assert len(validations[0].suggestions) == 2


def test_qa_agent_parses_multiple_validations(qa_agent):
    """Test parsing multiple validation results"""
    response_json = """{
        "validations": [
            {
                "clip_id": "clip-001",
                "completeness_score": 85.0,
                "context_independence_score": 90.0,
                "engagement_score": 88.0,
                "technical_compliance_score": 95.0,
                "overall_quality_score": 89.5,
                "approved": true,
                "issues": [],
                "suggestions": []
            },
            {
                "clip_id": "clip-002",
                "completeness_score": 60.0,
                "context_independence_score": 55.0,
                "engagement_score": 50.0,
                "technical_compliance_score": 65.0,
                "overall_quality_score": 57.5,
                "approved": false,
                "issues": ["Too short", "Incomplete thought"],
                "suggestions": ["Extend by 10 seconds", "Add conclusion"]
            }
        ]
    }"""
    
    validations = qa_agent.parse_response(response_json)
    
    assert len(validations) == 2
    assert validations[0].approved is True
    assert validations[1].approved is False
    assert len(validations[1].issues) == 2
    assert len(validations[1].suggestions) == 2


def test_qa_agent_handles_rejected_proposal(qa_agent):
    """Test parsing validation with rejection"""
    response_json = """{
        "validations": [
            {
                "clip_id": "bad-clip",
                "completeness_score": 45.0,
                "context_independence_score": 40.0,
                "engagement_score": 35.0,
                "technical_compliance_score": 50.0,
                "overall_quality_score": 42.5,
                "approved": false,
                "issues": [
                    "Starts mid-sentence",
                    "No clear conclusion",
                    "Relies on prior context"
                ],
                "suggestions": [
                    "Start 5 seconds earlier",
                    "Extend to include conclusion",
                    "Add more context"
                ]
            }
        ]
    }"""
    
    validations = qa_agent.parse_response(response_json)
    
    assert len(validations) == 1
    assert validations[0].approved is False
    assert validations[0].overall_quality_score < 70.0
    assert len(validations[0].issues) == 3
    assert len(validations[0].suggestions) == 3


# ===== Validation Method Tests =====

def test_qa_agent_validate_proposals_method(qa_agent, sample_proposal, sample_transcript):
    """Test validate_proposals convenience method"""
    mock_validations = [
        ValidationResult(
            clip_id=sample_proposal.clip_id,
            completeness_score=85.0,
            context_independence_score=90.0,
            engagement_score=88.0,
            technical_compliance_score=95.0,
            overall_quality_score=89.5,
            approved=True,
            issues=[],
            suggestions=[]
        )
    ]
    
    with patch.object(qa_agent, 'analyze', return_value=mock_validations):
        results = qa_agent.validate_proposals([sample_proposal], sample_transcript)
    
    assert len(results) == 1
    assert results[0].clip_id == sample_proposal.clip_id
    assert results[0].approved is True


def test_qa_agent_get_approved_proposals(qa_agent):
    """Test filtering to only approved proposals"""
    proposal1 = ClipProposal(
        clip_id="clip-001",
        start_time=10.0,
        end_time=30.0,
        duration=20.0,
        title="Good Clip",
        description="High quality",
        reasoning="Strong content",
        scores=ClipScores(
            virality_score=85.0,
            completeness_score=90.0,
            engagement_score=88.0,
            content_density_score=80.0,
            trend_alignment_score=75.0,
            audio_quality_score=95.0
        ),
        key_moments=[]
    )
    
    proposal2 = ClipProposal(
        clip_id="clip-002",
        start_time=40.0,
        end_time=50.0,
        duration=10.0,
        title="Bad Clip",
        description="Low quality",
        reasoning="Weak content",
        scores=ClipScores(
            virality_score=40.0,
            completeness_score=50.0,
            engagement_score=45.0,
            content_density_score=35.0,
            trend_alignment_score=30.0,
            audio_quality_score=60.0
        ),
        key_moments=[]
    )
    
    validations = [
        ValidationResult(
            clip_id="clip-001",
            completeness_score=85.0,
            context_independence_score=90.0,
            engagement_score=88.0,
            technical_compliance_score=95.0,
            overall_quality_score=89.5,
            approved=True,
            issues=[],
            suggestions=[]
        ),
        ValidationResult(
            clip_id="clip-002",
            completeness_score=45.0,
            context_independence_score=40.0,
            engagement_score=35.0,
            technical_compliance_score=50.0,
            overall_quality_score=42.5,
            approved=False,
            issues=["Too short"],
            suggestions=["Extend duration"]
        )
    ]
    
    approved = qa_agent.get_approved_proposals([proposal1, proposal2], validations)
    
    assert len(approved) == 1
    assert approved[0].clip_id == "clip-001"


def test_qa_agent_get_approved_proposals_empty_when_none_approved(qa_agent):
    """Test get_approved_proposals returns empty list when all rejected"""
    proposal = ClipProposal(
        clip_id="clip-001",
        start_time=10.0,
        end_time=30.0,
        duration=20.0,
        title="Clip",
        description="Desc",
        reasoning="Reason",
        scores=ClipScores(
            virality_score=50.0,
            completeness_score=50.0,
            engagement_score=50.0,
            content_density_score=50.0,
            trend_alignment_score=50.0,
            audio_quality_score=50.0
        ),
        key_moments=[]
    )
    
    validation = ValidationResult(
        clip_id="clip-001",
        completeness_score=45.0,
        context_independence_score=40.0,
        engagement_score=35.0,
        technical_compliance_score=50.0,
        overall_quality_score=42.5,
        approved=False,
        issues=["Quality too low"],
        suggestions=["Improve content"]
    )
    
    approved = qa_agent.get_approved_proposals([proposal], [validation])
    
    assert len(approved) == 0


# ===== Error Handling Tests =====

def test_qa_agent_handles_empty_validations(qa_agent):
    """Test handling empty validations list"""
    response_json = '{"validations": []}'
    
    validations = qa_agent.parse_response(response_json)
    
    assert len(validations) == 0
    assert isinstance(validations, list)


def test_qa_agent_handles_missing_optional_fields(qa_agent):
    """Test handling validations without optional fields"""
    response_json = """{
        "validations": [
            {
                "clip_id": "clip-001",
                "completeness_score": 85.0,
                "context_independence_score": 90.0,
                "engagement_score": 88.0,
                "technical_compliance_score": 95.0,
                "overall_quality_score": 89.5,
                "approved": true
            }
        ]
    }"""
    
    validations = qa_agent.parse_response(response_json)
    
    assert len(validations) == 1
    assert validations[0].issues == []
    assert validations[0].suggestions == []


# ===== Input Handling Tests =====

def test_qa_agent_handles_dict_input(qa_agent, sample_proposal, sample_transcript):
    """Test agent handles dict input format"""
    prompt = qa_agent.build_prompt({"proposals": [sample_proposal], "transcript": sample_transcript})
    
    assert isinstance(prompt, str)
    assert len(prompt) > 0


def test_qa_agent_handles_tuple_input(qa_agent, sample_proposal, sample_transcript):
    """Test agent handles tuple input format"""
    prompt = qa_agent.build_prompt(([sample_proposal], sample_transcript))
    
    assert isinstance(prompt, str)
    assert len(prompt) > 0


# ===== Edge Cases =====

def test_qa_agent_handles_multiple_proposals_in_prompt(qa_agent, sample_proposal, low_quality_proposal, sample_transcript):
    """Test prompt formatting with multiple proposals"""
    prompt = qa_agent.build_prompt({
        "proposals": [sample_proposal, low_quality_proposal],
        "transcript": sample_transcript
    })
    
    assert "Proposal 1:" in prompt
    assert "Proposal 2:" in prompt
    assert sample_proposal.clip_id in prompt
    assert low_quality_proposal.clip_id in prompt


def test_qa_agent_validates_score_ranges(qa_agent):
    """Test validation scores are in valid range (0-100)"""
    response_json = """{
        "validations": [
            {
                "clip_id": "clip-001",
                "completeness_score": 85.0,
                "context_independence_score": 90.0,
                "engagement_score": 88.0,
                "technical_compliance_score": 95.0,
                "overall_quality_score": 89.5,
                "approved": true,
                "issues": [],
                "suggestions": []
            }
        ]
    }"""
    
    validations = qa_agent.parse_response(response_json)
    v = validations[0]
    
    # All scores should be 0-100
    assert 0 <= v.completeness_score <= 100
    assert 0 <= v.context_independence_score <= 100
    assert 0 <= v.engagement_score <= 100
    assert 0 <= v.technical_compliance_score <= 100
    assert 0 <= v.overall_quality_score <= 100


def test_qa_agent_approval_threshold_in_system_prompt(qa_agent):
    """Test approval threshold is mentioned in system prompt"""
    assert "70.0" in qa_agent.system_prompt or "70" in qa_agent.system_prompt


def test_qa_agent_handles_proposal_with_many_key_moments(qa_agent, sample_transcript):
    """Test handling proposal with many key moments"""
    proposal = ClipProposal(
        clip_id="clip-001",
        start_time=10.0,
        end_time=60.0,
        duration=50.0,
        title="Long Clip",
        description="Many moments",
        reasoning="Comprehensive",
        scores=ClipScores(
            virality_score=85.0,
            completeness_score=90.0,
            engagement_score=88.0,
            content_density_score=80.0,
            trend_alignment_score=75.0,
            audio_quality_score=95.0
        ),
        key_moments=[{"timestamp": i, "type": "test", "description": "Moment"} for i in range(20)]
    )
    
    prompt = qa_agent.build_prompt({"proposals": [proposal], "transcript": sample_transcript})
    
    assert "Key Moments: 20 identified" in prompt
