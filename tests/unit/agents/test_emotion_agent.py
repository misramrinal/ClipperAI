"""Unit tests for EmotionDetectionAgent"""

import pytest
from unittest.mock import Mock, patch

from clipper.agents.emotion_agent import EmotionDetectionAgent
from clipper.core.models import EmotionalMoment, Transcript, TranscriptSegment, Word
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
def emotion_agent(api_config):
    """Create EmotionDetectionAgent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            agent = EmotionDetectionAgent(api_config)
            return agent


@pytest.fixture
def sample_transcript():
    """Create sample transcript with emotional content"""
    return Transcript(
        video_id="test456",
        language="en",
        duration=90.0,
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0.0,
                end_time=8.0,
                text="I'm so excited to share this with you! This is absolutely amazing!",
                words=[]
            ),
            TranscriptSegment(
                id=1,
                start_time=8.0,
                end_time=15.0,
                text="Wait until you hear what happened next. You won't believe it!",
                words=[]
            ),
            TranscriptSegment(
                id=2,
                start_time=15.0,
                end_time=25.0,
                text="That's hilarious! I couldn't stop laughing when this happened.",
                words=[]
            ),
        ]
    )


class TestEmotionAgentProperties:
    """Test agent configuration and properties"""
    
    def test_agent_name(self, emotion_agent):
        """Test agent name is correct"""
        assert emotion_agent.agent_name == "EmotionDetectionAgent"
    
    def test_temperature(self, emotion_agent):
        """Test temperature setting"""
        assert emotion_agent.temperature == 0.6
    
    def test_max_tokens(self, emotion_agent):
        """Test max tokens setting"""
        assert emotion_agent.max_tokens == 2000
    
    def test_system_prompt(self, emotion_agent):
        """Test system prompt is defined"""
        prompt = emotion_agent.system_prompt
        assert "Emotion" in prompt
        assert "JSON" in prompt
        assert len(prompt) > 50


class TestPromptBuilding:
    """Test prompt construction"""
    
    def test_build_prompt_includes_transcript_text(self, emotion_agent, sample_transcript):
        """Test prompt includes transcript content"""
        prompt = emotion_agent.build_prompt(sample_transcript)
        
        assert "excited" in prompt or "amazing" in prompt
        assert "hilarious" in prompt or "laughing" in prompt
    
    def test_build_prompt_includes_timestamps(self, emotion_agent, sample_transcript):
        """Test prompt includes timestamp information"""
        prompt = emotion_agent.build_prompt(sample_transcript)
        
        assert "[0.0s - 8.0s]" in prompt
        assert "[15.0s - 25.0s]" in prompt
    
    def test_build_prompt_includes_emotion_types(self, emotion_agent, sample_transcript):
        """Test prompt mentions emotion types to look for"""
        prompt = emotion_agent.build_prompt(sample_transcript)
        
        # Should mention types of emotions to detect
        emotion_keywords = ["excitement", "humor", "surprise", "drama", "passion"]
        assert any(keyword in prompt.lower() for keyword in emotion_keywords)


class TestResponseParsing:
    """Test response parsing"""
    
    def test_parse_single_emotional_moment(self, emotion_agent):
        """Test parsing a single emotional moment"""
        response_json = """{
            "emotional_moments": [
                {
                    "timestamp_range": [0.0, 8.0],
                    "emotion_type": "excitement",
                    "intensity": 8.5,
                    "virality_potential": 7.0,
                    "reasoning": "High energy and enthusiasm evident in language"
                }
            ]
        }"""
        
        moments = emotion_agent.parse_response(response_json)
        
        assert len(moments) == 1
        assert isinstance(moments[0], EmotionalMoment)
        assert moments[0].timestamp_range == (0.0, 8.0)
        assert moments[0].emotion_type == "excitement"
        assert moments[0].intensity == 8.5
        assert moments[0].virality_potential == 7.0
    
    def test_parse_multiple_emotional_moments(self, emotion_agent):
        """Test parsing multiple emotional moments"""
        response_json = """{
            "emotional_moments": [
                {
                    "timestamp_range": [0.0, 8.0],
                    "emotion_type": "excitement",
                    "intensity": 8.5,
                    "virality_potential": 7.0,
                    "reasoning": "High energy"
                },
                {
                    "timestamp_range": [15.0, 25.0],
                    "emotion_type": "humor",
                    "intensity": 9.0,
                    "virality_potential": 8.5,
                    "reasoning": "Comedic content with laughter"
                }
            ]
        }"""
        
        moments = emotion_agent.parse_response(response_json)
        
        assert len(moments) == 2
        assert moments[0].emotion_type == "excitement"
        assert moments[1].emotion_type == "humor"
        assert moments[1].virality_potential == 8.5
    
    def test_parse_empty_moments_list(self, emotion_agent):
        """Test parsing response with no emotional moments"""
        response_json = '{"emotional_moments": []}'
        
        moments = emotion_agent.parse_response(response_json)
        
        assert len(moments) == 0
        assert isinstance(moments, list)


class TestEmotionTypes:
    """Test different emotion types are handled correctly"""
    
    @pytest.mark.parametrize("emotion_type", [
        "excitement", "humor", "surprise", "drama", "passion", "controversy"
    ])
    def test_parse_different_emotion_types(self, emotion_agent, emotion_type):
        """Test parsing different emotion types"""
        response_json = f"""{{
            "emotional_moments": [
                {{
                    "timestamp_range": [5.0, 15.0],
                    "emotion_type": "{emotion_type}",
                    "intensity": 7.5,
                    "virality_potential": 8.0,
                    "reasoning": "Test reasoning"
                }}
            ]
        }}"""
        
        moments = emotion_agent.parse_response(response_json)
        
        assert len(moments) == 1
        assert moments[0].emotion_type == emotion_type


class TestScoreValidation:
    """Test score validation"""
    
    def test_parse_validates_intensity_range(self, emotion_agent):
        """Test intensity scores are in valid range"""
        response_json = """{
            "emotional_moments": [
                {
                    "timestamp_range": [0.0, 10.0],
                    "emotion_type": "excitement",
                    "intensity": 8.5,
                    "virality_potential": 7.0,
                    "reasoning": "Test"
                }
            ]
        }"""
        
        moments = emotion_agent.parse_response(response_json)
        
        assert 0 <= moments[0].intensity <= 10
        assert 0 <= moments[0].virality_potential <= 10


class TestEndToEndAnalysis:
    """Test complete analysis workflow (mocked)"""
    
    def test_analyze_returns_emotional_moments(self, emotion_agent, sample_transcript):
        """Test analyze method returns EmotionalMoment list"""
        mock_response = Mock()
        mock_response.text = """{
            "emotional_moments": [
                {
                    "timestamp_range": [15.0, 25.0],
                    "emotion_type": "humor",
                    "intensity": 9.0,
                    "virality_potential": 8.5,
                    "reasoning": "Clear comedic content with explicit laughter"
                }
            ]
        }"""
        
        emotion_agent.model.generate_content = Mock(return_value=mock_response)
        
        moments = emotion_agent.analyze(sample_transcript)
        
        assert isinstance(moments, list)
        assert len(moments) == 1
        assert isinstance(moments[0], EmotionalMoment)
        assert moments[0].emotion_type == "humor"
        assert moments[0].intensity == 9.0
        
        # Verify the LLM was called
        emotion_agent.model.generate_content.assert_called_once()
    
    def test_analyze_detects_high_virality_potential(self, emotion_agent, sample_transcript):
        """Test analyze identifies moments with high virality"""
        mock_response = Mock()
        mock_response.text = """{
            "emotional_moments": [
                {
                    "timestamp_range": [8.0, 15.0],
                    "emotion_type": "surprise",
                    "intensity": 7.5,
                    "virality_potential": 9.5,
                    "reasoning": "Unexpected twist creates shareability"
                }
            ]
        }"""
        
        emotion_agent.model.generate_content = Mock(return_value=mock_response)
        
        moments = emotion_agent.analyze(sample_transcript)
        
        assert moments[0].virality_potential >= 9.0
        assert moments[0].emotion_type == "surprise"
