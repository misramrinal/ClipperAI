"""Unit tests for ContentAnalysisAgent"""

import pytest
from unittest.mock import Mock, patch

from clipper.agents.content_agent import ContentAnalysisAgent
from clipper.core.models import ContentMoment, Transcript, TranscriptSegment, Word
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
def content_agent(api_config):
    """Create ContentAnalysisAgent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            agent = ContentAnalysisAgent(api_config)
            return agent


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
                    Word(text="to", start_time=0.5, end_time=0.6, confidence=0.98),
                    Word(text="this", start_time=0.6, end_time=0.8, confidence=0.96),
                    Word(text="tutorial", start_time=0.8, end_time=1.2, confidence=0.97),
                ]
            ),
            TranscriptSegment(
                id=1,
                start_time=5.0,
                end_time=12.0,
                text="The most important thing is to focus on one task at a time.",
                words=[
                    Word(text="The", start_time=5.0, end_time=5.2, confidence=0.96),
                    Word(text="most", start_time=5.2, end_time=5.5, confidence=0.97),
                ]
            ),
            TranscriptSegment(
                id=2,
                start_time=12.0,
                end_time=20.0,
                text="Studies show that multitasking reduces productivity by 40 percent.",
                words=[]
            ),
        ]
    )


class TestContentAgentProperties:
    """Test agent configuration and properties"""
    
    def test_agent_name(self, content_agent):
        """Test agent name is correct"""
        assert content_agent.agent_name == "ContentAnalysisAgent"
    
    def test_temperature(self, content_agent):
        """Test temperature setting"""
        assert content_agent.temperature == 0.5
    
    def test_max_tokens(self, content_agent):
        """Test max tokens setting"""
        assert content_agent.max_tokens == 2000
    
    def test_system_prompt(self, content_agent):
        """Test system prompt is defined"""
        prompt = content_agent.system_prompt
        assert "Content Analysis" in prompt
        assert "JSON" in prompt
        assert len(prompt) > 50


class TestPromptBuilding:
    """Test prompt construction"""
    
    def test_build_prompt_includes_transcript_text(self, content_agent, sample_transcript):
        """Test prompt includes transcript content"""
        prompt = content_agent.build_prompt(sample_transcript)
        
        assert "Welcome to this tutorial" in prompt
        assert "focus on one task" in prompt
        assert "multitasking reduces productivity" in prompt
    
    def test_build_prompt_includes_timestamps(self, content_agent, sample_transcript):
        """Test prompt includes timestamp information"""
        prompt = content_agent.build_prompt(sample_transcript)
        
        assert "[0.0s - 5.0s]" in prompt
        assert "[5.0s - 12.0s]" in prompt
        assert "[12.0s - 20.0s]" in prompt
    
    def test_build_prompt_includes_duration(self, content_agent, sample_transcript):
        """Test prompt includes total duration"""
        prompt = content_agent.build_prompt(sample_transcript)
        
        assert "120.0" in prompt
        assert "duration" in prompt.lower()
    
    def test_build_prompt_includes_instructions(self, content_agent, sample_transcript):
        """Test prompt includes analysis instructions"""
        prompt = content_agent.build_prompt(sample_transcript)
        
        assert "quote" in prompt.lower() or "fact" in prompt.lower()
        assert "importance_score" in prompt
        assert "content_type" in prompt


class TestResponseParsing:
    """Test response parsing"""
    
    def test_parse_single_moment(self, content_agent):
        """Test parsing a single content moment"""
        response_json = """{
            "content_moments": [
                {
                    "timestamp_range": [5.0, 12.0],
                    "summary": "Focus on single-tasking for better productivity",
                    "importance_score": 8.5,
                    "content_type": "advice",
                    "reasoning": "Core productivity principle with actionable guidance"
                }
            ]
        }"""
        
        moments = content_agent.parse_response(response_json)
        
        assert len(moments) == 1
        assert isinstance(moments[0], ContentMoment)
        assert moments[0].timestamp_range == (5.0, 12.0)
        assert moments[0].importance_score == 8.5
        assert moments[0].content_type == "advice"
    
    def test_parse_multiple_moments(self, content_agent):
        """Test parsing multiple content moments"""
        response_json = """{
            "content_moments": [
                {
                    "timestamp_range": [5.0, 12.0],
                    "summary": "Single-tasking advice",
                    "importance_score": 8.5,
                    "content_type": "advice",
                    "reasoning": "Actionable tip"
                },
                {
                    "timestamp_range": [12.0, 20.0],
                    "summary": "40% productivity loss statistic",
                    "importance_score": 9.0,
                    "content_type": "fact",
                    "reasoning": "Compelling data point"
                }
            ]
        }"""
        
        moments = content_agent.parse_response(response_json)
        
        assert len(moments) == 2
        assert all(isinstance(m, ContentMoment) for m in moments)
        assert moments[0].content_type == "advice"
        assert moments[1].content_type == "fact"
        assert moments[1].importance_score == 9.0
    
    def test_parse_empty_moments_list(self, content_agent):
        """Test parsing response with no moments"""
        response_json = '{"content_moments": []}'
        
        moments = content_agent.parse_response(response_json)
        
        assert len(moments) == 0
        assert isinstance(moments, list)
    
    def test_parse_response_with_markdown(self, content_agent):
        """Test parsing response wrapped in markdown"""
        response_json = """```json
{
    "content_moments": [
        {
            "timestamp_range": [5.0, 12.0],
            "summary": "Test moment",
            "importance_score": 7.5,
            "content_type": "insight",
            "reasoning": "Test"
        }
    ]
}
```"""
        
        moments = content_agent.parse_response(response_json)
        
        assert len(moments) == 1
        assert moments[0].importance_score == 7.5


class TestContentTypes:
    """Test different content types are handled correctly"""
    
    @pytest.mark.parametrize("content_type", [
        "quote", "fact", "insight", "advice", "analogy"
    ])
    def test_parse_different_content_types(self, content_agent, content_type):
        """Test parsing different content types"""
        response_json = f"""{{
            "content_moments": [
                {{
                    "timestamp_range": [5.0, 12.0],
                    "summary": "Test content",
                    "importance_score": 7.0,
                    "content_type": "{content_type}",
                    "reasoning": "Test reasoning"
                }}
            ]
        }}"""
        
        moments = content_agent.parse_response(response_json)
        
        assert len(moments) == 1
        assert moments[0].content_type == content_type


class TestEndToEndAnalysis:
    """Test complete analysis workflow (mocked)"""
    
    def test_analyze_returns_content_moments(self, content_agent, sample_transcript):
        """Test analyze method returns ContentMoment list"""
        mock_response = Mock()
        mock_response.text = """{
            "content_moments": [
                {
                    "timestamp_range": [12.0, 20.0],
                    "summary": "Multitasking reduces productivity by 40%",
                    "importance_score": 9.0,
                    "content_type": "fact",
                    "reasoning": "Strong statistical claim"
                }
            ]
        }"""
        
        content_agent.model.generate_content = Mock(return_value=mock_response)
        
        moments = content_agent.analyze(sample_transcript)
        
        assert isinstance(moments, list)
        assert len(moments) == 1
        assert isinstance(moments[0], ContentMoment)
        assert moments[0].importance_score == 9.0
        
        # Verify the LLM was called
        content_agent.model.generate_content.assert_called_once()
    
    def test_analyze_includes_system_and_user_prompt(self, content_agent, sample_transcript):
        """Test analyze combines system and user prompts"""
        mock_response = Mock()
        mock_response.text = '{"content_moments": []}'
        
        content_agent.model.generate_content = Mock(return_value=mock_response)
        
        content_agent.analyze(sample_transcript)
        
        # Get the prompt that was sent
        call_args = content_agent.model.generate_content.call_args
        full_prompt = call_args[0][0]
        
        # Should include system prompt
        assert "Content Analysis" in full_prompt
        # Should include transcript content
        assert "Welcome to this tutorial" in full_prompt or "productivity" in full_prompt
