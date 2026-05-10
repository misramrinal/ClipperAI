"""Clip Proposal Agent - Generates and scores clip candidates"""

from typing import List, Dict, Any
import uuid

from clipper.agents.base import BaseAgent
from clipper.core.models import ClipProposal, ClipScores, AnalysisResult


class ClipProposalAgent(BaseAgent[List[ClipProposal]]):
    """
    Agent specialized in generating specific clip proposals.
    
    Takes aggregated analysis from all agents and:
    1. Identifies promising clip candidates
    2. Calculates multi-dimensional scores
    3. Ranks clips by quality
    4. Returns top N proposals
    """
    
    def __init__(self, config, min_duration: float = 15.0, max_duration: float = 90.0):
        """
        Initialize proposal agent
        
        Args:
            config: APIConfig instance
            min_duration: Minimum clip duration in seconds (default: 15s)
            max_duration: Maximum clip duration in seconds (default: 90s)
        """
        super().__init__(config)
        self.min_duration = min_duration
        self.max_duration = max_duration
    
    @property
    def agent_name(self) -> str:
        return "ClipProposalAgent"
    
    @property
    def temperature(self) -> float:
        return 0.7  # Higher temperature for more creative proposals
    
    @property
    def max_tokens(self) -> int:
        return 3000  # Larger output for multiple proposals
    
    @property
    def system_prompt(self) -> str:
        return f"""You are a Clip Proposal Expert specializing in creating compelling short-form video clips.

Your task is to analyze comprehensive video analysis data and propose specific clip candidates.

You must respond with valid JSON only - no additional text before or after the JSON.
Be precise with timestamps, ensure clips are between {self.min_duration}s and {self.max_duration}s.
Consider virality, engagement, and completeness when scoring."""
    
    def build_prompt(self, analysis: AnalysisResult, count: int = 5) -> str:
        """
        Build prompt from analysis result
        
        Args:
            analysis: Complete analysis from all agents
            count: Number of proposals to generate
        """
        # Format content moments
        content_text = "\n".join([
            f"  - [{m.timestamp_range[0]:.1f}s-{m.timestamp_range[1]:.1f}s] "
            f"{m.content_type}: {m.summary} (importance: {m.importance_score}/10)"
            for m in analysis.content_moments
        ])
        
        # Format emotional moments
        emotion_text = "\n".join([
            f"  - [{m.timestamp_range[0]:.1f}s-{m.timestamp_range[1]:.1f}s] "
            f"{m.emotion_type}: {m.reasoning} (intensity: {m.intensity}/10, "
            f"virality: {m.virality_potential}/10)"
            for m in analysis.emotional_moments
        ])
        
        # Format topic segments
        topic_text = "\n".join([
            f"  - [{t.start_time:.1f}s-{t.end_time:.1f}s] {t.topic_summary} "
            f"(coherence: {t.coherence_score}/10, self-contained: {t.is_self_contained})"
            for t in analysis.topic_segments
        ])
        
        # Format engagement hooks
        engagement_text = "\n".join([
            f"  - [{h.timestamp:.1f}s] {h.hook_type}: \"{h.hook_text}\" "
            f"(potential: {h.engagement_potential}/10)"
            for h in analysis.engagement_hooks
        ])
        
        return f"""Analyze this comprehensive video analysis and propose {count} high-quality clip candidates.

Video Duration: {analysis.transcript.duration:.1f}s
Clip Duration Constraints: {self.min_duration}s - {self.max_duration}s

Content Moments (high-value information):
{content_text or "  None identified"}

Emotional Moments (peaks and valleys):
{emotion_text or "  None identified"}

Topic Segments (coherent sections):
{topic_text or "  None identified"}

Engagement Hooks (triggers):
{engagement_text or "  None identified"}

Generate {count} clip proposals that:
1. Are between {self.min_duration}s and {self.max_duration}s
2. Combine multiple types of moments (content + emotion + engagement)
3. Are self-contained and make sense without context
4. Have strong virality and engagement potential
5. Start and end at natural boundaries

For each proposal, provide:
- start_time: float (seconds)
- end_time: float (seconds)
- title: Compelling title (5-10 words)
- description: What makes this clip special (1-2 sentences)
- reasoning: Why this clip will perform well (1-2 sentences)
- scores: Multi-dimensional scoring
  - virality_score: 0-100 (shareability, wow factor)
  - completeness_score: 0-100 (self-contained, clear message)
  - engagement_score: 0-100 (hooks, retention)
  - content_density_score: 0-100 (information per second)
  - trend_alignment_score: 0-100 (fits current trends)
  - audio_quality_score: 0-100 (based on transcript quality)
- key_moments: List of important moments in this clip
  - Each moment: {{"timestamp": float, "type": str, "description": str}}

Output format (JSON only):
{{
  "proposals": [
    {{
      "start_time": 45.2,
      "end_time": 73.5,
      "title": "Compelling Clip Title",
      "description": "What makes this clip special",
      "reasoning": "Why this will perform well",
      "scores": {{
        "virality_score": 85.0,
        "completeness_score": 90.0,
        "engagement_score": 88.0,
        "content_density_score": 75.0,
        "trend_alignment_score": 80.0,
        "audio_quality_score": 95.0
      }},
      "key_moments": [
        {{"timestamp": 48.5, "type": "content", "description": "Key insight"}},
        {{"timestamp": 55.2, "type": "emotion", "description": "Excitement peak"}},
        {{"timestamp": 67.8, "type": "engagement", "description": "Direct question"}}
      ]
    }}
  ]
}}

Important:
- Rank proposals by overall quality (best first)
- Ensure no overlapping proposals
- All timestamps must be within [0, {analysis.transcript.duration:.1f}]
- Each clip duration must be {self.min_duration}s - {self.max_duration}s
- Output valid JSON only"""
    
    def parse_response(self, response_text: str) -> List[ClipProposal]:
        """Parse JSON response into ClipProposal objects"""
        data = self._extract_json(response_text)
        proposals = []
        
        for item in data.get("proposals", []):
            # Calculate duration
            duration = item["end_time"] - item["start_time"]
            
            # Create scores object
            scores = ClipScores(**item["scores"])
            
            # Create proposal with generated clip_id
            proposal = ClipProposal(
                clip_id=str(uuid.uuid4()),
                start_time=item["start_time"],
                end_time=item["end_time"],
                duration=duration,
                title=item["title"],
                description=item["description"],
                reasoning=item["reasoning"],
                scores=scores,
                key_moments=item.get("key_moments", [])
            )
            proposals.append(proposal)
        
        return proposals
    
    def generate_proposals(
        self,
        analysis: AnalysisResult,
        count: int = 5,
        platform: str = "instagram"
    ) -> List[ClipProposal]:
        """
        Generate clip proposals from analysis
        
        Args:
            analysis: Complete analysis result
            count: Number of proposals to generate
            platform: Target platform (affects duration constraints)
            
        Returns:
            List of ClipProposal objects, ranked by quality
        """
        # Adjust duration constraints based on platform
        platform_constraints = {
            "instagram": (15, 90),
            "tiktok": (15, 180),
            "youtube": (30, 60),
        }
        
        if platform.lower() in platform_constraints:
            self.min_duration, self.max_duration = platform_constraints[platform.lower()]
        
        # Generate proposals using LLM
        return self.analyze({"analysis": analysis, "count": count})
    
    def build_prompt(self, input_data: Any) -> str:
        """Override to handle dict input"""
        if isinstance(input_data, dict):
            analysis = input_data["analysis"]
            count = input_data.get("count", 5)
        else:
            analysis = input_data
            count = 5
        
        return self._build_prompt_impl(analysis, count)
    
    def _build_prompt_impl(self, analysis: AnalysisResult, count: int) -> str:
        """Actual implementation of build_prompt"""
        # Format content moments
        content_text = "\n".join([
            f"  - [{m.timestamp_range[0]:.1f}s-{m.timestamp_range[1]:.1f}s] "
            f"{m.content_type}: {m.summary} (importance: {m.importance_score}/10)"
            for m in analysis.content_moments
        ])
        
        # Format emotional moments
        emotion_text = "\n".join([
            f"  - [{m.timestamp_range[0]:.1f}s-{m.timestamp_range[1]:.1f}s] "
            f"{m.emotion_type}: {m.reasoning} (intensity: {m.intensity}/10, "
            f"virality: {m.virality_potential}/10)"
            for m in analysis.emotional_moments
        ])
        
        # Format topic segments
        topic_text = "\n".join([
            f"  - [{t.start_time:.1f}s-{t.end_time:.1f}s] {t.topic_summary} "
            f"(coherence: {t.coherence_score}/10, self-contained: {t.is_self_contained})"
            for t in analysis.topic_segments
        ])
        
        # Format engagement hooks
        engagement_text = "\n".join([
            f"  - [{h.timestamp:.1f}s] {h.hook_type}: \"{h.hook_text}\" "
            f"(potential: {h.engagement_potential}/10)"
            for h in analysis.engagement_hooks
        ])
        
        return f"""Analyze this comprehensive video analysis and propose {count} high-quality clip candidates.

Video Duration: {analysis.transcript.duration:.1f}s
Clip Duration Constraints: {self.min_duration}s - {self.max_duration}s

Content Moments (high-value information):
{content_text or "  None identified"}

Emotional Moments (peaks and valleys):
{emotion_text or "  None identified"}

Topic Segments (coherent sections):
{topic_text or "  None identified"}

Engagement Hooks (triggers):
{engagement_text or "  None identified"}

Generate {count} clip proposals that:
1. Are between {self.min_duration}s and {self.max_duration}s
2. Combine multiple types of moments (content + emotion + engagement)
3. Are self-contained and make sense without context
4. Have strong virality and engagement potential
5. Start and end at natural boundaries

For each proposal, provide:
- start_time: float (seconds)
- end_time: float (seconds)
- title: Compelling title (5-10 words)
- description: What makes this clip special (1-2 sentences)
- reasoning: Why this clip will perform well (1-2 sentences)
- scores: Multi-dimensional scoring
  - virality_score: 0-100 (shareability, wow factor)
  - completeness_score: 0-100 (self-contained, clear message)
  - engagement_score: 0-100 (hooks, retention)
  - content_density_score: 0-100 (information per second)
  - trend_alignment_score: 0-100 (fits current trends)
  - audio_quality_score: 0-100 (based on transcript quality)
- key_moments: List of important moments in this clip
  - Each moment: {{"timestamp": float, "type": str, "description": str}}

Output format (JSON only):
{{
  "proposals": [
    {{
      "start_time": 45.2,
      "end_time": 73.5,
      "title": "Compelling Clip Title",
      "description": "What makes this clip special",
      "reasoning": "Why this will perform well",
      "scores": {{
        "virality_score": 85.0,
        "completeness_score": 90.0,
        "engagement_score": 88.0,
        "content_density_score": 75.0,
        "trend_alignment_score": 80.0,
        "audio_quality_score": 95.0
      }},
      "key_moments": [
        {{"timestamp": 48.5, "type": "content", "description": "Key insight"}},
        {{"timestamp": 55.2, "type": "emotion", "description": "Excitement peak"}},
        {{"timestamp": 67.8, "type": "engagement", "description": "Direct question"}}
      ]
    }}
  ]
}}

Important:
- Rank proposals by overall quality (best first)
- Ensure no overlapping proposals
- All timestamps must be within [0, {analysis.transcript.duration:.1f}]
- Each clip duration must be {self.min_duration}s - {self.max_duration}s
- Output valid JSON only"""
