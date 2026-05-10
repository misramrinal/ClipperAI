"""Test configuration manager"""

import pytest
from pydantic import ValidationError
import os

from src.clipper.config.manager import (
    ConfigManager,
    APIConfig,
    DefaultsConfig,
    PlatformConfig,
)
from src.clipper.core.exceptions import ConfigurationError


class TestAPIConfig:
    """Test API configuration"""
    
    def test_api_config_from_env(self, monkeypatch):
        """Test configuration loads from environment"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")
        config = APIConfig()
        assert config.gemini_api_key == "test-key-123"
    
    def test_api_config_defaults(self, monkeypatch):
        """Test default values are provided"""
        monkeypatch.setenv("GEMINI_API_KEY", "test-key")
        config = APIConfig()
        assert config.whisper_model == "base"
        assert config.whisper_device == "cpu"
        assert config.gemini_model == "gemini-1.5-flash"


class TestConfigManager:
    """Test ConfigManager"""
    
    def test_config_manager_with_file(self, test_config_file, monkeypatch):
        """Test configuration loads from YAML file"""
        # Ensure no env var interferes
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        
        config = ConfigManager(test_config_file)
        assert config.get_api_config().whisper_model == "tiny"
        assert config.get_api_config().gemini_api_key == "test-api-key"
    
    def test_config_manager_without_file(self, monkeypatch):
        """Test configuration works without file (env only)"""
        monkeypatch.setenv("GEMINI_API_KEY", "env-api-key")
        
        # Use non-existent path
        config = ConfigManager(None)
        assert config.get_api_config().gemini_api_key == "env-api-key"
    
    def test_config_provides_defaults(self, test_config_file):
        """Test default values are provided"""
        config = ConfigManager(test_config_file)
        defaults = config.get_defaults()
        
        assert defaults.platform == "instagram"
        assert defaults.clip_count == 5
        assert defaults.min_duration == 15
        assert defaults.max_duration == 60
    
    def test_platform_config_retrieval(self, test_config_file):
        """Test platform-specific config retrieval"""
        config = ConfigManager(test_config_file)
        
        instagram = config.get_platform_config("instagram")
        assert instagram.aspect_ratio == "9:16"
        assert instagram.max_duration == 90
        
        youtube = config.get_platform_config("youtube")
        assert youtube.max_duration == 60
    
    def test_platform_config_unknown_platform(self, test_config_file):
        """Test error on unknown platform"""
        config = ConfigManager(test_config_file)
        
        with pytest.raises(ConfigurationError):
            config.get_platform_config("unknown_platform")
    
    def test_default_platforms_created(self, test_config_file):
        """Test default platforms are created automatically"""
        config = ConfigManager(test_config_file)
        
        # Should have default platforms
        assert "instagram" in config.config.platforms
        assert "youtube" in config.config.platforms
        assert "tiktok" in config.config.platforms
    
    def test_get_agent_config(self, test_config_file):
        """Test agent configuration retrieval"""
        config = ConfigManager(test_config_file)
        
        orchestrator_config = config.get_agent_config("orchestrator")
        assert orchestrator_config.temperature == 0.3
        assert orchestrator_config.max_tokens == 4000
        
        analysis_config = config.get_agent_config("analysis")
        assert analysis_config.temperature == 0.5


class TestDefaultsConfig:
    """Test DefaultsConfig"""
    
    def test_defaults_validation(self):
        """Test defaults config validation"""
        config = DefaultsConfig(
            platform="instagram",
            clip_count=5,
            min_duration=15,
            max_duration=60,
        )
        assert config.platform == "instagram"
        assert config.clip_count == 5
    
    def test_clip_count_minimum(self):
        """Test clip count must be at least 1"""
        with pytest.raises(ValidationError):
            DefaultsConfig(clip_count=0)
    
    def test_clip_count_maximum(self):
        """Test clip count maximum of 20"""
        with pytest.raises(ValidationError):
            DefaultsConfig(clip_count=25)


class TestPlatformConfig:
    """Test PlatformConfig"""
    
    def test_platform_config_creation(self):
        """Test platform config can be created"""
        config = PlatformConfig(
            aspect_ratio="9:16",
            max_duration=60,
            captions_required=True
        )
        assert config.aspect_ratio == "9:16"
        assert config.captions_required is True
    
    def test_metric_weights_validation(self):
        """Test metric weights must be 0-1"""
        from src.clipper.config.manager import MetricWeights
        
        with pytest.raises(ValidationError):
            MetricWeights(virality=1.5)  # > 1
        
        with pytest.raises(ValidationError):
            MetricWeights(virality=-0.1)  # < 0
