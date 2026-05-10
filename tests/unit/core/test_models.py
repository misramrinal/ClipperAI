"""Test data models"""

import pytest
from pydantic import ValidationError

from src.clipper.core.models import (
    Word,
    TranscriptSegment,
    Transcript,
    ClipScores,
    ContentMoment,
    EmotionalMoment,
)


class TestWord:
    """Test Word model"""
    
    def test_word_model_validation(self):
        """Test Word model validates correctly"""
        word = Word(text="hello", start_time=1.0, end_time=1.5, confidence=0.95)
        assert word.text == "hello"
        assert word.start_time == 1.0
        assert word.end_time == 1.5
        assert word.confidence == 0.95
    
    def test_word_validates_negative_timestamps(self):
        """Test validation rejects negative timestamps"""
        with pytest.raises(ValidationError):
            Word(text="hi", start_time=-1, end_time=1.5, confidence=0.95)
    
    def test_word_validates_confidence_range(self):
        """Test confidence must be 0-1"""
        with pytest.raises(ValidationError):
            Word(text="hi", start_time=0, end_time=1, confidence=1.5)
        
        with pytest.raises(ValidationError):
            Word(text="hi", start_time=0, end_time=1, confidence=-0.1)
    
    def test_word_accepts_zero_timestamp(self):
        """Test zero timestamps are valid"""
        word = Word(text="start", start_time=0.0, end_time=0.5, confidence=1.0)
        assert word.start_time == 0.0


class TestTranscript:
    """Test Transcript model"""
    
    def test_transcript_word_count(self, sample_transcript):
        """Test transcript word count property"""
        # sample_transcript has 2 segments with 6 and 6 words
        assert sample_transcript.word_count == 12
    
    def test_transcript_text_property(self, sample_transcript):
        """Test transcript text concatenation"""
        text = sample_transcript.text
        assert "Hello world" in text
        assert "Welcome to this tutorial" in text
    
    def test_empty_transcript_word_count(self):
        """Test word count for empty transcript"""
        transcript = Transcript(
            video_id="empty",
            language="en",
            duration=0,
            segments=[]
        )
        assert transcript.word_count == 0


class TestClipScores:
    """Test ClipScores model"""
    
    def test_clip_scores_validation(self):
        """Test ClipScores validates ranges"""
        scores = ClipScores(
            virality_score=85,
            completeness_score=90,
            engagement_score=88,
            content_density_score=75,
            trend_alignment_score=70,
            audio_quality_score=95
        )
        assert 0 <= scores.virality_score <= 100
        assert 0 <= scores.completeness_score <= 100
    
    def test_clip_scores_rejects_out_of_range(self):
        """Test out of range scores are rejected"""
        with pytest.raises(ValidationError):
            ClipScores(
                virality_score=150,
                completeness_score=90,
                engagement_score=88,
                content_density_score=75,
                trend_alignment_score=70,
                audio_quality_score=95
            )
    
    def test_composite_score_default_weights(self):
        """Test composite score with default weights"""
        scores = ClipScores(
            virality_score=60,
            completeness_score=60,
            engagement_score=60,
            content_density_score=60,
            trend_alignment_score=60,
            audio_quality_score=60
        )
        composite = scores.composite_score()
        assert composite == pytest.approx(60.0, abs=0.1)
    
    def test_composite_score_custom_weights(self):
        """Test composite score with custom weights"""
        scores = ClipScores(
            virality_score=100,
            completeness_score=0,
            engagement_score=0,
            content_density_score=0,
            trend_alignment_score=0,
            audio_quality_score=0
        )
        # Weight only virality
        composite = scores.composite_score(weights={"virality": 1.0})
        assert composite == 100.0


class TestContentMoment:
    """Test ContentMoment model"""
    
    def test_content_moment_creation(self):
        """Test ContentMoment can be created"""
        moment = ContentMoment(
            timestamp_range=(10.0, 25.0),
            summary="Important insight about productivity",
            importance_score=8.5,
            content_type="insight",
            reasoning="Contains actionable advice"
        )
        assert moment.timestamp_range == (10.0, 25.0)
        assert moment.importance_score == 8.5
    
    def test_content_moment_validates_score(self):
        """Test importance score validation"""
        with pytest.raises(ValidationError):
            ContentMoment(
                timestamp_range=(10.0, 25.0),
                summary="Test",
                importance_score=15.0,  # > 10
                content_type="insight",
                reasoning="Test"
            )


class TestEmotionalMoment:
    """Test EmotionalMoment model"""
    
    def test_emotional_moment_creation(self):
        """Test EmotionalMoment can be created"""
        moment = EmotionalMoment(
            timestamp_range=(30.0, 45.0),
            emotion_type="excitement",
            intensity=9.0,
            virality_potential=8.5,
            reasoning="High energy peak"
        )
        assert moment.emotion_type == "excitement"
        assert moment.intensity == 9.0
    
    def test_emotional_moment_validates_intensity(self):
        """Test intensity validation"""
        with pytest.raises(ValidationError):
            EmotionalMoment(
                timestamp_range=(30.0, 45.0),
                emotion_type="excitement",
                intensity=11.0,  # > 10
                virality_potential=8.5,
                reasoning="Test"
            )
