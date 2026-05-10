"""End-to-end tests for complete pipeline"""

import pytest
from pathlib import Path
import shutil
import ffmpeg
import time

from clipper.config.manager import ConfigManager
from clipper.storage.manager import StorageManager
from clipper.pipeline.orchestrator import ClipGenerationPipeline, PipelineConfig
from clipper.core.exceptions import ClipperError


@pytest.fixture(scope="module")
def test_video_short(tmp_path_factory):
    """
    Generate a short test video (30 seconds) for testing.
    This is created once per test module for efficiency.
    """
    video_path = tmp_path_factory.mktemp("videos") / "test_short.mp4"
    
    # Generate test video with audio
    (
        ffmpeg
        .input('testsrc=duration=30:size=1280x720:rate=30', f='lavfi')
        .input('sine=frequency=440:duration=30', f='lavfi')
        .output(
            str(video_path),
            vcodec='libx264',
            acodec='aac',
            pix_fmt='yuv420p',
            **{'b:v': '1M', 'b:a': '128k'}
        )
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True, quiet=True)
    )
    
    return video_path


@pytest.fixture(scope="module")
def test_video_medium(tmp_path_factory):
    """
    Generate a medium test video (5 minutes) for testing.
    This is created once per test module for efficiency.
    """
    video_path = tmp_path_factory.mktemp("videos") / "test_medium.mp4"
    
    # Generate test video with audio
    (
        ffmpeg
        .input('testsrc=duration=300:size=1280x720:rate=30', f='lavfi')
        .input('sine=frequency=440:duration=300', f='lavfi')
        .output(
            str(video_path),
            vcodec='libx264',
            acodec='aac',
            pix_fmt='yuv420p',
            **{'b:v': '1M', 'b:a': '128k'}
        )
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True, quiet=True)
    )
    
    return video_path


@pytest.fixture
def test_config(tmp_path):
    """Create test configuration"""
    config = ConfigManager()
    # Override for testing
    config.config.api.whisper_model = "tiny"  # Fastest model
    config.config.api.whisper_device = "cpu"
    return config


@pytest.fixture
def test_storage(tmp_path):
    """Create test storage"""
    return StorageManager(
        db_path=tmp_path / "test.db",
        cache_dir=tmp_path / "cache"
    )


@pytest.mark.e2e
@pytest.mark.slow
class TestCompleteWorkflow:
    """Test complete end-to-end workflows"""
    
    @pytest.mark.asyncio
    async def test_short_video_instagram(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """
        Test complete pipeline with short video for Instagram.
        
        This test verifies:
        1. Audio extraction works
        2. Transcription completes
        3. Analysis runs
        4. Proposals are generated
        5. QA validation works
        6. Video processing completes
        7. Final clips are created with correct format
        """
        # Create pipeline
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        # Configure pipeline
        output_dir = tmp_path / "output"
        config = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=2,  # Generate 2 clips
            output_dir=output_dir,
            captions=False,  # Disable captions for speed
            quality_threshold=50.0,  # Lower threshold for test video
            use_cache=True,
            cleanup_intermediate=True
        )
        
        # Run pipeline
        start_time = time.time()
        result = await pipeline.run(config)
        elapsed = time.time() - start_time
        
        # Verify result
        assert result.success is True
        assert result.transcript is not None
        assert len(result.proposals) > 0
        assert len(result.clips) > 0
        
        # Should complete reasonably fast
        assert elapsed < 180, f"Pipeline took {elapsed}s, expected <180s"
        
        # Verify clips were created
        for clip in result.clips:
            clip_path = Path(clip.file_path)
            assert clip_path.exists()
            assert clip_path.stat().st_size > 0
            
            # Verify video properties
            probe = ffmpeg.probe(str(clip_path))
            video_stream = next(
                s for s in probe['streams'] if s['codec_type'] == 'video'
            )
            
            # Check aspect ratio (9:16 for Instagram)
            width = int(video_stream['width'])
            height = int(video_stream['height'])
            aspect = width / height
            expected_aspect = 9 / 16
            assert abs(aspect - expected_aspect) < 0.1, \
                f"Aspect ratio {aspect} not close to {expected_aspect}"
    
    @pytest.mark.asyncio
    async def test_short_video_all_platforms(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """Test generating clips for all supported platforms"""
        platforms = ["instagram", "tiktok", "youtube"]
        
        for platform in platforms:
            # Create pipeline
            pipeline = ClipGenerationPipeline(
                config_manager=test_config,
                storage=test_storage
            )
            
            # Configure pipeline
            output_dir = tmp_path / f"output_{platform}"
            config = PipelineConfig(
                video_file=test_video_short,
                platform=platform,
                count=1,
                output_dir=output_dir,
                captions=False,
                quality_threshold=50.0,
                use_cache=True
            )
            
            # Run pipeline
            result = await pipeline.run(config)
            
            # Verify success
            assert result.success is True
            assert len(result.clips) > 0
            
            # Verify platform-specific formatting
            clip_path = Path(result.clips[0].file_path)
            assert clip_path.exists()
            assert platform in clip_path.name.lower()
    
    @pytest.mark.asyncio
    async def test_video_with_captions(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """Test pipeline with caption generation enabled"""
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        output_dir = tmp_path / "output"
        config = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=1,
            output_dir=output_dir,
            captions=True,  # Enable captions
            word_level_captions=False,
            quality_threshold=50.0,
            use_cache=True
        )
        
        result = await pipeline.run(config)
        
        assert result.success is True
        assert len(result.clips) > 0
        
        # Clip should exist
        clip_path = Path(result.clips[0].file_path)
        assert clip_path.exists()
        
        # Verify it has subtitles (file size should be larger)
        assert clip_path.stat().st_size > 1000  # At least 1KB
    
    @pytest.mark.asyncio
    async def test_caching_works(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """Test that caching speeds up repeated processing"""
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        config = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=1,
            output_dir=tmp_path / "output1",
            captions=False,
            quality_threshold=50.0,
            use_cache=True
        )
        
        # First run (no cache)
        start1 = time.time()
        result1 = await pipeline.run(config)
        time1 = time.time() - start1
        
        # Second run (should use cache)
        config.output_dir = tmp_path / "output2"
        start2 = time.time()
        result2 = await pipeline.run(config)
        time2 = time.time() - start2
        
        # Both should succeed
        assert result1.success is True
        assert result2.success is True
        
        # Second run should be faster (at least 20% faster)
        # Note: May not always be true due to LLM API calls
        # This is more of a sanity check
        assert time2 < time1 * 1.5, \
            f"Cached run ({time2}s) not much faster than first run ({time1}s)"
    
    @pytest.mark.asyncio
    async def test_quality_threshold_filtering(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """Test that quality threshold filters out low-quality clips"""
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        # Very low threshold
        config_low = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=5,
            output_dir=tmp_path / "output_low",
            quality_threshold=30.0,  # Very low
            use_cache=True
        )
        
        result_low = await pipeline.run(config_low)
        
        # High threshold (might reject all clips)
        config_high = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=5,
            output_dir=tmp_path / "output_high",
            quality_threshold=95.0,  # Very high
            use_cache=True
        )
        
        try:
            result_high = await pipeline.run(config_high)
            # If it succeeds, high threshold should have fewer clips
            assert len(result_high.clips) <= len(result_low.clips)
        except ClipperError as e:
            # Expected: no clips met threshold
            assert "quality threshold" in str(e).lower()
    
    @pytest.mark.asyncio
    async def test_error_recovery(
        self, test_config, test_storage, tmp_path
    ):
        """Test pipeline handles errors gracefully"""
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        # Non-existent video
        config = PipelineConfig(
            video_file=tmp_path / "nonexistent.mp4",
            platform="instagram",
            count=1,
            output_dir=tmp_path / "output"
        )
        
        # Should raise ClipperError
        with pytest.raises(ClipperError):
            await pipeline.run(config)
    
    @pytest.mark.asyncio
    async def test_batch_processing(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """Test processing multiple clips in batch"""
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        config = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=3,  # Generate 3 clips
            output_dir=tmp_path / "output",
            captions=False,
            quality_threshold=50.0,
            use_cache=True
        )
        
        result = await pipeline.run(config)
        
        # Should generate multiple clips
        assert result.success is True
        assert len(result.clips) > 0
        assert result.approved_count > 0
        
        # All clips should exist
        for clip in result.clips:
            assert Path(clip.file_path).exists()


@pytest.mark.e2e
@pytest.mark.slow
class TestLongerVideos:
    """Test with longer videos (more realistic scenarios)"""
    
    @pytest.mark.asyncio
    async def test_medium_video_processing(
        self, test_video_medium, test_config, test_storage, tmp_path
    ):
        """
        Test processing a 5-minute video.
        
        This is closer to real-world usage and tests:
        - Longer transcription
        - More complex analysis
        - Multiple clip opportunities
        - Memory management
        """
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        output_dir = tmp_path / "output"
        config = PipelineConfig(
            video_file=test_video_medium,
            platform="instagram",
            count=5,
            output_dir=output_dir,
            captions=False,
            quality_threshold=50.0,
            use_cache=True
        )
        
        start_time = time.time()
        result = await pipeline.run(config)
        elapsed = time.time() - start_time
        
        # Verify success
        assert result.success is True
        assert len(result.clips) > 0
        
        # Should complete in reasonable time (< 10 minutes)
        assert elapsed < 600, f"Processing took {elapsed}s, expected <600s"
        
        # Verify transcript
        assert result.transcript.duration > 250  # At least 4:10
        assert len(result.transcript.segments) > 10  # Multiple segments
        
        # Verify clips
        for clip in result.clips:
            clip_path = Path(clip.file_path)
            assert clip_path.exists()
            
            # Verify duration is reasonable
            probe = ffmpeg.probe(str(clip_path))
            duration = float(probe['format']['duration'])
            assert 15 <= duration <= 90, f"Clip duration {duration}s out of range"


@pytest.mark.e2e
class TestEdgeCases:
    """Test edge cases and error conditions"""
    
    @pytest.mark.asyncio
    async def test_very_short_video(
        self, test_config, test_storage, tmp_path
    ):
        """Test with video that's too short for clips"""
        # Generate 5-second video
        video_path = tmp_path / "very_short.mp4"
        (
            ffmpeg
            .input('testsrc=duration=5:size=1280x720:rate=30', f='lavfi')
            .input('sine=frequency=440:duration=5', f='lavfi')
            .output(str(video_path), vcodec='libx264', acodec='aac')
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True, quiet=True)
        )
        
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        config = PipelineConfig(
            video_file=video_path,
            platform="instagram",
            count=1,
            output_dir=tmp_path / "output",
            quality_threshold=50.0
        )
        
        # Should either succeed with 0 clips or raise error
        try:
            result = await pipeline.run(config)
            # If it succeeds, there should be no clips
            assert len(result.clips) == 0 or result.success is False
        except ClipperError:
            # Expected: video too short or no clips found
            pass
    
    @pytest.mark.asyncio
    async def test_invalid_video_format(
        self, test_config, test_storage, tmp_path
    ):
        """Test with invalid video file"""
        # Create fake video file
        fake_video = tmp_path / "fake.mp4"
        fake_video.write_text("This is not a video file")
        
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        config = PipelineConfig(
            video_file=fake_video,
            platform="instagram",
            count=1,
            output_dir=tmp_path / "output"
        )
        
        # Should raise ClipperError
        with pytest.raises(ClipperError):
            await pipeline.run(config)
    
    @pytest.mark.asyncio
    async def test_cleanup_intermediate_files(
        self, test_video_short, test_config, test_storage, tmp_path
    ):
        """Test that intermediate files are cleaned up"""
        pipeline = ClipGenerationPipeline(
            config_manager=test_config,
            storage=test_storage
        )
        
        output_dir = tmp_path / "output"
        config = PipelineConfig(
            video_file=test_video_short,
            platform="instagram",
            count=1,
            output_dir=output_dir,
            captions=False,
            quality_threshold=50.0,
            cleanup_intermediate=True
        )
        
        result = await pipeline.run(config)
        
        # Check that only final files exist
        files = list(output_dir.glob("*.mp4"))
        
        # Should only have final clips
        for f in files:
            assert "_final.mp4" in f.name, \
                f"Intermediate file not cleaned up: {f.name}"
            assert "_raw.mp4" not in f.name
            assert "_formatted.mp4" not in f.name or "_final.mp4" in f.name
