"""Unit tests for BaseAgent"""

import pytest
from unittest.mock import Mock, patch
from typing import List

from clipper.agents.base import BaseAgent
from clipper.core.models import ContentMoment
from clipper.core.exceptions import AgentError
from clipper.config.manager import APIConfig


class TestAgent(BaseAgent[ContentMoment]):
    """Test implementation of BaseAgent for testing"""
    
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
    
    def build_prompt(self, input_data: str) -> str:
        return f"Analyze: {input_data}"
    
    def parse_response(self, response_text: str) -> ContentMoment:
        data = self._extract_json(response_text)
        # Convert list to tuple for timestamp_range
        data["timestamp_range"] = tuple(data["timestamp_range"])
        return ContentMoment(**data)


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
def test_agent(api_config):
    """Create test agent instance"""
    with patch('google.generativeai.configure'):
        with patch('google.generativeai.GenerativeModel'):
            agent = TestAgent(api_config)
            return agent


class TestBaseAgentInitialization:
    """Test BaseAgent initialization"""
    
    def test_agent_initializes_with_config(self, api_config):
        """Test agent initializes correctly with config"""
        with patch('google.generativeai.configure') as mock_configure:
            with patch('google.generativeai.GenerativeModel') as mock_model:
                agent = TestAgent(api_config)
                
                assert agent.agent_name == "TestAgent"
                assert agent.temperature == 0.5
                assert agent.max_tokens == 1000
                mock_configure.assert_called_once_with(api_key="test-key-12345")
    
    def test_agent_properties(self, test_agent):
        """Test agent properties are accessible"""
        assert test_agent.agent_name == "TestAgent"
        assert test_agent.temperature == 0.5
        assert test_agent.max_tokens == 1000
        assert "test agent" in test_agent.system_prompt.lower()


class TestJSONExtraction:
    """Test JSON extraction from various formats"""
    
    def test_extract_plain_json(self, test_agent):
        """Test extraction of plain JSON"""
        json_str = '{"key": "value", "number": 42}'
        result = test_agent._extract_json(json_str)
        
        assert result == {"key": "value", "number": 42}
    
    def test_extract_json_with_markdown(self, test_agent):
        """Test extraction of JSON wrapped in markdown"""
        md_json = '```json\n{"key": "value"}\n```'
        result = test_agent._extract_json(md_json)
        
        assert result == {"key": "value"}
    
    def test_extract_json_with_code_block(self, test_agent):
        """Test extraction of JSON in code block without language tag"""
        code_json = '```\n{"key": "value"}\n```'
        result = test_agent._extract_json(code_json)
        
        assert result == {"key": "value"}
    
    def test_extract_json_with_whitespace(self, test_agent):
        """Test extraction handles whitespace"""
        json_str = '\n\n  {"key": "value"}  \n\n'
        result = test_agent._extract_json(json_str)
        
        assert result == {"key": "value"}
    
    def test_extract_invalid_json_raises_error(self, test_agent):
        """Test invalid JSON raises JSONDecodeError"""
        invalid_json = '{"key": invalid}'
        
        with pytest.raises(Exception):  # json.JSONDecodeError
            test_agent._extract_json(invalid_json)


class TestPromptBuilding:
    """Test prompt building functionality"""
    
    def test_build_prompt_formats_input(self, test_agent):
        """Test prompt building includes input data"""
        prompt = test_agent.build_prompt("test input")
        
        assert "test input" in prompt
        assert "Analyze" in prompt


class TestAnalyzeMethod:
    """Test the main analyze method"""
    
    def test_analyze_calls_llm_and_parses_response(self, test_agent):
        """Test analyze method integrates all steps"""
        # Mock the model's response
        mock_response = Mock()
        mock_response.text = '''```json
{
    "timestamp_range": [0.0, 10.0],
    "summary": "Test moment",
    "importance_score": 8.0,
    "content_type": "insight",
    "reasoning": "Test reasoning"
}
```'''
        
        test_agent.model.generate_content = Mock(return_value=mock_response)
        
        result = test_agent.analyze("test input")
        
        assert isinstance(result, ContentMoment)
        assert result.timestamp_range == (0.0, 10.0)
        assert result.summary == "Test moment"
        assert result.importance_score == 8.0
    
    def test_analyze_raises_agent_error_on_invalid_json(self, test_agent):
        """Test analyze raises AgentError on invalid JSON"""
        mock_response = Mock()
        mock_response.text = 'invalid json'
        
        test_agent.model.generate_content = Mock(return_value=mock_response)
        
        with pytest.raises(AgentError) as exc_info:
            test_agent.analyze("test input")
        
        assert "TestAgent" in str(exc_info.value)
        assert "JSON" in str(exc_info.value)
    
    def test_analyze_raises_agent_error_on_llm_failure(self, test_agent):
        """Test analyze raises AgentError when LLM fails"""
        test_agent.model.generate_content = Mock(
            side_effect=Exception("API Error")
        )
        
        with pytest.raises(AgentError) as exc_info:
            test_agent.analyze("test input")
        
        assert "TestAgent" in str(exc_info.value)


class TestRetryLogic:
    """Test retry logic with backoff"""
    
    def test_analyze_retries_on_transient_failure(self, test_agent):
        """Test analyze retries on transient failures"""
        mock_response = Mock()
        mock_response.text = '''```json
{
    "timestamp_range": [0.0, 10.0],
    "summary": "Success after retry",
    "importance_score": 7.0,
    "content_type": "fact",
    "reasoning": "Test"
}
```'''
        
        # Fail twice, then succeed
        test_agent.model.generate_content = Mock(
            side_effect=[
                Exception("Temporary failure 1"),
                Exception("Temporary failure 2"),
                mock_response
            ]
        )
        
        result = test_agent.analyze("test input")
        
        # Should succeed after retries
        assert isinstance(result, ContentMoment)
        assert result.summary == "Success after retry"
        # Should have been called 3 times
        assert test_agent.model.generate_content.call_count == 3
    
    def test_analyze_fails_after_max_retries(self, test_agent):
        """Test analyze fails after maximum retries"""
        # Always fail
        test_agent.model.generate_content = Mock(
            side_effect=Exception("Permanent failure")
        )
        
        with pytest.raises(AgentError):
            test_agent.analyze("test input")
        
        # Should have tried multiple times
        assert test_agent.model.generate_content.call_count >= 3
