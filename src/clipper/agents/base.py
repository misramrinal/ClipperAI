"""Base agent class for all LLM-powered agents"""

from groq import Groq
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, TypeVar, Generic
from pydantic import BaseModel
import backoff

from clipper.core.exceptions import AgentError

T = TypeVar('T', bound=BaseModel)


class BaseAgent(ABC, Generic[T]):
    """
    Abstract base class for all LLM agents.
    
    All agents follow the same pattern:
    1. Receive input data
    2. Build prompt
    3. Call Groq API
    4. Parse JSON response
    5. Validate and return structured output
    """
    
    def __init__(self, config):
        """
        Initialize agent with configuration
        
        Args:
            config: APIConfig instance
        """
        self.config = config
        self.client = Groq(api_key=config.groq_api_key)
        self.model_name = config.groq_model
    
    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Name of the agent for logging and error messages"""
        pass
    
    @property
    @abstractmethod
    def temperature(self) -> float:
        """LLM temperature for this agent (0.0-1.0)"""
        pass
    
    @property
    @abstractmethod
    def max_tokens(self) -> int:
        """Maximum tokens for response"""
        pass
    
    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """System prompt that defines agent's role and behavior"""
        pass
    
    @abstractmethod
    def build_prompt(self, input_data: Any) -> str:
        """
        Build user prompt from input data
        
        Args:
            input_data: Agent-specific input data
            
        Returns:
            Formatted prompt string
        """
        pass
    
    @abstractmethod
    def parse_response(self, response_text: str) -> T:
        """
        Parse LLM response into structured output
        
        Args:
            response_text: Raw LLM response
            
        Returns:
            Validated structured output
        """
        pass
    
    @backoff.on_exception(
        backoff.expo,
        (Exception,),
        max_tries=3,
        max_time=60
    )
    def analyze(self, input_data: Any) -> T:
        """
        Main analysis method - calls LLM and returns structured output
        
        This method:
        1. Builds the prompt
        2. Calls Gemini API
        3. Parses response
        4. Returns validated output
        
        Includes automatic retry logic with exponential backoff.
        
        Args:
            input_data: Input data for this agent
            
        Returns:
            Structured output (agent-specific type)
            
        Raises:
            AgentError: If analysis fails after retries
        """
        try:
            # Build prompt
            user_prompt = self.build_prompt(input_data)
            
            # Call Groq API
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            
            # Parse response
            result = self.parse_response(response.choices[0].message.content)
            
            return result
            
        except json.JSONDecodeError as e:
            raise AgentError(f"{self.agent_name} returned invalid JSON: {e}")
        except Exception as e:
            raise AgentError(f"{self.agent_name} failed: {e}")
    
    def _extract_json(self, text: str) -> Dict:
        """
        Extract JSON from response text
        
        Handles various formats:
        - Plain JSON
        - Markdown code blocks (```json ... ```)
        - Code blocks without language tag (``` ... ```)
        - JSON embedded in text
        
        Args:
            text: Response text that may contain JSON
            
        Returns:
            Parsed JSON as dictionary
            
        Raises:
            json.JSONDecodeError: If JSON is invalid
        """
        import re
        
        text = text.strip()
        
        # Remove markdown code blocks if present
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        
        if text.endswith("```"):
            text = text[:-3]
        
        text = text.strip()
        
        # Try to parse as-is first
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON object in the text using regex
        # Look for content between first { and last }
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # If all else fails, raise the original error
        return json.loads(text)
