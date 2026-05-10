"""Storage manager for Clipper"""

from pathlib import Path
import sqlite3
import json
from typing import Optional, List
from datetime import datetime
import hashlib

from ..core.models import Transcript, JobMetadata
from ..core.exceptions import StorageError


class StorageManager:
    """Manages data persistence and caching"""
    
    def __init__(self, db_path: Path, cache_dir: Path):
        """
        Initialize storage manager
        
        Args:
            db_path: Path to SQLite database
            cache_dir: Directory for cache files
        """
        self.db_path = Path(db_path)
        self.cache_dir = Path(cache_dir)
        
        # Create directories if needed
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Jobs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    video_path TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    clip_count INTEGER DEFAULT 0,
                    processing_time REAL,
                    error_message TEXT
                )
            """)
            
            # Transcript cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS transcript_cache (
                    video_hash TEXT PRIMARY KEY,
                    transcript_json TEXT NOT NULL,
                    cached_at TEXT NOT NULL
                )
            """)
            
            conn.commit()
    
    def cache_transcript(self, video_hash: str, transcript: Transcript):
        """
        Cache transcript to avoid re-processing
        
        Args:
            video_hash: Hash of the video file
            transcript: Transcript to cache
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO transcript_cache 
                    (video_hash, transcript_json, cached_at)
                    VALUES (?, ?, ?)
                    """,
                    (
                        video_hash,
                        transcript.model_dump_json(),
                        datetime.now().isoformat()
                    )
                )
                conn.commit()
        except Exception as e:
            raise StorageError(f"Failed to cache transcript: {e}")
    
    def get_cached_transcript(self, video_hash: str) -> Optional[Transcript]:
        """
        Retrieve cached transcript
        
        Args:
            video_hash: Hash of the video file
            
        Returns:
            Cached transcript or None if not found
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT transcript_json FROM transcript_cache WHERE video_hash = ?",
                    (video_hash,)
                )
                row = cursor.fetchone()
                
                if row:
                    return Transcript.model_validate_json(row[0])
                return None
        except Exception as e:
            raise StorageError(f"Failed to retrieve cached transcript: {e}")
    
    def save_job_metadata(self, job: JobMetadata):
        """
        Save job metadata
        
        Args:
            job: Job metadata to save
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    INSERT OR REPLACE INTO jobs 
                    (job_id, video_path, platform, created_at, status, 
                     clip_count, processing_time, error_message)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job.job_id,
                        job.video_path,
                        job.platform,
                        job.created_at.isoformat(),
                        job.status,
                        job.clip_count,
                        job.processing_time,
                        job.error_message
                    )
                )
                conn.commit()
        except Exception as e:
            raise StorageError(f"Failed to save job metadata: {e}")
    
    def get_job_metadata(self, job_id: str) -> Optional[JobMetadata]:
        """
        Get job metadata by ID
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job metadata or None if not found
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM jobs WHERE job_id = ?",
                    (job_id,)
                )
                row = cursor.fetchone()
                
                if row:
                    return JobMetadata(
                        job_id=row['job_id'],
                        video_path=row['video_path'],
                        platform=row['platform'],
                        created_at=datetime.fromisoformat(row['created_at']),
                        status=row['status'],
                        clip_count=row['clip_count'],
                        processing_time=row['processing_time'],
                        error_message=row['error_message']
                    )
                return None
        except Exception as e:
            raise StorageError(f"Failed to retrieve job metadata: {e}")
    
    def get_job_history(self, limit: int = 100) -> List[JobMetadata]:
        """
        Get processing history
        
        Args:
            limit: Maximum number of jobs to return
            
        Returns:
            List of job metadata, ordered by creation time (newest first)
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",
                    (limit,)
                )
                rows = cursor.fetchall()
                
                return [
                    JobMetadata(
                        job_id=row['job_id'],
                        video_path=row['video_path'],
                        platform=row['platform'],
                        created_at=datetime.fromisoformat(row['created_at']),
                        status=row['status'],
                        clip_count=row['clip_count'],
                        processing_time=row['processing_time'],
                        error_message=row['error_message']
                    )
                    for row in rows
                ]
        except Exception as e:
            raise StorageError(f"Failed to retrieve job history: {e}")
    
    def clear_cache(self, older_than_days: Optional[int] = None):
        """
        Clear transcript cache
        
        Args:
            older_than_days: If specified, only clear entries older than this many days
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                if older_than_days:
                    cutoff_date = datetime.now().timestamp() - (older_than_days * 86400)
                    cursor.execute(
                        "DELETE FROM transcript_cache WHERE cached_at < datetime(?, 'unixepoch')",
                        (cutoff_date,)
                    )
                else:
                    cursor.execute("DELETE FROM transcript_cache")
                
                conn.commit()
        except Exception as e:
            raise StorageError(f"Failed to clear cache: {e}")
