"""Engagement Hook Agent - Identifies moments that drive engagement"""

from typing import List

from clipper.agents.base import BaseAgent
from clipper.core.models import EngagementHook, Transcript


class EngagementHookAgent(BaseAgent[List[EngagementHook]]):
    """
    Agent specialized in identifying engagement triggers.
    
    Identifies:
    - Questions that prompt responses
    - Cliffhangers and open loops
    - Controversial statements
    - Pattern interrupts
    - Call-to-action moments
    - Relatable scenarios
    """
    
    @property
    def agent_name(self) -> str:
        return "EngagementHookAgent"
    
    @property
    def temperature(self) -> float:
        return 0.6
    
    @property
    def max_tokens(self) -> int:
        return 2000
    
    @property
    def system_prompt(self) -> str:
        return """You are an Engagement Analysis Expert specializing in identifying moments that drive audience engagement.

Your task is to analyze video transcripts and identify specific moments that trigger engagement behaviors like comments, shares, and watches.

You must respond with valid JSON only - no additional text before or after the JSON.
Be precise with timestamps and focus on moments that provoke audience response.
Consider what makes people stop scrolling and engage."""
    
    def build_prompt(self, transcript: Transcript) -> str:
        """Build prompt from transcript"""
        # Format transcript with timestamps
        transcript_text = "\n".join([
            f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {seg.text}"
            for seg in transcript.segments
        ])
        
        return f"""Analyze this transcript and identify moments that drive audience engagement.

Transcript (Total duration: {transcript.duration:.1f}s):
{transcript_text}

Identify moments that contain:
1. Direct questions to the audience
2. Cliffhangers or open loops
3. Controversial or polarizing statements
4. Pattern interrupts (unexpected twists)
5. Relatable scenarios or experiences
6. Calls to action
7. Bold claims or predictions

For each hook, provide:
- timestamp: Exact moment of the hook in seconds (float)
- hook_type: One of ["question", "cliffhanger", "controversy", "pattern_interrupt", "relatable", "call_to_action", "bold_claim"]
- engagement_potential: Likelihood to drive engagement (0-10)
- expected_behavior: What audience response this triggers (e.g., "comments", "shares", "watch_time")
- hook_text: The actual text of the hook (exact quote)

Output format (JSON only):
{{
  "engagement_hooks": [
    {{
      "timestamp": 15.2,
      "hook_type": "question",
      "engagement_potential": 8.5,
      "expected_behavior": "comments and discussion",
      "hook_text": "But what if I told you that's completely wrong?"
    }}
  ]
}}

Important:
- Only include hooks with engagement_potential >= 6.0
- Identify 2-8 hooks depending on transcript length
- Ensure timestamps are within [0, {transcript.duration:.1f}]
- hook_text must be an exact quote from the transcript
- Output valid JSON only"""
    
    def parse_response(self, response_text: str) -> List[EngagementHook]:
        """Parse JSON response into EngagementHook objects"""
        data = self._extract_json(response_text)
        hooks = []
        
        for item in data.get("engagement_hooks", []):
            hook = EngagementHook(
                timestamp=item["timestamp"],
                hook_type=item["hook_type"],
                engagement_potential=item["engagement_potential"],
                expected_behavior=item["expected_behavior"],
                hook_text=item["hook_text"]
            )
            hooks.append(hook)
        
        return hooks
