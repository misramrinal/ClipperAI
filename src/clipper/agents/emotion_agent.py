"""Emotion Detection Agent - Identifies emotional peaks and valleys"""

from typing import List

from clipper.agents.base import BaseAgent
from clipper.core.models import EmotionalMoment, Transcript


class EmotionDetectionAgent(BaseAgent[List[EmotionalMoment]]):
    """
    Agent specialized in detecting emotional moments in content.
    
    Identifies:
    - Emotional peaks (excitement, joy, surprise)
    - Emotional valleys (sadness, disappointment)
    - Humor and comedic moments
    - Dramatic moments
    - Moments with high virality potential
    """
    
    @property
    def agent_name(self) -> str:
        return "EmotionDetectionAgent"
    
    @property
    def temperature(self) -> float:
        return 0.6
    
    @property
    def max_tokens(self) -> int:
        return 2000
    
    @property
    def system_prompt(self) -> str:
        return """You are an Emotion Detection Expert specializing in identifying emotional moments in video content.

Your task is to analyze video transcripts and identify moments with strong emotional resonance that would make engaging short-form clips.

You must respond with valid JSON only - no additional text before or after the JSON.
Be precise with timestamps and scores.
Consider both positive emotions (excitement, joy, humor) and negative emotions (drama, controversy, tension)."""
    
    def build_prompt(self, transcript: Transcript) -> str:
        """Build prompt from transcript"""
        # Format transcript with timestamps
        transcript_text = "\n".join([
            f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {seg.text}"
            for seg in transcript.segments
        ])
        
        return f"""Analyze this transcript and identify moments with strong emotional content.

Transcript (Total duration: {transcript.duration:.1f}s):
{transcript_text}

Identify moments that contain:
1. Excitement or high energy
2. Humor or comedic content
3. Surprise or unexpected revelations
4. Drama or tension
5. Passionate or emphatic statements
6. Controversial or provocative content

For each moment, provide:
- timestamp_range: [start_time, end_time] in seconds (floats)
- emotion_type: One of ["excitement", "humor", "surprise", "drama", "passion", "controversy"]
- intensity: Emotional intensity from 0-10
- virality_potential: Potential to go viral from 0-10
- reasoning: Why this moment has emotional impact (1 sentence)

Output format (JSON only):
{{
  "emotional_moments": [
    {{
      "timestamp_range": [12.5, 25.3],
      "emotion_type": "humor",
      "intensity": 8.0,
      "virality_potential": 7.5,
      "reasoning": "Unexpected punchline creates comedic effect"
    }}
  ]
}}

Important:
- Only include moments with intensity >= 6.0 OR virality_potential >= 7.0
- Identify 2-8 moments depending on transcript length
- Ensure timestamp ranges are within [0, {transcript.duration:.1f}]
- Output valid JSON only"""
    
    def parse_response(self, response_text: str) -> List[EmotionalMoment]:
        """Parse JSON response into EmotionalMoment objects"""
        data = self._extract_json(response_text)
        moments = []
        
        for item in data.get("emotional_moments", []):
            # Convert timestamp_range list to tuple
            timestamp_range = tuple(item["timestamp_range"])
            
            moment = EmotionalMoment(
                timestamp_range=timestamp_range,
                emotion_type=item["emotion_type"],
                intensity=item["intensity"],
                virality_potential=item["virality_potential"],
                reasoning=item["reasoning"]
            )
            moments.append(moment)
        
        return moments
