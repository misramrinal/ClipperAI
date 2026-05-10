"""Content Analysis Agent - Identifies high-value content moments"""

from typing import List

from clipper.agents.base import BaseAgent
from clipper.core.models import ContentMoment, Transcript


class ContentAnalysisAgent(BaseAgent[List[ContentMoment]]):
    """
    Agent specialized in identifying valuable content moments.
    
    Analyzes transcripts to find:
    - Key quotes and statements
    - Important facts and statistics
    - Novel or surprising information
    - Actionable advice and insights
    - Memorable analogies and explanations
    """
    
    @property
    def agent_name(self) -> str:
        return "ContentAnalysisAgent"
    
    @property
    def temperature(self) -> float:
        return 0.5
    
    @property
    def max_tokens(self) -> int:
        return 2000
    
    @property
    def system_prompt(self) -> str:
        return """You are a Content Analysis Expert specializing in identifying valuable moments in video content.

Your task is to analyze video transcripts and identify moments with high information value that would make compelling short-form clips.

You must respond with valid JSON only - no additional text before or after the JSON.
Be precise with timestamps and scores.
Use objective criteria to score importance."""
    
    def build_prompt(self, transcript: Transcript) -> str:
        """Build prompt from transcript"""
        # Format transcript with timestamps
        transcript_text = "\n".join([
            f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {seg.text}"
            for seg in transcript.segments
        ])
        
        return f"""Analyze this transcript and identify moments of high information value.

Transcript (Total duration: {transcript.duration:.1f}s):
{transcript_text}

Identify moments that contain:
1. Key quotes or statements worth highlighting
2. Important facts, statistics, or data
3. Novel or surprising information
4. Actionable advice or insights
5. Memorable analogies or explanations

For each moment, provide:
- timestamp_range: [start_time, end_time] in seconds (floats)
- summary: Brief summary of the content (1-2 sentences)
- importance_score: Score from 0-10 indicating value
- content_type: One of ["quote", "fact", "insight", "advice", "analogy"]
- reasoning: Why this moment is valuable (1 sentence)

Output format (JSON only):
{{
  "content_moments": [
    {{
      "timestamp_range": [45.2, 58.7],
      "summary": "Brief description of the content",
      "importance_score": 8.5,
      "content_type": "insight",
      "reasoning": "Explanation of why this is valuable"
    }}
  ]
}}

Important:
- Only include moments with importance_score >= 6.0
- Identify 3-10 moments depending on transcript length
- Ensure timestamp ranges are within [0, {transcript.duration:.1f}]
- Output valid JSON only"""
    
    def parse_response(self, response_text: str) -> List[ContentMoment]:
        """Parse JSON response into ContentMoment objects"""
        data = self._extract_json(response_text)
        moments = []
        
        for item in data.get("content_moments", []):
            # Convert timestamp_range list to tuple
            timestamp_range = tuple(item["timestamp_range"])
            
            moment = ContentMoment(
                timestamp_range=timestamp_range,
                summary=item["summary"],
                importance_score=item["importance_score"],
                content_type=item["content_type"],
                reasoning=item["reasoning"]
            )
            moments.append(moment)
        
        return moments
