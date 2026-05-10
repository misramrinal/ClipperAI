"""Test storage manager"""

import pytest
from datetime import datetime
from pathlib import Path

from src.clipper.storage.manager import StorageManager
from src.clipper.core.models import Transcript, TranscriptSegment, JobMetadata


class TestStorageManagerInit:
    """Test StorageManager initialization"""
    
    def test_storage_manager_initializes_database(self, temp_dir):
        """Test database is created and initialized"""
        db_path = temp_dir / "test.db"
        cache_dir = temp_dir / "cache"
        
        storage = StorageManager(db_path, cache_dir)
        
        assert db_path.exists()
        assert cache_dir.exists()
    
    def test_storage_manager_creates_directories(self, temp_dir):
        """Test directories are created if they don't exist"""
        db_path = temp_dir / "subdir" / "test.db"
        cache_dir = temp_dir / "cache" / "subdir"
        
        storage = StorageManager(db_path, cache_dir)
        
        assert db_path.parent.exists()
        assert cache_dir.exists()


class TestTranscriptCaching:
    """Test transcript caching"""
    
    def test_cache_transcript(self, storage_manager, sample_transcript):
        """Test transcript caching works"""
        video_hash = "video123"
        storage_manager.cache_transcript(video_hash, sample_transcript)
        
        retrieved = storage_manager.get_cached_transcript(video_hash)
        
        assert retrieved is not None
        assert retrieved.video_id == sample_transcript.video_id
        assert retrieved.duration == sample_transcript.duration
        assert len(retrieved.segments) == len(sample_transcript.segments)
    
    def test_cache_returns_none_for_missing(self, storage_manager):
        """Test cache returns None for non-existent transcript"""
        result = storage_manager.get_cached_transcript("nonexistent")
        assert result is None
    
    def test_cache_overwrites_existing(self, storage_manager, sample_transcript):
        """Test caching overwrites existing transcript"""
        video_hash = "video123"
        
        # Cache first transcript
        storage_manager.cache_transcript(video_hash, sample_transcript)
        
        # Create modified transcript
        modified_transcript = sample_transcript.model_copy(deep=True)
        modified_transcript.video_id = "modified123"
        
        # Cache modified version
        storage_manager.cache_transcript(video_hash, modified_transcript)
        
        # Should retrieve modified version
        retrieved = storage_manager.get_cached_transcript(video_hash)
        assert retrieved.video_id == "modified123"
    
    def test_cache_multiple_transcripts(self, storage_manager, sample_transcript):
        """Test caching multiple different transcripts"""
        hash1 = "video1"
        hash2 = "video2"
        
        transcript1 = sample_transcript.model_copy(deep=True)
        transcript1.video_id = "vid1"
        
        transcript2 = sample_transcript.model_copy(deep=True)
        transcript2.video_id = "vid2"
        
        storage_manager.cache_transcript(hash1, transcript1)
        storage_manager.cache_transcript(hash2, transcript2)
        
        retrieved1 = storage_manager.get_cached_transcript(hash1)
        retrieved2 = storage_manager.get_cached_transcript(hash2)
        
        assert retrieved1.video_id == "vid1"
        assert retrieved2.video_id == "vid2"


class TestJobMetadata:
    """Test job metadata storage"""
    
    def test_save_and_retrieve_job_metadata(self, storage_manager, sample_job):
        """Test job metadata persistence"""
        storage_manager.save_job_metadata(sample_job)
        
        retrieved = storage_manager.get_job_metadata(sample_job.job_id)
        
        assert retrieved is not None
        assert retrieved.job_id == sample_job.job_id
        assert retrieved.video_path == sample_job.video_path
        assert retrieved.platform == sample_job.platform
        assert retrieved.status == sample_job.status
        assert retrieved.clip_count == sample_job.clip_count
    
    def test_get_nonexistent_job(self, storage_manager):
        """Test retrieving non-existent job returns None"""
        result = storage_manager.get_job_metadata("nonexistent_job")
        assert result is None
    
    def test_update_existing_job(self, storage_manager, sample_job):
        """Test updating existing job metadata"""
        storage_manager.save_job_metadata(sample_job)
        
        # Update job
        updated_job = sample_job.model_copy(deep=True)
        updated_job.status = "failed"
        updated_job.error_message = "Test error"
        
        storage_manager.save_job_metadata(updated_job)
        
        retrieved = storage_manager.get_job_metadata(sample_job.job_id)
        assert retrieved.status == "failed"
        assert retrieved.error_message == "Test error"
    
    def test_job_history(self, storage_manager):
        """Test job history retrieval"""
        # Create multiple jobs
        jobs = []
        for i in range(5):
            job = JobMetadata(
                job_id=f"job_{i}",
                video_path=f"/path/to/video{i}.mp4",
                platform="instagram",
                created_at=datetime.now(),
                status="completed",
                clip_count=5,
            )
            jobs.append(job)
            storage_manager.save_job_metadata(job)
        
        history = storage_manager.get_job_history()
        
        assert len(history) == 5
        # Should be ordered by creation time (newest first)
        assert history[0].job_id == "job_4"
    
    def test_job_history_limit(self, storage_manager):
        """Test job history respects limit"""
        # Create 10 jobs
        for i in range(10):
            job = JobMetadata(
                job_id=f"job_{i}",
                video_path=f"/path/to/video{i}.mp4",
                platform="instagram",
                created_at=datetime.now(),
                status="completed",
                clip_count=5,
            )
            storage_manager.save_job_metadata(job)
        
        history = storage_manager.get_job_history(limit=5)
        assert len(history) == 5


class TestCacheClear:
    """Test cache clearing"""
    
    def test_clear_all_cache(self, storage_manager, sample_transcript):
        """Test clearing all cache"""
        # Cache some transcripts
        for i in range(3):
            storage_manager.cache_transcript(f"video{i}", sample_transcript)
        
        # Clear cache
        storage_manager.clear_cache()
        
        # All should be gone
        for i in range(3):
            assert storage_manager.get_cached_transcript(f"video{i}") is None
    
    def test_clear_cache_with_age_filter(self, storage_manager, sample_transcript):
        """Test clearing cache older than specified days"""
        # This is a basic test - in real implementation would need to manipulate timestamps
        storage_manager.cache_transcript("video1", sample_transcript)
        
        # Clear cache older than 30 days (should keep recent ones)
        storage_manager.clear_cache(older_than_days=30)
        
        # Recent cache should still exist
        assert storage_manager.get_cached_transcript("video1") is not None
