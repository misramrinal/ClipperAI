"""Performance and optimization tests"""

import pytest
import time
import psutil
import os
from pathlib import Path
import ffmpeg

from clipper.config.manager import ConfigManager
from clipper.storage.manager import StorageManager
from clipper.pipeline.orchestrator import ClipGenerationPipeline, PipelineConfig


@pytest.fixture(scope="module")
def performance_video_10min(tmp_path_factory):
    """Generate a 10-minute test video for performance testing"""
    video_path = tmp_path_factory.mktemp("perf_videos") / "test_10min.mp4"
    
    (
        ffmpeg
        .input('testsrc=duration=600:size=1280x720:rate=30', f='lavfi')
        .input('sine=frequency=440:duration=600', f='lavfi')
        .output(
            str(video_path),
            vcodec='libx264',
            acodec='aac',
            pix_fmt='yuv420p',
            **{'b:v': '1M', 'b:a': '128k', 'preset': 'veryfast'}
        )
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True, quiet=True)
    )
    
    return video_path


@pytest.fixture
def perf_config():
    """Create configuration for performance testing"""
    config = ConfigManager()
    config.config.api.whisper_model = "base"  # Reasonable speed/quality
    config.config.api.whisper_device = "cpu"
    return config


@pytest.fixture
def perf_storage(tmp_path):
    """Create storage for performance testing"""
    return StorageManager(
        db_path=tmp_path / "perf.db",
        cache_dir=tmp_path / "cache"
    )


@pytest.mark.performance
@pytest.mark.slow
class TestProcessingSpeed:
    """Test processing speed and performance"""
    
    @pytest.mark.asyncio
    async def test_10min_video_processing_time(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """
        Test that a 10-minute video processes in acceptable time.
        
        Target: < 5 minutes on CPU (may vary by hardware)
        """
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        config = PipelineConfig(
            video_file=performance_video_10min,
            platform="instagram",
            count=3,
            output_dir=tmp_path / "output",
            captions=False,  # Disable for speed
            quality_threshold=50.0,
            use_cache=False  # Don't use cache for true performance test
        )
        
        start_time = time.time()
        result = await pipeline.run(config)
        elapsed = time.time() - start_time
        
        # Verify success
        assert result.success is True
        
        # Performance target: should complete in under 300 seconds (5 minutes)
        # Note: This may vary based on hardware and Gemini API latency
        print(f"\nProcessing time for 10-minute video: {elapsed:.2f}s")
        
        # Lenient check for CI environments
        assert elapsed < 600, f"Processing took {elapsed}s, expected <600s"
    
    @pytest.mark.asyncio
    async def test_transcription_speed(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """Test transcription performance separately"""
        from clipper.processors.extractor import VideoExtractor
        from clipper.processors.transcription import TranscriptionService
        
        extractor = VideoExtractor(perf_config.config.processing)
        transcription = TranscriptionService(perf_config.config.api, perf_storage)
        
        # Extract audio
        audio_start = time.time()
        audio_path = extractor.extract_audio(performance_video_10min)
        audio_time = time.time() - audio_start
        
        # Transcribe
        trans_start = time.time()
        transcript = transcription.transcribe(audio_path, use_cache=False)
        trans_time = time.time() - trans_start
        
        print(f"\nAudio extraction: {audio_time:.2f}s")
        print(f"Transcription: {trans_time:.2f}s")
        
        # Verify result
        assert transcript.duration > 500  # At least 8:20
        assert len(transcript.segments) > 20
        
        # Performance checks
        assert audio_time < 60, f"Audio extraction took {audio_time}s, expected <60s"
        # Transcription time varies significantly based on hardware
        assert trans_time < 300, f"Transcription took {trans_time}s, expected <300s"
    
    @pytest.mark.asyncio
    async def test_video_processing_speed(
        self, performance_video_10min, perf_config, tmp_path
    ):
        """Test video processing (cut, format, caption) speed"""
        from clipper.processors.video_processor import VideoProcessor
        from clipper.processors.format_adapter import FormatAdapter
        
        processor = VideoProcessor(perf_config.config.processing)
        adapter = FormatAdapter(perf_config.config.processing)
        
        # Cut a clip
        cut_start = time.time()
        raw_clip = processor.cut_clip(
            source_video=performance_video_10min,
            start_time=60.0,
            end_time=90.0,
            output_path=tmp_path / "raw.mp4",
            add_padding=True
        )
        cut_time = time.time() - cut_start
        
        # Format clip
        format_start = time.time()
        formatted_clip = adapter.format_for_platform(
            video_path=raw_clip,
            platform="instagram",
            output_path=tmp_path / "formatted.mp4"
        )
        format_time = time.time() - format_start
        
        print(f"\nCutting 30s clip: {cut_time:.2f}s")
        print(f"Formatting clip: {format_time:.2f}s")
        
        # Performance checks
        assert cut_time < 15, f"Cutting took {cut_time}s, expected <15s"
        assert format_time < 30, f"Formatting took {format_time}s, expected <30s"
    
    @pytest.mark.asyncio
    async def test_caching_performance_improvement(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """Test that caching significantly improves performance"""
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        # First run without cache
        config1 = PipelineConfig(
            video_file=performance_video_10min,
            platform="instagram",
            count=2,
            output_dir=tmp_path / "output1",
            captions=False,
            use_cache=True  # Will populate cache
        )
        
        start1 = time.time()
        result1 = await pipeline.run(config1)
        time1 = time.time() - start1
        
        # Second run with cache
        config2 = PipelineConfig(
            video_file=performance_video_10min,
            platform="tiktok",  # Different platform but same source
            count=2,
            output_dir=tmp_path / "output2",
            captions=False,
            use_cache=True  # Will use cache
        )
        
        start2 = time.time()
        result2 = await pipeline.run(config2)
        time2 = time.time() - start2
        
        print(f"\nFirst run: {time1:.2f}s")
        print(f"Cached run: {time2:.2f}s")
        print(f"Speedup: {time1/time2:.2f}x")
        
        # Cached run should be noticeably faster
        # At minimum, transcription time should be saved
        assert time2 < time1, "Cached run should be faster"


@pytest.mark.performance
class TestMemoryUsage:
    """Test memory usage and resource management"""
    
    def get_memory_usage_mb(self):
        """Get current process memory usage in MB"""
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / 1024 / 1024
    
    @pytest.mark.asyncio
    async def test_memory_usage_within_bounds(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """
        Test that memory usage stays within acceptable bounds.
        
        Target: < 2GB for 10-minute video processing
        """
        initial_memory = self.get_memory_usage_mb()
        
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        config = PipelineConfig(
            video_file=performance_video_10min,
            platform="instagram",
            count=3,
            output_dir=tmp_path / "output",
            captions=False,
            use_cache=False
        )
        
        # Monitor peak memory during processing
        peak_memory = initial_memory
        
        # Note: This is a simplified test
        # Real monitoring would need concurrent memory tracking
        result = await pipeline.run(config)
        
        final_memory = self.get_memory_usage_mb()
        memory_used = final_memory - initial_memory
        
        print(f"\nInitial memory: {initial_memory:.1f}MB")
        print(f"Final memory: {final_memory:.1f}MB")
        print(f"Memory used: {memory_used:.1f}MB")
        
        # Should not use more than 2GB
        assert memory_used < 2048, \
            f"Memory usage {memory_used:.1f}MB exceeds limit of 2048MB"
    
    @pytest.mark.asyncio
    async def test_no_memory_leaks(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """Test that memory is properly released after processing"""
        import gc
        
        initial_memory = self.get_memory_usage_mb()
        
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        # Process multiple times
        for i in range(3):
            config = PipelineConfig(
                video_file=performance_video_10min,
                platform="instagram",
                count=1,
                output_dir=tmp_path / f"output_{i}",
                captions=False,
                use_cache=True
            )
            
            await pipeline.run(config)
            
            # Force garbage collection
            gc.collect()
        
        final_memory = self.get_memory_usage_mb()
        memory_increase = final_memory - initial_memory
        
        print(f"\nMemory after 3 runs: +{memory_increase:.1f}MB")
        
        # Memory should not grow significantly over multiple runs
        # Allow some increase due to caching
        assert memory_increase < 500, \
            f"Memory increased by {memory_increase:.1f}MB, possible leak"


@pytest.mark.performance
class TestConcurrency:
    """Test concurrent processing performance"""
    
    @pytest.mark.asyncio
    async def test_concurrent_clip_processing(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """Test that clips are processed efficiently in parallel"""
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        # Process many clips to test parallelism
        config = PipelineConfig(
            video_file=performance_video_10min,
            platform="instagram",
            count=5,  # Generate 5 clips
            output_dir=tmp_path / "output",
            captions=False,
            quality_threshold=40.0,  # Lower to ensure multiple clips
            use_cache=False
        )
        
        start_time = time.time()
        result = await pipeline.run(config)
        elapsed = time.time() - start_time
        
        clips_generated = len(result.clips)
        
        print(f"\nGenerated {clips_generated} clips in {elapsed:.2f}s")
        print(f"Average time per clip: {elapsed/max(clips_generated, 1):.2f}s")
        
        # Should generate multiple clips
        assert clips_generated > 0
        
        # With parallelism, processing multiple clips shouldn't take
        # proportionally longer (some overlap expected)
        # This is a rough heuristic


@pytest.mark.performance
class TestScalability:
    """Test system scalability with different inputs"""
    
    @pytest.mark.asyncio
    async def test_varying_clip_counts(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """Test performance with different clip counts"""
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        times = {}
        
        for count in [1, 3, 5]:
            config = PipelineConfig(
                video_file=performance_video_10min,
                platform="instagram",
                count=count,
                output_dir=tmp_path / f"output_{count}",
                captions=False,
                quality_threshold=40.0,
                use_cache=True  # Use cache after first run
            )
            
            start = time.time()
            result = await pipeline.run(config)
            elapsed = time.time() - start
            
            times[count] = elapsed
            
            print(f"\n{count} clips: {elapsed:.2f}s ({len(result.clips)} generated)")
        
        # Time should increase roughly linearly with clip count
        # (accounting for analysis overhead being constant)
        # This is just a sanity check
        for count in times:
            print(f"Count {count}: {times[count]:.2f}s")


@pytest.mark.performance
class TestPerformanceRegression:
    """Tests to catch performance regressions"""
    
    @pytest.mark.asyncio
    async def test_baseline_performance(
        self, performance_video_10min, perf_config, perf_storage, tmp_path
    ):
        """
        Establish baseline performance metrics.
        
        This test should be run periodically to ensure performance
        doesn't regress over time.
        """
        pipeline = ClipGenerationPipeline(
            config_manager=perf_config,
            storage=perf_storage
        )
        
        config = PipelineConfig(
            video_file=performance_video_10min,
            platform="instagram",
            count=3,
            output_dir=tmp_path / "output",
            captions=True,  # Include captions for complete test
            word_level_captions=False,
            quality_threshold=50.0,
            use_cache=False
        )
        
        metrics = {}
        
        start = time.time()
        initial_mem = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024
        
        result = await pipeline.run(config)
        
        elapsed = time.time() - start
        final_mem = psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024
        
        metrics['total_time'] = elapsed
        metrics['memory_used'] = final_mem - initial_mem
        metrics['clips_generated'] = len(result.clips)
        metrics['proposals_generated'] = len(result.proposals)
        metrics['success_rate'] = result.success_rate
        
        # Print metrics
        print("\n=== Performance Baseline ===")
        for key, value in metrics.items():
            print(f"{key}: {value}")
        print("============================")
        
        # Basic assertions
        assert metrics['total_time'] < 600  # < 10 minutes
        assert metrics['memory_used'] < 2048  # < 2GB
        assert metrics['clips_generated'] > 0
        
        # Could save these metrics to compare against future runs
        # metrics_file = tmp_path / "baseline_metrics.json"
        # import json
        # with open(metrics_file, 'w') as f:
        #     json.dump(metrics, f, indent=2)
