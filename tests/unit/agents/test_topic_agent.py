"""Unit tests for TopicSegmentationAgent"""

import pytest
from unittest.mock import Mock, patch

from clipper.agents.topic_agent import TopicSegmentationAgent
from clipper.core.models import TopicSegment, Transcript, TranscriptSegment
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
def topic_agent(api_config):
    """Create TopicSegmentationAgent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            agent = TopicSegmentationAgent(api_config)
            return agent


@pytest.fixture
def sample_transcript():
    """Create sample transcript with multiple topics"""
    return Transcript(
        video_id="test789",
        language="en",
        duration=180.0,
        segments=[
            TranscriptSegment(
                id=0,
                start_time=0.0,
                end_time=30.0,
                text="Let's talk about the fundamentals of Python programming. Python is a versatile language.",
                words=[]
            ),
            TranscriptSegment(
                id=1,
                start_time=30.0,
                end_time=60.0,
                text="Variables and data types are the building blocks. You have integers, strings, and lists.",
                words=[]
            ),
            TranscriptSegment(
                id=2,
                start_time=60.0,
                end_time=90.0,
                text="Now moving on to functions. Functions help you organize your code into reusable blocks.",
                words=[]
            ),
            TranscriptSegment(
                id=3,
                start_time=90.0,
                end_time=120.0,
                text="Let me show you how to define a function. You use the def keyword followed by the name.",
                words=[]
            ),
        ]
    )


class TestTopicAgentProperties:
    """Test agent configuration and properties"""
    
    def test_agent_name(self, topic_agent):
        """Test agent name is correct"""
        assert topic_agent.agent_name == "TopicSegmentationAgent"
    
    def test_temperature(self, topic_agent):
        """Test temperature setting"""
        assert topic_agent.temperature == 0.4
    
    def test_max_tokens(self, topic_agent):
        """Test max tokens setting"""
        assert topic_agent.max_tokens == 2000
    
    def test_system_prompt(self, topic_agent):
        """Test system prompt is defined"""
        prompt = topic_agent.system_prompt
        assert "Topic Segmentation" in prompt
        assert "coherent" in prompt.lower()
        assert "JSON" in prompt


class TestPromptBuilding:
    """Test prompt construction"""
    
    def test_build_prompt_includes_transcript_text(self, topic_agent, sample_transcript):
        """Test prompt includes transcript content"""
        prompt = topic_agent.build_prompt(sample_transcript)
        
        assert "Python programming" in prompt
        assert "functions" in prompt or "Functions" in prompt
    
    def test_build_prompt_includes_timestamps(self, topic_agent, sample_transcript):
        """Test prompt includes timestamp information"""
        prompt = topic_agent.build_prompt(sample_transcript)
        
        assert "[0.0s - 30.0s]" in prompt
        assert "[60.0s - 90.0s]" in prompt
    
    def test_build_prompt_includes_segmentation_criteria(self, topic_agent, sample_transcript):
        """Test prompt includes segmentation instructions"""
        prompt = topic_agent.build_prompt(sample_transcript)
        
        criteria = ["coherent", "self-contained", "topic", "segment"]
        assert any(criterion in prompt.lower() for criterion in criteria)


class TestResponseParsing:
    """Test response parsing"""
    
    def test_parse_single_topic_segment(self, topic_agent):
        """Test parsing a single topic segment"""
        response_json = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 60.0,
                    "topic_summary": "Introduction to Python basics and data types",
                    "coherence_score": 8.5,
                    "is_self_contained": true
                }
            ]
        }"""
        
        segments = topic_agent.parse_response(response_json)
        
        assert len(segments) == 1
        assert isinstance(segments[0], TopicSegment)
        assert segments[0].start_time == 0.0
        assert segments[0].end_time == 60.0
        assert segments[0].coherence_score == 8.5
        assert segments[0].is_self_contained is True
    
    def test_parse_multiple_topic_segments(self, topic_agent):
        """Test parsing multiple topic segments"""
        response_json = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 60.0,
                    "topic_summary": "Python basics and data types",
                    "coherence_score": 8.5,
                    "is_self_contained": true
                },
                {
                    "start_time": 60.0,
                    "end_time": 120.0,
                    "topic_summary": "Functions and code organization",
                    "coherence_score": 9.0,
                    "is_self_contained": true
                }
            ]
        }"""
        
        segments = topic_agent.parse_response(response_json)
        
        assert len(segments) == 2
        assert segments[0].end_time == 60.0
        assert segments[1].start_time == 60.0
        assert segments[1].coherence_score == 9.0
    
    def test_parse_empty_segments_list(self, topic_agent):
        """Test parsing response with no segments"""
        response_json = '{"topic_segments": []}'
        
        segments = topic_agent.parse_response(response_json)
        
        assert len(segments) == 0
        assert isinstance(segments, list)


class TestSelfContainedFlag:
    """Test self-contained flag handling"""
    
    def test_parse_self_contained_true(self, topic_agent):
        """Test parsing self-contained segment"""
        response_json = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 45.0,
                    "topic_summary": "Complete explanation of a concept",
                    "coherence_score": 9.0,
                    "is_self_contained": true
                }
            ]
        }"""
        
        segments = topic_agent.parse_response(response_json)
        
        assert segments[0].is_self_contained is True
    
    def test_parse_self_contained_false(self, topic_agent):
        """Test parsing non-self-contained segment"""
        response_json = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 30.0,
                    "topic_summary": "Partial explanation requiring context",
                    "coherence_score": 6.5,
                    "is_self_contained": false
                }
            ]
        }"""
        
        segments = topic_agent.parse_response(response_json)
        
        assert segments[0].is_self_contained is False


class TestNonOverlappingSegments:
    """Test that segments don't overlap"""
    
    def test_parse_sequential_segments(self, topic_agent):
        """Test segments are sequential without overlap"""
        response_json = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 45.0,
                    "topic_summary": "First topic",
                    "coherence_score": 8.0,
                    "is_self_contained": true
                },
                {
                    "start_time": 45.0,
                    "end_time": 90.0,
                    "topic_summary": "Second topic",
                    "coherence_score": 8.5,
                    "is_self_contained": true
                }
            ]
        }"""
        
        segments = topic_agent.parse_response(response_json)
        
        # Check that segments are sequential
        assert segments[0].end_time == segments[1].start_time
        assert segments[0].start_time < segments[0].end_time
        assert segments[1].start_time < segments[1].end_time


class TestEndToEndAnalysis:
    """Test complete analysis workflow (mocked)"""
    
    def test_analyze_returns_topic_segments(self, topic_agent, sample_transcript):
        """Test analyze method returns TopicSegment list"""
        mock_response = Mock()
        mock_response.text = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 60.0,
                    "topic_summary": "Python fundamentals and data types",
                    "coherence_score": 8.5,
                    "is_self_contained": true
                },
                {
                    "start_time": 60.0,
                    "end_time": 120.0,
                    "topic_summary": "Functions and code organization",
                    "coherence_score": 9.0,
                    "is_self_contained": true
                }
            ]
        }"""
        
        topic_agent.model.generate_content = Mock(return_value=mock_response)
        
        segments = topic_agent.analyze(sample_transcript)
        
        assert isinstance(segments, list)
        assert len(segments) == 2
        assert all(isinstance(s, TopicSegment) for s in segments)
        assert segments[0].coherence_score >= 8.0
        
        # Verify the LLM was called
        topic_agent.model.generate_content.assert_called_once()
    
    def test_analyze_identifies_self_contained_segments(self, topic_agent, sample_transcript):
        """Test analyze prioritizes self-contained segments"""
        mock_response = Mock()
        mock_response.text = """{
            "topic_segments": [
                {
                    "start_time": 0.0,
                    "end_time": 60.0,
                    "topic_summary": "Complete Python basics tutorial",
                    "coherence_score": 9.5,
                    "is_self_contained": true
                }
            ]
        }"""
        
        topic_agent.model.generate_content = Mock(return_value=mock_response)
        
        segments = topic_agent.analyze(sample_transcript)
        
        # Should have self-contained segments
        self_contained = [s for s in segments if s.is_self_contained]
        assert len(self_contained) > 0
        assert all(s.coherence_score >= 6.0 for s in segments)
