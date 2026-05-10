"""Data models for Clipper using Pydantic"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from enum import Enum


class Word(BaseModel):
    """Single word with timestamp"""
    text: str
    start_time: float = Field(..., ge=0, description="Start time in seconds")
    end_time: float = Field(..., ge=0, description="End time in seconds")
    confidence: float = Field(..., ge=0, le=1, description="Confidence score")

    class Config:
        json_schema_extra = {
            "example": {
                "text": "hello",
                "start_time": 1.0,
                "end_time": 1.5,
                "confidence": 0.95
            }
        }


class TranscriptSegment(BaseModel):
    """Sentence-level transcript segment"""
    id: int = Field(..., ge=0)
    start_time: float = Field(..., ge=0)
    end_time: float = Field(..., ge=0)
    text: str
    words: List[Word]

    class Config:
        json_schema_extra = {
            "example": {
                "id": 0,
                "start_time": 0.0,
                "end_time": 5.0,
                "text": "Hello world",
                "words": []
            }
        }


class Transcript(BaseModel):
    """Complete transcript with metadata"""
    video_id: str
    language: str
    duration: float = Field(..., ge=0)
    segments: List[TranscriptSegment]

    @property
    def word_count(self) -> int:
        """Total number of words in transcript"""
        return sum(len(seg.words) for seg in self.segments)

    @property
    def text(self) -> str:
        """Full transcript text"""
        return " ".join(seg.text for seg in self.segments)


class ContentMoment(BaseModel):
    """High-value content moment"""
    timestamp_range: Tuple[float, float]
    summary: str
    importance_score: float = Field(..., ge=0, le=10)
    content_type: str  # "fact", "quote", "insight", "advice", "analogy"
    reasoning: str


class EmotionalMoment(BaseModel):
    """Emotional peak or valley"""
    timestamp_range: Tuple[float, float]
    emotion_type: str  # "excitement", "humor", "intensity", "surprise", "frustration"
    intensity: float = Field(..., ge=0, le=10)
    virality_potential: float = Field(..., ge=0, le=10)
    reasoning: str


class TopicSegment(BaseModel):
    """Coherent topic segment"""
    start_time: float = Field(..., ge=0)
    end_time: float = Field(..., ge=0)
    topic_summary: str
    coherence_score: float = Field(..., ge=0, le=10)
    is_self_contained: bool


class EngagementHook(BaseModel):
    """Engagement trigger moment"""
    timestamp: float = Field(..., ge=0)
    hook_type: str  # "question", "cliffhanger", "controversy", "pattern_interrupt", "cta", "relatable"
    engagement_potential: float = Field(..., ge=0, le=10)
    expected_behavior: str  # "comment", "share", "save", "stitch", "duet"
    hook_text: str


class ClipScores(BaseModel):
    """Multi-dimensional clip scores"""
    virality_score: float = Field(..., ge=0, le=100)
    completeness_score: float = Field(..., ge=0, le=100)
    engagement_score: float = Field(..., ge=0, le=100)
    content_density_score: float = Field(..., ge=0, le=100)
    trend_alignment_score: float = Field(..., ge=0, le=100)
    audio_quality_score: float = Field(..., ge=0, le=100)

    def composite_score(self, weights: Optional[Dict[str, float]] = None) -> float:
        """
        Calculate weighted composite score
        
        Args:
            weights: Optional custom weights for each metric
            
        Returns:
            Composite score (0-100)
        """
        if weights is None:
            # Default equal weights
            weights = {
                "virality": 1/6,
                "completeness": 1/6,
                "engagement": 1/6,
                "content_density": 1/6,
                "trend_alignment": 1/6,
                "audio_quality": 1/6,
            }
        
        return (
            weights.get("virality", 0) * self.virality_score +
            weights.get("completeness", 0) * self.completeness_score +
            weights.get("engagement", 0) * self.engagement_score +
            weights.get("content_density", 0) * self.content_density_score +
            weights.get("trend_alignment", 0) * self.trend_alignment_score +
            weights.get("audio_quality", 0) * self.audio_quality_score
        )


class ClipProposal(BaseModel):
    """Proposed clip with metadata"""
    clip_id: str
    start_time: float = Field(..., ge=0)
    end_time: float = Field(..., ge=0)
    duration: float = Field(..., ge=0)
    title: str
    description: str
    reasoning: str
    scores: ClipScores
    key_moments: List[Dict] = Field(default_factory=list)


class ValidationResult(BaseModel):
    """QA validation result"""
    clip_id: str
    completeness_score: float = Field(..., ge=0, le=100)
    context_independence_score: float = Field(..., ge=0, le=100)
    engagement_score: float = Field(..., ge=0, le=100)
    technical_compliance_score: float = Field(..., ge=0, le=100)
    overall_quality_score: float = Field(..., ge=0, le=100)
    approved: bool
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)


class GeneratedClip(BaseModel):
    """Final generated clip"""
    clip_id: str
    proposal: ClipProposal
    file_path: str
    platform: str
    metadata: Dict


class VideoInfo(BaseModel):
    """Video metadata"""
    duration: float = Field(..., ge=0)
    width: int = Field(..., gt=0)
    height: int = Field(..., gt=0)
    fps: float = Field(..., gt=0)
    video_codec: str
    audio_codec: str


class AnalysisResult(BaseModel):
    """Aggregated analysis from all agents"""
    content_moments: List[ContentMoment]
    emotional_moments: List[EmotionalMoment]
    topic_segments: List[TopicSegment]
    engagement_hooks: List[EngagementHook]
    transcript: Transcript


class JobMetadata(BaseModel):
    """Job processing metadata"""
    job_id: str
    video_path: str
    platform: str
    created_at: datetime
    status: str  # "pending", "processing", "completed", "failed"
    clip_count: int = 0
    processing_time: Optional[float] = None
    error_message: Optional[str] = None
