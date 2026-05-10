"""Quality Assurance Agent - Validates proposed clips"""

from typing import List, Dict, Any

from clipper.agents.base import BaseAgent
from clipper.core.models import ValidationResult, ClipProposal, Transcript


class QualityAssuranceAgent(BaseAgent[List[ValidationResult]]):
    """
    Agent specialized in validating clip proposals.
    
    Evaluates each proposal for:
    1. Completeness (self-contained message)
    2. Context independence (makes sense standalone)
    3. Engagement potential
    4. Technical compliance (duration, quality)
    
    Returns approval decision and suggestions for improvement.
    """
    
    def __init__(self, config, approval_threshold: float = 70.0):
        """
        Initialize QA agent
        
        Args:
            config: APIConfig instance
            approval_threshold: Minimum overall score for approval (default: 70.0)
        """
        super().__init__(config)
        self.approval_threshold = approval_threshold
    
    @property
    def agent_name(self) -> str:
        return "QualityAssuranceAgent"
    
    @property
    def temperature(self) -> float:
        return 0.3  # Lower temperature for consistent evaluation
    
    @property
    def max_tokens(self) -> int:
        return 2500
    
    @property
    def system_prompt(self) -> str:
        return f"""You are a Quality Assurance Expert specializing in evaluating short-form video clips.

Your task is to critically evaluate clip proposals and ensure they meet quality standards.

You must respond with valid JSON only - no additional text before or after the JSON.
Be objective and thorough in your evaluation.
A clip must score at least {self.approval_threshold}/100 overall to be approved."""
    
    def build_prompt(self, input_data: Any) -> str:
        """Build prompt from proposals and transcript"""
        if isinstance(input_data, dict):
            proposals = input_data["proposals"]
            transcript = input_data["transcript"]
        else:
            # Fallback for tuple
            proposals, transcript = input_data
        
        # Format proposals
        proposals_text = []
        for i, proposal in enumerate(proposals, 1):
            proposals_text.append(f"""
Proposal {i}:
  ID: {proposal.clip_id}
  Time: {proposal.start_time:.1f}s - {proposal.end_time:.1f}s (Duration: {proposal.duration:.1f}s)
  Title: {proposal.title}
  Description: {proposal.description}
  Reasoning: {proposal.reasoning}
  Scores:
    - Virality: {proposal.scores.virality_score}/100
    - Completeness: {proposal.scores.completeness_score}/100
    - Engagement: {proposal.scores.engagement_score}/100
    - Content Density: {proposal.scores.content_density_score}/100
    - Trend Alignment: {proposal.scores.trend_alignment_score}/100
    - Audio Quality: {proposal.scores.audio_quality_score}/100
  Key Moments: {len(proposal.key_moments)} identified
""")
        
        # Get transcript excerpt for context
        transcript_text = "\n".join([
            f"[{seg.start_time:.1f}s - {seg.end_time:.1f}s] {seg.text}"
            for seg in transcript.segments
        ])
        
        return f"""Evaluate these clip proposals for quality and approval.

Video Duration: {transcript.duration:.1f}s

Transcript (for context):
{transcript_text}

Clip Proposals to Evaluate:
{''.join(proposals_text)}

For each proposal, evaluate:

1. Completeness Score (0-100):
   - Does the clip tell a complete story?
   - Are there loose ends or unfinished thoughts?
   - Does it have a clear beginning, middle, and end?

2. Context Independence Score (0-100):
   - Can viewers understand this without prior context?
   - Does it rely on earlier content not in the clip?
   - Would it make sense as a standalone video?

3. Engagement Score (0-100):
   - Does it hook viewers in the first 3 seconds?
   - Does it maintain interest throughout?
   - Does it have a satisfying conclusion?

4. Technical Compliance Score (0-100):
   - Is the duration appropriate (15-90s)?
   - Are timestamps valid and within video bounds?
   - Is the content coherent and high quality?

5. Overall Quality Score (0-100):
   - Weighted average of all metrics
   - Consider all factors holistically

For each proposal, also provide:
- approved: boolean (true if overall_quality_score >= {self.approval_threshold})
- issues: List of specific problems (if any)
- suggestions: List of improvements (if not approved or score < 85)

Output format (JSON only):
{{
  "validations": [
    {{
      "clip_id": "proposal-uuid",
      "completeness_score": 85.0,
      "context_independence_score": 90.0,
      "engagement_score": 88.0,
      "technical_compliance_score": 95.0,
      "overall_quality_score": 89.5,
      "approved": true,
      "issues": [],
      "suggestions": ["Could improve hook", "Consider trimming end"]
    }}
  ]
}}

Important:
- Be strict but fair in evaluation
- Provide specific, actionable feedback
- Consider the target platform (short-form social media)
- Approve only clips that will genuinely perform well
- Output valid JSON only"""
    
    def parse_response(self, response_text: str) -> List[ValidationResult]:
        """Parse JSON response into ValidationResult objects"""
        data = self._extract_json(response_text)
        validations = []
        
        for item in data.get("validations", []):
            validation = ValidationResult(
                clip_id=item["clip_id"],
                completeness_score=item["completeness_score"],
                context_independence_score=item["context_independence_score"],
                engagement_score=item["engagement_score"],
                technical_compliance_score=item["technical_compliance_score"],
                overall_quality_score=item["overall_quality_score"],
                approved=item["approved"],
                issues=item.get("issues", []),
                suggestions=item.get("suggestions", [])
            )
            validations.append(validation)
        
        return validations
    
    def validate_proposals(
        self,
        proposals: List[ClipProposal],
        transcript: Transcript
    ) -> List[ValidationResult]:
        """
        Validate clip proposals
        
        Args:
            proposals: List of proposals to validate
            transcript: Original transcript for context
            
        Returns:
            List of ValidationResult objects, one per proposal
        """
        return self.analyze({"proposals": proposals, "transcript": transcript})
    
    def get_approved_proposals(
        self,
        proposals: List[ClipProposal],
        validations: List[ValidationResult]
    ) -> List[ClipProposal]:
        """
        Filter proposals to only approved ones
        
        Args:
            proposals: Original proposals
            validations: Validation results
            
        Returns:
            List of approved proposals only
        """
        approved = []
        validation_map = {v.clip_id: v for v in validations}
        
        for proposal in proposals:
            validation = validation_map.get(proposal.clip_id)
            if validation and validation.approved:
                approved.append(proposal)
        
        return approved
