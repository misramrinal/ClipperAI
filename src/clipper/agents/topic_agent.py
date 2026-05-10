"""Topic Segmentation Agent - Identifies coherent topic boundaries"""

from typing import List

from clipper.agents.base import BaseAgent
from clipper.core.models import TopicSegment, Transcript


class TopicSegmentationAgent(BaseAgent[List[TopicSegment]]):
    """
    Agent specialized in dividing transcripts into coherent topic segments.
    
    Identifies:
    - Topic boundaries and transitions
    - Self-contained segments
    - Coherent narratives
    - Complete thoughts or ideas
    """
    
    @property
    def agent_name(self) -> str:
        return "TopicSegmentationAgent"
    
    @property
    def temperature(self) -> float:
        return 0.4
    
    @property
    def max_tokens(self) -> int:
        return 2000
    
    @property
    def system_prompt(self) -> str:
        return """You are a Topic Segmentation Expert specializing in identifying coherent topic boundaries in video content.

Your task is to analyze video transcripts and divide them into logical topic segments that could stand alone as independent clips.

You must respond with valid JSON only - no additional text before or after the JSON.
Be precise with timestamps and ensure segments are meaningful and complete.
Focus on natural topic transitions and self-contained narratives."""
    
    def build_prompt(self, transcript: Transcript) -> str:
        """Build prompt from transcript"""
        # Format transcript with timestamps
        transcript_text = "\n".join([
            f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {seg.text}"
            for seg in transcript.segments
        ])
        
        return f"""Analyze this transcript and divide it into coherent topic segments.

Transcript (Total duration: {transcript.duration:.1f}s):
{transcript_text}

Identify segments that:
1. Cover a single coherent topic or theme
2. Have clear beginning and ending points
3. Are self-contained (can be understood without prior context)
4. Represent complete thoughts or narratives
5. Have natural transitions at boundaries

For each segment, provide:
- start_time: Segment start in seconds (float)
- end_time: Segment end in seconds (float)
- topic_summary: Brief description of the topic (1 sentence)
- coherence_score: How well the segment holds together (0-10)
- is_self_contained: Whether the segment makes sense on its own (true/false)

Output format (JSON only):
{{
  "topic_segments": [
    {{
      "start_time": 0.0,
      "end_time": 45.5,
      "topic_summary": "Introduction to the main concept",
      "coherence_score": 8.5,
      "is_self_contained": true
    }}
  ]
}}

Important:
- Segments should be 15-90 seconds long when possible
- Only include segments with coherence_score >= 6.0
- Segments should not overlap
- Identify 3-10 segments depending on transcript length
- Prioritize self-contained segments (is_self_contained: true)
- Ensure all times are within [0, {transcript.duration:.1f}]
- Output valid JSON only"""
    
    def parse_response(self, response_text: str) -> List[TopicSegment]:
        """Parse JSON response into TopicSegment objects"""
        data = self._extract_json(response_text)
        segments = []
        
        for item in data.get("topic_segments", []):
            segment = TopicSegment(
                start_time=item["start_time"],
                end_time=item["end_time"],
                topic_summary=item["topic_summary"],
                coherence_score=item["coherence_score"],
                is_self_contained=item["is_self_contained"]
            )
            segments.append(segment)
        
        return segments
