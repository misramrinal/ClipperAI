"""Integration tests for Phase 4: Orchestration & Selection"""

import pytest
import asyncio
from unittest.mock import Mock, patch

from clipper.agents.orchestrator import OrchestratorAgent
from clipper.agents.proposal_agent import ClipProposalAgent
from clipper.agents.qa_agent import QualityAssuranceAgent
from clipper.core.models import (
    AnalysisResult,
    ContentMoment,
    EmotionalMoment,
    TopicSegment,
    EngagementHook,
    ClipProposal,
    ValidationResult,
    Transcript,
    TranscriptSegment,
    Word,
)
from clipper.config.manager import APIConfig


@pytest.fixture
def api_config():
    """Create test API configuration"""
    return APIConfig(
        gemini_api_key="test-integration-key",
        whisper_model="tiny",
        whisper_device="cpu",
        gemini_model="gemini-1.5-flash"
    )


@pytest.fixture
def sample_transcript():
    """Create comprehensive test transcript"""
    return Transcript(
        video_id="integration-test",
        language="en",
        duration=180.0,  # 3 minutes
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0.0,
                end_time=10.0,
                text="Welcome everyone! Today we're going to talk about productivity hacks that actually work.",
                words=[Word(text="Welcome", start_time=0.0, end_time=0.5, confidence=0.95)]
            ),
            TranscriptSegment(
                id=1,
                start_time=10.0,
                end_time=25.0,
                text="The first secret is single-tasking. Stop multitasking. Your brain can only focus on one thing at a time.",
                words=[Word(text="The", start_time=10.0, end_time=10.2, confidence=0.96)]
            ),
            TranscriptSegment(
                id=2,
                start_time=25.0,
                end_time=45.0,
                text="Here's what happens when you try to multitask. Your brain switches between tasks. Each switch costs you time and energy.",
                words=[Word(text="Here's", start_time=25.0, end_time=25.3, confidence=0.97)]
            ),
            TranscriptSegment(
                id=3,
                start_time=45.0,
                end_time=70.0,
                text="Studies show you lose up to 40% of your productivity when multitasking. That's huge! Imagine getting 40% more done by changing one simple thing.",
                words=[Word(text="Studies", start_time=45.0, end_time=45.5, confidence=0.98)]
            ),
            TranscriptSegment(
                id=4,
                start_time=70.0,
                end_time=95.0,
                text="So here's what I want you to do. Pick one task. Set a timer for 25 minutes. Focus only on that task. Nothing else.",
                words=[Word(text="So", start_time=70.0, end_time=70.2, confidence=0.96)]
            ),
            TranscriptSegment(
                id=5,
                start_time=95.0,
                end_time=120.0,
                text="This is called the Pomodoro Technique. It's simple, it's powerful, and it will change your life. I promise you.",
                words=[Word(text="This", start_time=95.0, end_time=95.2, confidence=0.97)]
            ),
            TranscriptSegment(
                id=6,
                start_time=120.0,
                end_time=145.0,
                text="After 25 minutes, take a 5 minute break. Walk around. Get water. Do anything except work. This is crucial.",
                words=[Word(text="After", start_time=120.0, end_time=120.3, confidence=0.96)]
            ),
            TranscriptSegment(
                id=7,
                start_time=145.0,
                end_time=180.0,
                text="Try this tomorrow. Just one Pomodoro. See how much more focused you feel. You'll never go back to multitasking. Thanks for watching!",
                words=[Word(text="Try", start_time=145.0, end_time=145.2, confidence=0.95)]
            )
        ]
    )


@pytest.fixture
def mock_analysis_result(sample_transcript):
    """Create mock analysis result with all agent outputs"""
    return AnalysisResult(
        content_moments=[
            ContentMoment(
                timestamp_range=(10.0, 25.0),
                summary="Single-tasking principle explained",
                importance_score=9.0,
                content_type="advice",
                reasoning="Core productivity principle with clear explanation"
            ),
            ContentMoment(
                timestamp_range=(45.0, 70.0),
                summary="40% productivity loss statistic from multitasking",
                importance_score=9.5,
                content_type="fact",
                reasoning="Powerful statistic with real impact"
            ),
            ContentMoment(
                timestamp_range=(70.0, 95.0),
                summary="Actionable Pomodoro Technique instructions",
                importance_score=8.5,
                content_type="advice",
                reasoning="Clear, specific action steps"
            ),
            ContentMoment(
                timestamp_range=(95.0, 120.0),
                summary="Pomodoro Technique introduction",
                importance_score=8.0,
                content_type="insight",
                reasoning="Names the technique, adds credibility"
            )
        ],
        emotional_moments=[
            EmotionalMoment(
                timestamp_range=(0.0, 10.0),
                emotion_type="excitement",
                intensity=7.5,
                virality_potential=7.0,
                description="Enthusiastic welcome and hook",
                reasoning="High energy opening"
            ),
            EmotionalMoment(
                timestamp_range=(45.0, 70.0),
                emotion_type="surprise",
                intensity=8.5,
                virality_potential=9.0,
                description="Shocking 40% productivity loss revelation",
                reasoning="Unexpected statistic creates wow moment"
            ),
            EmotionalMoment(
                timestamp_range=(95.0, 120.0),
                emotion_type="confidence",
                intensity=8.0,
                virality_potential=7.5,
                description="Promise of life-changing results",
                reasoning="Strong conviction and promise"
            )
        ],
        topic_segments=[
            TopicSegment(
                start_time=0.0,
                end_time=45.0,
                topic_summary="Introduction and problem statement (multitasking is bad)",
                coherence_score=9.0,
                is_self_contained=False
            ),
            TopicSegment(
                start_time=45.0,
                end_time=120.0,
                topic_summary="Solution: Pomodoro Technique with implementation steps",
                coherence_score=9.5,
                is_self_contained=True
            ),
            TopicSegment(
                start_time=120.0,
                end_time=180.0,
                topic_summary="Break protocol and call-to-action",
                coherence_score=8.5,
                is_self_contained=False
            )
        ],
        engagement_hooks=[
            EngagementHook(
                timestamp=10.0,
                hook_type="bold_claim",
                engagement_potential=8.0,
                expected_behavior="audience curiosity",
                hook_text="The first secret is single-tasking"
            ),
            EngagementHook(
                timestamp=45.0,
                hook_type="question",
                engagement_potential=8.5,
                expected_behavior="audience reflection",
                hook_text="Here's what happens when you try to multitask"
            ),
            EngagementHook(
                timestamp=48.0,
                hook_type="shocking_fact",
                engagement_potential=9.5,
                expected_behavior="surprise and shareability",
                hook_text="You lose up to 40% of your productivity when multitasking"
            ),
            EngagementHook(
                timestamp=70.0,
                hook_type="call_to_action",
                engagement_potential=8.5,
                expected_behavior="action taking",
                hook_text="So here's what I want you to do"
            )
        ],
        transcript=sample_transcript
    )


# ===== Full Pipeline Integration Tests =====

@pytest.mark.integration
@pytest.mark.asyncio
async def test_full_orchestration_pipeline(api_config, sample_transcript):
    """Test complete orchestration pipeline with all agents"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            orchestrator = OrchestratorAgent(api_config)
            
            # Mock each agent's analyze method
            mock_content = [
                ContentMoment(
                    timestamp_range=(10.0, 25.0),
                    summary="Test content",
                    importance_score=8.0,
                    content_type="advice",
                    reasoning="Test"
                )
            ]
            
            mock_emotion = [
                EmotionalMoment(
                    timestamp_range=(10.0, 25.0),
                    emotion_type="excitement",
                    intensity=7.5,
                    virality_potential=8.0,
                    description="Test emotion",
                    reasoning="Test"
                )
            ]
            
            mock_topic = [
                TopicSegment(
                    start_time=0.0,
                    end_time=50.0,
                    topic_summary="Test topic",
                    coherence_score=9.0,
                    is_self_contained=True
                )
            ]
            
            mock_engagement = [
                EngagementHook(
                    timestamp=10.0,
                    hook_type="question",
                    engagement_potential=8.0,
                    expected_behavior="curiosity",
                    hook_text="Test hook"
                )
            ]
            
            with patch.object(orchestrator.content_agent, 'analyze', return_value=mock_content):
                with patch.object(orchestrator.emotion_agent, 'analyze', return_value=mock_emotion):
                    with patch.object(orchestrator.topic_agent, 'analyze', return_value=mock_topic):
                        with patch.object(orchestrator.engagement_agent, 'analyze', return_value=mock_engagement):
                            result = await orchestrator.analyze_transcript(sample_transcript)
            
            # Verify result structure
            assert isinstance(result, AnalysisResult)
            assert len(result.content_moments) > 0
            assert len(result.emotional_moments) > 0
            assert len(result.topic_segments) > 0
            assert len(result.engagement_hooks) > 0


@pytest.mark.integration
def test_proposal_generation_from_analysis(api_config, mock_analysis_result):
    """Test clip proposal generation from analysis"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            proposal_agent = ClipProposalAgent(api_config)
            
            # Mock the LLM response
            mock_proposals = [
                ClipProposal(
                    clip_id="clip-001",
                    start_time=45.0,
                    end_time=70.0,
                    duration=25.0,
                    title="40% Productivity Loss Exposed",
                    description="Shocking statistic about multitasking",
                    reasoning="High virality potential with surprising fact",
                    scores=ClipScores(
                        virality_score=90.0,
                        completeness_score=85.0,
                        engagement_score=92.0,
                        content_density_score=88.0,
                        trend_alignment_score=85.0,
                        audio_quality_score=90.0
                    ),
                    key_moments=[
                        {"timestamp": 48.0, "type": "fact", "description": "40% stat"},
                        {"timestamp": 65.0, "type": "emotion", "description": "Excitement"}
                    ]
                )
            ]
            
            with patch.object(proposal_agent, 'analyze', return_value=mock_proposals):
                proposals = proposal_agent.generate_proposals(mock_analysis_result, count=3)
            
            assert len(proposals) > 0
            assert all(isinstance(p, ClipProposal) for p in proposals)
            assert all(15.0 <= p.duration <= 90.0 for p in proposals)


@pytest.mark.integration
def test_qa_validation_of_proposals(api_config, mock_analysis_result):
    """Test QA validation of clip proposals"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            qa_agent = QualityAssuranceAgent(api_config)
            
            # Create test proposals
            proposals = [
                ClipProposal(
                    clip_id="good-clip",
                    start_time=45.0,
                    end_time=70.0,
                    duration=25.0,
                    title="Great Clip",
                    description="High quality",
                    reasoning="Strong content",
                    scores=ClipScores(
                        virality_score=90.0,
                        completeness_score=85.0,
                        engagement_score=92.0,
                        content_density_score=88.0,
                        trend_alignment_score=85.0,
                        audio_quality_score=90.0
                    ),
                    key_moments=[]
                ),
                ClipProposal(
                    clip_id="bad-clip",
                    start_time=5.0,
                    end_time=15.0,
                    duration=10.0,
                    title="Weak Clip",
                    description="Low quality",
                    reasoning="Insufficient content",
                    scores=ClipScores(
                        virality_score=40.0,
                        completeness_score=45.0,
                        engagement_score=35.0,
                        content_density_score=30.0,
                        trend_alignment_score=40.0,
                        audio_quality_score=50.0
                    ),
                    key_moments=[]
                )
            ]
            
            # Mock QA response
            mock_validations = [
                ValidationResult(
                    clip_id="good-clip",
                    completeness_score=85.0,
                    context_independence_score=88.0,
                    engagement_score=90.0,
                    technical_compliance_score=92.0,
                    overall_quality_score=88.75,
                    approved=True,
                    issues=[],
                    suggestions=[]
                ),
                ValidationResult(
                    clip_id="bad-clip",
                    completeness_score=45.0,
                    context_independence_score=40.0,
                    engagement_score=35.0,
                    technical_compliance_score=50.0,
                    overall_quality_score=42.5,
                    approved=False,
                    issues=["Too short", "Incomplete thought"],
                    suggestions=["Extend duration", "Include more context"]
                )
            ]
            
            with patch.object(qa_agent, 'analyze', return_value=mock_validations):
                validations = qa_agent.validate_proposals(proposals, mock_analysis_result.transcript)
            
            assert len(validations) == 2
            assert validations[0].approved is True
            assert validations[1].approved is False
            
            # Test filtering
            approved = qa_agent.get_approved_proposals(proposals, validations)
            assert len(approved) == 1
            assert approved[0].clip_id == "good-clip"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_end_to_end_clip_selection(api_config, sample_transcript, mock_analysis_result):
    """Test complete end-to-end clip selection pipeline"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            # Step 1: Orchestrate analysis
            orchestrator = OrchestratorAgent(api_config)
            
            with patch.object(orchestrator.content_agent, 'analyze', return_value=mock_analysis_result.content_moments):
                with patch.object(orchestrator.emotion_agent, 'analyze', return_value=mock_analysis_result.emotional_moments):
                    with patch.object(orchestrator.topic_agent, 'analyze', return_value=mock_analysis_result.topic_segments):
                        with patch.object(orchestrator.engagement_agent, 'analyze', return_value=mock_analysis_result.engagement_hooks):
                            analysis = await orchestrator.analyze_transcript(sample_transcript)
            
            # Step 2: Generate proposals
            proposal_agent = ClipProposalAgent(api_config)
            
            mock_proposals = [
                ClipProposal(
                    clip_id=f"clip-{i:03d}",
                    start_time=30.0 + (i * 20),
                    end_time=55.0 + (i * 20),
                    duration=25.0,
                    title=f"Clip {i}",
                    description="Test clip",
                    reasoning="Test",
                    scores=ClipScores(
                        virality_score=85.0,
                        completeness_score=80.0,
                        engagement_score=82.0,
                        content_density_score=78.0,
                        trend_alignment_score=80.0,
                        audio_quality_score=85.0
                    ),
                    key_moments=[]
                )
                for i in range(5)
            ]
            
            with patch.object(proposal_agent, 'analyze', return_value=mock_proposals):
                proposals = proposal_agent.generate_proposals(analysis, count=5)
            
            # Step 3: Validate proposals
            qa_agent = QualityAssuranceAgent(api_config)
            
            mock_validations = [
                ValidationResult(
                    clip_id=p.clip_id,
                    completeness_score=80.0,
                    context_independence_score=82.0,
                    engagement_score=78.0,
                    technical_compliance_score=85.0,
                    overall_quality_score=81.25,
                    approved=True,
                    issues=[],
                    suggestions=[]
                )
                for p in proposals[:3]  # Approve first 3
            ] + [
                ValidationResult(
                    clip_id=p.clip_id,
                    completeness_score=60.0,
                    context_independence_score=58.0,
                    engagement_score=55.0,
                    technical_compliance_score=65.0,
                    overall_quality_score=59.5,
                    approved=False,
                    issues=["Quality concerns"],
                    suggestions=["Improve content"]
                )
                for p in proposals[3:]  # Reject last 2
            ]
            
            with patch.object(qa_agent, 'analyze', return_value=mock_validations):
                validations = qa_agent.validate_proposals(proposals, sample_transcript)
            
            # Filter to approved only
            approved_proposals = qa_agent.get_approved_proposals(proposals, validations)
            
            # Verify pipeline results
            assert len(proposals) == 5
            assert len(validations) == 5
            assert len(approved_proposals) == 3
            assert all(p.clip_id in [ap.clip_id for ap in approved_proposals] for p in proposals[:3])


# ===== Platform-Specific Tests =====

@pytest.mark.integration
def test_platform_specific_proposal_generation(api_config, mock_analysis_result):
    """Test proposals adapt to different platforms"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            proposal_agent = ClipProposalAgent(api_config)
            
            # Test Instagram constraints
            with patch.object(proposal_agent, 'analyze', return_value=[]):
                proposal_agent.generate_proposals(mock_analysis_result, count=3, platform="instagram")
                assert proposal_agent.min_duration == 15
                assert proposal_agent.max_duration == 90
            
            # Test TikTok constraints
            with patch.object(proposal_agent, 'analyze', return_value=[]):
                proposal_agent.generate_proposals(mock_analysis_result, count=3, platform="tiktok")
                assert proposal_agent.min_duration == 15
                assert proposal_agent.max_duration == 180
            
            # Test YouTube constraints
            with patch.object(proposal_agent, 'analyze', return_value=[]):
                proposal_agent.generate_proposals(mock_analysis_result, count=3, platform="youtube")
                assert proposal_agent.min_duration == 30
                assert proposal_agent.max_duration == 60


# ===== Performance Tests =====

@pytest.mark.integration
@pytest.mark.asyncio
async def test_orchestration_parallel_performance(api_config, sample_transcript):
    """Test orchestration actually runs agents in parallel"""
    import time
    
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            orchestrator = OrchestratorAgent(api_config)
            
            # Mock agents with delays
            delay = 0.1
            
            def slow_analyze(result):
                def func(transcript):
                    time.sleep(delay)
                    return result
                return func
            
            with patch.object(orchestrator.content_agent, 'analyze', side_effect=slow_analyze([])):
                with patch.object(orchestrator.emotion_agent, 'analyze', side_effect=slow_analyze([])):
                    with patch.object(orchestrator.topic_agent, 'analyze', side_effect=slow_analyze([])):
                        with patch.object(orchestrator.engagement_agent, 'analyze', side_effect=slow_analyze([])):
                            start = time.time()
                            await orchestrator.analyze_transcript(sample_transcript)
                            elapsed = time.time() - start
            
            # If running in parallel, should take ~0.1s
            # If sequential, would take ~0.4s
            assert elapsed < 0.2, f"Parallel execution too slow: {elapsed}s"


# ===== Edge Cases =====

@pytest.mark.integration
def test_empty_analysis_handling(api_config, sample_transcript):
    """Test system handles analysis with no results"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            empty_analysis = AnalysisResult(
                content_moments=[],
                emotional_moments=[],
                topic_segments=[],
                engagement_hooks=[],
                transcript=sample_transcript
            )
            
            proposal_agent = ClipProposalAgent(api_config)
            
            # Should handle empty analysis gracefully
            with patch.object(proposal_agent, 'analyze', return_value=[]):
                proposals = proposal_agent.generate_proposals(empty_analysis, count=3)
                
                # May return empty list or few proposals
                assert isinstance(proposals, list)


@pytest.mark.integration
def test_all_proposals_rejected(api_config, sample_transcript):
    """Test handling when QA rejects all proposals"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            qa_agent = QualityAssuranceAgent(api_config)
            
            proposals = [
                ClipProposal(
                    clip_id=f"clip-{i}",
                    start_time=i * 10,
                    end_time=(i * 10) + 20,
                    duration=20.0,
                    title=f"Clip {i}",
                    description="Low quality",
                    reasoning="Test",
                    scores=ClipScores(
                        virality_score=40.0,
                        completeness_score=45.0,
                        engagement_score=35.0,
                        content_density_score=30.0,
                        trend_alignment_score=40.0,
                        audio_quality_score=50.0
                    ),
                    key_moments=[]
                )
                for i in range(3)
            ]
            
            mock_validations = [
                ValidationResult(
                    clip_id=p.clip_id,
                    completeness_score=45.0,
                    context_independence_score=40.0,
                    engagement_score=35.0,
                    technical_compliance_score=50.0,
                    overall_quality_score=42.5,
                    approved=False,
                    issues=["Quality too low"],
                    suggestions=["Improve significantly"]
                )
                for p in proposals
            ]
            
            with patch.object(qa_agent, 'analyze', return_value=mock_validations):
                validations = qa_agent.validate_proposals(proposals, sample_transcript)
            
            approved = qa_agent.get_approved_proposals(proposals, validations)
            
            # Should handle all rejections gracefully
            assert len(approved) == 0
            assert all(not v.approved for v in validations)
