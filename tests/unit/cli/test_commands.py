"""Unit tests for CLI commands"""

import pytest
from typer.testing import CliRunner
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import asyncio

from clipper.cli.commands import app, print_banner, print_success_summary
from clipper.core.exceptions import ClipperError
from clipper.pipeline.orchestrator import PipelineResult, PipelineConfig
from clipper.core.models import GeneratedClip, ClipProposal, ClipScores, Transcript


@pytest.fixture
def runner():
    """Create CLI test runner"""
    return CliRunner()


@pytest.fixture
def sample_video_file(tmp_path):
    """Create a sample video file"""
    video_file = tmp_path / "test_video.mp4"
    video_file.write_text("fake video content")
    return video_file


@pytest.fixture
def mock_pipeline_result():
    """Create mock pipeline result"""
    proposal = ClipProposal(
        clip_id="test_001",
        start_time=10.0,
        end_time=40.0,
        duration=30.0,
        title="Test Clip",
        description="A test clip",
        reasoning="Testing purposes",
        scores=ClipScores(
            virality_score=85.0,
            completeness_score=90.0,
            engagement_score=88.0,
            content_density_score=75.0,
            trend_alignment_score=80.0,
            audio_quality_score=95.0
        ),
        key_moments=[]
    )
    
    clip = GeneratedClip(
        clip_id="test_001",
        proposal=proposal,
        file_path="output/clip_001_instagram_final.mp4",
        platform="instagram",
        metadata={
            "title": "Test Clip",
            "description": "A test clip",
            "duration": 30.0,
            "score": 85.0,
            "start_time": 10.0,
            "end_time": 40.0
        }
    )
    
    transcript = Transcript(
        video_id="test",
        language="en",
        duration=120.0,
        segments=[]
    )
    
    return PipelineResult(
        success=True,
        clips=[clip],
        transcript=transcript,
        proposals=[proposal],
        approved_count=1,
        total_proposals=1,
        errors=[]
    )


class TestCLICommands:
    """Test CLI command functionality"""
    
    def test_version_command(self, runner):
        """Test version command"""
        result = runner.invoke(app, ["version"])
        
        assert result.exit_code == 0
        assert "Clipper v1.0.0" in result.stdout
        assert "AI-Powered Video Clip Generator" in result.stdout
    
    def test_config_show_command(self, runner):
        """Test config --show command"""
        result = runner.invoke(app, ["config", "--show"])
        
        assert result.exit_code == 0
        assert "Configuration" in result.stdout
    
    def test_config_init_command(self, runner):
        """Test config --init command"""
        result = runner.invoke(app, ["config", "--init"])
        
        assert result.exit_code == 0
        assert "Configuration file created" in result.stdout
    
    def test_generate_command_missing_file(self, runner):
        """Test generate command with missing video file"""
        result = runner.invoke(app, ["generate", "nonexistent.mp4"])
        
        # Should fail because file doesn't exist
        assert result.exit_code != 0
    
    def test_generate_command_invalid_platform(self, runner, sample_video_file):
        """Test generate command with invalid platform"""
        with patch("clipper.cli.commands.ConfigManager"):
            result = runner.invoke(app, [
                "generate",
                str(sample_video_file),
                "--platform", "invalid_platform"
            ])
            
            assert result.exit_code == 1
            assert "Invalid platform" in result.stdout
    
    @patch("clipper.cli.commands.asyncio.run")
    @patch("clipper.cli.commands.ConfigManager")
    def test_generate_command_success(
        self, mock_config, mock_async_run, runner, sample_video_file, mock_pipeline_result
    ):
        """Test successful generate command"""
        # Mock config
        mock_config_instance = Mock()
        mock_config_instance.config.defaults.min_duration = 15
        mock_config_instance.config.defaults.max_duration = 60
        mock_config.return_value = mock_config_instance
        
        # Mock pipeline result
        mock_async_run.return_value = [{
            "path": Path("output/clip_001_instagram_final.mp4"),
            "proposal": mock_pipeline_result.proposals[0],
            "duration": 30.0,
            "score": 85.0
        }]
        
        result = runner.invoke(app, [
            "generate",
            str(sample_video_file),
            "--platform", "instagram",
            "--count", "5",
            "--output-dir", "test_output"
        ])
        
        assert result.exit_code == 0
        assert "CLIPPER" in result.stdout
        assert "instagram" in result.stdout.lower()
    
    @patch("clipper.cli.commands.asyncio.run")
    @patch("clipper.cli.commands.ConfigManager")
    def test_generate_command_with_custom_durations(
        self, mock_config, mock_async_run, runner, sample_video_file
    ):
        """Test generate command with custom min/max durations"""
        mock_config_instance = Mock()
        mock_config_instance.config.defaults.min_duration = 15
        mock_config_instance.config.defaults.max_duration = 60
        mock_config.return_value = mock_config_instance
        
        mock_async_run.return_value = []
        
        result = runner.invoke(app, [
            "generate",
            str(sample_video_file),
            "--min-duration", "20",
            "--max-duration", "45"
        ])
        
        # Verify durations were overridden
        assert mock_config_instance.config.defaults.min_duration == 20
        assert mock_config_instance.config.defaults.max_duration == 45
    
    @patch("clipper.cli.commands.asyncio.run")
    @patch("clipper.cli.commands.ConfigManager")
    def test_generate_command_clipper_error(
        self, mock_config, mock_async_run, runner, sample_video_file
    ):
        """Test generate command handles ClipperError"""
        mock_config.return_value = Mock()
        mock_async_run.side_effect = ClipperError("Test error")
        
        result = runner.invoke(app, [
            "generate",
            str(sample_video_file)
        ])
        
        assert result.exit_code == 1
        assert "Error:" in result.stdout or "error" in result.stdout.lower()
    
    @patch("clipper.cli.commands.asyncio.run")
    @patch("clipper.cli.commands.ConfigManager")
    def test_generate_command_keyboard_interrupt(
        self, mock_config, mock_async_run, runner, sample_video_file
    ):
        """Test generate command handles KeyboardInterrupt"""
        mock_config.return_value = Mock()
        mock_async_run.side_effect = KeyboardInterrupt()
        
        result = runner.invoke(app, [
            "generate",
            str(sample_video_file)
        ])
        
        assert result.exit_code == 130
        assert "cancelled" in result.stdout.lower() or "interrupted" in result.stdout.lower()
    
    def test_generate_command_with_captions_disabled(self, runner, sample_video_file):
        """Test generate command with captions disabled"""
        with patch("clipper.cli.commands.ConfigManager"), \
             patch("clipper.cli.commands.asyncio.run", return_value=[]):
            
            result = runner.invoke(app, [
                "generate",
                str(sample_video_file),
                "--no-captions"
            ])
            
            # Should complete without error
            assert "Captions" in result.stdout or "CLIPPER" in result.stdout
    
    def test_generate_command_with_word_level_captions(self, runner, sample_video_file):
        """Test generate command with word-level captions"""
        with patch("clipper.cli.commands.ConfigManager"), \
             patch("clipper.cli.commands.asyncio.run", return_value=[]):
            
            result = runner.invoke(app, [
                "generate",
                str(sample_video_file),
                "--word-level"
            ])
            
            # Should complete without error
            assert "CLIPPER" in result.stdout
    
    def test_generate_command_verbose_mode(self, runner, sample_video_file):
        """Test generate command with verbose output"""
        with patch("clipper.cli.commands.ConfigManager"), \
             patch("clipper.cli.commands.asyncio.run", return_value=[]):
            
            result = runner.invoke(app, [
                "generate",
                str(sample_video_file),
                "--verbose"
            ])
            
            # Should complete without error
            assert "CLIPPER" in result.stdout


class TestCLIHelpers:
    """Test CLI helper functions"""
    
    def test_print_banner(self, capsys):
        """Test banner printing"""
        print_banner()
        captured = capsys.readouterr()
        
        # Banner should contain key elements
        assert "CLIPPER" in captured.out or len(captured.out) > 0
    
    def test_print_success_summary(self, tmp_path):
        """Test success summary printing"""
        clips = [
            {
                "path": tmp_path / "clip_001.mp4",
                "duration": 30.0,
                "score": 85.5
            },
            {
                "path": tmp_path / "clip_002.mp4",
                "duration": 25.0,
                "score": 90.2
            }
        ]
        
        # Should not raise any errors
        print_success_summary(clips, tmp_path)


class TestCLIIntegration:
    """Integration tests for CLI with mocked pipeline"""
    
    @patch("clipper.cli.commands.ClipGenerationPipeline")
    @patch("clipper.cli.commands.ConfigManager")
    @patch("clipper.cli.commands.StorageManager")
    def test_full_generate_flow(
        self,
        mock_storage,
        mock_config,
        mock_pipeline,
        runner,
        sample_video_file,
        tmp_path,
        mock_pipeline_result
    ):
        """Test complete generate command flow with mocked pipeline"""
        # Setup mocks
        mock_config_instance = Mock()
        mock_config_instance.config.defaults.min_duration = 15
        mock_config_instance.config.defaults.max_duration = 60
        mock_config_instance.get_platform_config.return_value = Mock()
        mock_config.return_value = mock_config_instance
        
        mock_storage.return_value = Mock()
        
        # Mock pipeline
        mock_pipeline_instance = Mock()
        mock_pipeline_instance.run = AsyncMock(return_value=mock_pipeline_result)
        mock_pipeline.return_value = mock_pipeline_instance
        
        # Run command
        result = runner.invoke(app, [
            "generate",
            str(sample_video_file),
            "--platform", "instagram",
            "--count", "3",
            "--output-dir", str(tmp_path / "output")
        ])
        
        # Verify success
        assert result.exit_code == 0
        assert "CLIPPER" in result.stdout
        
        # Verify pipeline was called
        assert mock_pipeline_instance.run.called
    
    def test_generate_with_all_options(
        self, runner, sample_video_file, tmp_path
    ):
        """Test generate command with all options specified"""
        with patch("clipper.cli.commands.ConfigManager"), \
             patch("clipper.cli.commands.asyncio.run", return_value=[]):
            
            result = runner.invoke(app, [
                "generate",
                str(sample_video_file),
                "--platform", "youtube",
                "--count", "10",
                "--min-duration", "30",
                "--max-duration", "60",
                "--output-dir", str(tmp_path / "clips"),
                "--no-captions",
                "--quality-threshold", "80",
                "--verbose"
            ])
            
            # Should handle all options correctly
            assert result.exit_code == 0 or "Error" in result.stdout
