"""Unit tests for EngagementHookAgent"""

import pytest
from unittest.mock import Mock, patch

from clipper.agents.engagement_agent import EngagementHookAgent
from clipper.core.models import EngagementHook, Transcript, TranscriptSegment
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
def engagement_agent(api_config):
    """Create EngagementHookAgent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            agent = EngagementHookAgent(api_config)
            return agent


@pytest.fixture
def sample_transcript():
    """Create sample transcript with engagement hooks"""
    return Transcript(
        video_id="test999",
        language="en",
        duration=120.0,
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0.0,
                end_time=10.0,
                text="What if I told you everything you know about marketing is wrong?",
                words=[]
            ),
            TranscriptSegment(
                id=1,
                start_time=10.0,
                end_time=20.0,
                text="Let me show you the secret strategy that changed everything.",
                words=[]
            ),
            TranscriptSegment(
                id=2,
                start_time=20.0,
                end_time=30.0,
                text="This is going to be controversial, but I have to say it.",
                words=[]
            ),
            TranscriptSegment(
                id=3,
                start_time=30.0,
                end_time=40.0,
                text="Have you ever wondered why most people fail at this?",
                words=[]
            ),
        ]
    )


class TestEngagementAgentProperties:
    """Test agent configuration and properties"""
    
    def test_agent_name(self, engagement_agent):
        """Test agent name is correct"""
        assert engagement_agent.agent_name == "EngagementHookAgent"
    
    def test_temperature(self, engagement_agent):
        """Test temperature setting"""
        assert engagement_agent.temperature == 0.6
    
    def test_max_tokens(self, engagement_agent):
        """Test max tokens setting"""
        assert engagement_agent.max_tokens == 2000
    
    def test_system_prompt(self, engagement_agent):
        """Test system prompt is defined"""
        prompt = engagement_agent.system_prompt
        assert "Engagement" in prompt
        assert "JSON" in prompt
        assert len(prompt) > 50


class TestPromptBuilding:
    """Test prompt construction"""
    
    def test_build_prompt_includes_transcript_text(self, engagement_agent, sample_transcript):
        """Test prompt includes transcript content"""
        prompt = engagement_agent.build_prompt(sample_transcript)
        
        assert "marketing is wrong" in prompt or "What if I told you" in prompt
        assert "controversial" in prompt
    
    def test_build_prompt_includes_timestamps(self, engagement_agent, sample_transcript):
        """Test prompt includes timestamp information"""
        prompt = engagement_agent.build_prompt(sample_transcript)
        
        assert "[0.0s - 10.0s]" in prompt
        assert "[30.0s - 40.0s]" in prompt
    
    def test_build_prompt_includes_hook_types(self, engagement_agent, sample_transcript):
        """Test prompt mentions different hook types"""
        prompt = engagement_agent.build_prompt(sample_transcript)
        
        hook_types = ["question", "cliffhanger", "controversy", "pattern_interrupt"]
        assert any(hook_type in prompt.lower() for hook_type in hook_types)


class TestResponseParsing:
    """Test response parsing"""
    
    def test_parse_single_engagement_hook(self, engagement_agent):
        """Test parsing a single engagement hook"""
        response_json = """{
            "engagement_hooks": [
                {
                    "timestamp": 5.0,
                    "hook_type": "question",
                    "engagement_potential": 8.5,
                    "expected_behavior": "comments and discussion",
                    "hook_text": "What if I told you everything you know is wrong?"
                }
            ]
        }"""
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert len(hooks) == 1
        assert isinstance(hooks[0], EngagementHook)
        assert hooks[0].timestamp == 5.0
        assert hooks[0].hook_type == "question"
        assert hooks[0].engagement_potential == 8.5
        assert "comments" in hooks[0].expected_behavior
    
    def test_parse_multiple_engagement_hooks(self, engagement_agent):
        """Test parsing multiple engagement hooks"""
        response_json = """{
            "engagement_hooks": [
                {
                    "timestamp": 5.0,
                    "hook_type": "question",
                    "engagement_potential": 8.5,
                    "expected_behavior": "comments",
                    "hook_text": "What if I told you this?"
                },
                {
                    "timestamp": 25.0,
                    "hook_type": "controversy",
                    "engagement_potential": 9.0,
                    "expected_behavior": "shares and debates",
                    "hook_text": "This is going to be controversial"
                }
            ]
        }"""
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert len(hooks) == 2
        assert hooks[0].hook_type == "question"
        assert hooks[1].hook_type == "controversy"
        assert hooks[1].engagement_potential == 9.0
    
    def test_parse_empty_hooks_list(self, engagement_agent):
        """Test parsing response with no hooks"""
        response_json = '{"engagement_hooks": []}'
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert len(hooks) == 0
        assert isinstance(hooks, list)


class TestHookTypes:
    """Test different hook types are handled correctly"""
    
    @pytest.mark.parametrize("hook_type", [
        "question", "cliffhanger", "controversy", "pattern_interrupt",
        "relatable", "call_to_action", "bold_claim"
    ])
    def test_parse_different_hook_types(self, engagement_agent, hook_type):
        """Test parsing different hook types"""
        response_json = f"""{{
            "engagement_hooks": [
                {{
                    "timestamp": 15.0,
                    "hook_type": "{hook_type}",
                    "engagement_potential": 7.5,
                    "expected_behavior": "engagement",
                    "hook_text": "Test hook text"
                }}
            ]
        }}"""
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert len(hooks) == 1
        assert hooks[0].hook_type == hook_type


class TestHookTextValidation:
    """Test hook text is properly extracted"""
    
    def test_parse_preserves_hook_text(self, engagement_agent):
        """Test hook text is preserved exactly"""
        expected_text = "What if I told you everything you know about marketing is wrong?"
        
        response_json = f"""{{
            "engagement_hooks": [
                {{
                    "timestamp": 5.0,
                    "hook_type": "question",
                    "engagement_potential": 8.5,
                    "expected_behavior": "comments",
                    "hook_text": "{expected_text}"
                }}
            ]
        }}"""
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert hooks[0].hook_text == expected_text


class TestEngagementPotentialScoring:
    """Test engagement potential scoring"""
    
    def test_parse_high_engagement_potential(self, engagement_agent):
        """Test parsing hooks with high engagement potential"""
        response_json = """{
            "engagement_hooks": [
                {
                    "timestamp": 5.0,
                    "hook_type": "controversy",
                    "engagement_potential": 9.5,
                    "expected_behavior": "viral shares",
                    "hook_text": "Bold controversial statement"
                }
            ]
        }"""
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert hooks[0].engagement_potential >= 9.0
    
    def test_parse_validates_engagement_score_range(self, engagement_agent):
        """Test engagement potential is in valid range"""
        response_json = """{
            "engagement_hooks": [
                {
                    "timestamp": 5.0,
                    "hook_type": "question",
                    "engagement_potential": 7.5,
                    "expected_behavior": "comments",
                    "hook_text": "Test"
                }
            ]
        }"""
        
        hooks = engagement_agent.parse_response(response_json)
        
        assert 0 <= hooks[0].engagement_potential <= 10


class TestEndToEndAnalysis:
    """Test complete analysis workflow (mocked)"""
    
    def test_analyze_returns_engagement_hooks(self, engagement_agent, sample_transcript):
        """Test analyze method returns EngagementHook list"""
        mock_response = Mock()
        mock_response.text = """{
            "engagement_hooks": [
                {
                    "timestamp": 5.0,
                    "hook_type": "question",
                    "engagement_potential": 8.5,
                    "expected_behavior": "comments and discussion",
                    "hook_text": "What if I told you everything you know about marketing is wrong?"
                },
                {
                    "timestamp": 35.0,
                    "hook_type": "question",
                    "engagement_potential": 7.5,
                    "expected_behavior": "self-reflection",
                    "hook_text": "Have you ever wondered why most people fail at this?"
                }
            ]
        }"""
        
        engagement_agent.model.generate_content = Mock(return_value=mock_response)
        
        hooks = engagement_agent.analyze(sample_transcript)
        
        assert isinstance(hooks, list)
        assert len(hooks) == 2
        assert all(isinstance(h, EngagementHook) for h in hooks)
        assert hooks[0].hook_type == "question"
        
        # Verify the LLM was called
        engagement_agent.model.generate_content.assert_called_once()
    
    def test_analyze_identifies_questions(self, engagement_agent, sample_transcript):
        """Test analyze identifies question hooks"""
        mock_response = Mock()
        mock_response.text = """{
            "engagement_hooks": [
                {
                    "timestamp": 35.0,
                    "hook_type": "question",
                    "engagement_potential": 8.0,
                    "expected_behavior": "comments answering the question",
                    "hook_text": "Have you ever wondered why most people fail at this?"
                }
            ]
        }"""
        
        engagement_agent.model.generate_content = Mock(return_value=mock_response)
        
        hooks = engagement_agent.analyze(sample_transcript)
        
        questions = [h for h in hooks if h.hook_type == "question"]
        assert len(questions) > 0
        assert "?" in questions[0].hook_text
    
    def test_analyze_identifies_controversy(self, engagement_agent, sample_transcript):
        """Test analyze identifies controversial moments"""
        mock_response = Mock()
        mock_response.text = """{
            "engagement_hooks": [
                {
                    "timestamp": 25.0,
                    "hook_type": "controversy",
                    "engagement_potential": 9.0,
                    "expected_behavior": "polarizing comments and shares",
                    "hook_text": "This is going to be controversial, but I have to say it."
                }
            ]
        }"""
        
        engagement_agent.model.generate_content = Mock(return_value=mock_response)
        
        hooks = engagement_agent.analyze(sample_transcript)
        
        controversial = [h for h in hooks if h.hook_type == "controversy"]
        assert len(controversial) > 0
        assert controversial[0].engagement_potential >= 8.0
