"""Pytest configuration and fixtures"""

import pytest
from pathlib import Path
from datetime import datetime
import tempfile

from src.clipper.config.manager import (
    ConfigManager,
    APIConfig,
    DefaultsConfig,
    ClipperConfig,
)
from src.clipper.storage.manager import StorageManager
from src.clipper.core.models import (
    Word,
    TranscriptSegment,
    Transcript,
    JobMetadata,
)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_api_config():
    """Test API configuration"""
    return APIConfig(
        gemini_api_key="test-api-key",
        whisper_model="tiny",
        whisper_device="cpu",
        gemini_model="gemini-1.5-flash",
    )


@pytest.fixture
def test_config(test_api_config):
    """Complete test configuration"""
    return ClipperConfig(
        api=test_api_config,
        defaults=DefaultsConfig(),
    )


@pytest.fixture
def storage_manager(temp_dir):
    """Storage manager with temporary database"""
    db_path = temp_dir / "test.db"
    cache_dir = temp_dir / "cache"
    return StorageManager(db_path, cache_dir)


@pytest.fixture
def sample_words():
    """Sample words for testing"""
    return [
        Word(text="Hello", start_time=0.0, end_time=0.5, confidence=0.99),
        Word(text="world", start_time=0.6, end_time=1.0, confidence=0.95),
        Word(text="this", start_time=1.1, end_time=1.3, confidence=0.98),
        Word(text="is", start_time=1.3, end_time=1.5, confidence=0.99),
        Word(text="a", start_time=1.5, end_time=1.6, confidence=0.99),
        Word(text="test", start_time=1.6, end_time=2.0, confidence=0.97),
    ]


@pytest.fixture
def sample_transcript_segment(sample_words):
    """Sample transcript segment"""
    return TranscriptSegment(
        id=0,
        start_time=0.0,
        end_time=2.0,
        text="Hello world this is a test",
        words=sample_words,
    )


@pytest.fixture
def sample_transcript(sample_transcript_segment):
    """Sample transcript for testing"""
    return Transcript(
        video_id="test123",
        language="en",
        duration=120.0,
        segments=[
            sample_transcript_segment,
            TranscriptSegment(
                id=1,
                start_time=2.0,
                end_time=7.0,
                text="Welcome to this tutorial on productivity",
                words=[
                    Word(text="Welcome", start_time=2.0, end_time=2.5, confidence=0.98),
                    Word(text="to", start_time=2.5, end_time=2.6, confidence=0.99),
                    Word(text="this", start_time=2.6, end_time=2.9, confidence=0.97),
                    Word(text="tutorial", start_time=2.9, end_time=3.5, confidence=0.96),
                    Word(text="on", start_time=3.5, end_time=3.6, confidence=0.99),
                    Word(text="productivity", start_time=3.6, end_time=4.5, confidence=0.95),
                ],
            ),
        ],
    )


@pytest.fixture
def sample_job():
    """Sample job metadata"""
    return JobMetadata(
        job_id="job_test_001",
        video_path="/path/to/video.mp4",
        platform="instagram",
        created_at=datetime.now(),
        status="completed",
        clip_count=5,
        processing_time=125.5,
    )


@pytest.fixture
def test_config_file(temp_dir, test_api_config):
    """Create a test config file"""
    import yaml
    
    config_path = temp_dir / "test_config.yaml"
    config_data = {
        "api": {
            "gemini_api_key": test_api_config.gemini_api_key,
            "whisper_model": "tiny",
            "gemini_model": "gemini-1.5-flash",
        },
        "defaults": {
            "platform": "instagram",
            "clip_count": 5,
        },
    }
    
    with open(config_path, "w") as f:
        yaml.dump(config_data, f)
    
    return config_path
