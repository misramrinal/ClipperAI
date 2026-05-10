"""Configuration manager for Clipper"""

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
from typing import Dict, Optional
from pathlib import Path
import yaml
import os


class APIConfig(BaseSettings):
    """API configuration"""
    groq_api_key: str = Field(..., description="Groq API key")
    whisper_model: str = Field(default="base", description="Whisper model size")
    whisper_device: str = Field(default="cpu", description="Device for Whisper (cpu/cuda)")
    whisper_compute_type: str = Field(default="int8", description="Compute type for Whisper")
    groq_model: str = Field(default="llama-3.3-70b-versatile", description="Groq model name")
    max_retries: int = Field(default=3, ge=1)
    timeout: int = Field(default=60, ge=10)

    class Config:
        env_prefix = ""
        env_file = ".env"
        extra = "ignore"


class DefaultsConfig(BaseModel):
    """Default settings"""
    platform: str = "instagram"
    clip_count: int = Field(default=5, ge=1, le=20)
    min_duration: int = Field(default=15, ge=10)
    max_duration: int = Field(default=60, ge=15)
    quality_threshold: float = Field(default=70.0, ge=0, le=100)
    output_dir: str = "./output"


class MetricWeights(BaseModel):
    """Metric weights for scoring"""
    virality: float = Field(default=0.25, ge=0, le=1)
    completeness: float = Field(default=0.15, ge=0, le=1)
    engagement: float = Field(default=0.25, ge=0, le=1)
    content_density: float = Field(default=0.15, ge=0, le=1)
    trend_alignment: float = Field(default=0.15, ge=0, le=1)
    audio_quality: float = Field(default=0.05, ge=0, le=1)


class PlatformConfig(BaseModel):
    """Platform-specific configuration"""
    aspect_ratio: str = "9:16"
    max_duration: int = 60
    captions_required: bool = True
    metric_weights: MetricWeights = Field(default_factory=MetricWeights)


class AgentConfigItem(BaseModel):
    """Individual agent configuration"""
    model: str = "gemini-1.5-flash"
    temperature: float = Field(default=0.5, ge=0, le=1)
    max_tokens: int = Field(default=2000, ge=100)


class AgentConfig(BaseModel):
    """Agent configurations"""
    orchestrator: AgentConfigItem = Field(default_factory=lambda: AgentConfigItem(temperature=0.3, max_tokens=4000))
    analysis: AgentConfigItem = Field(default_factory=lambda: AgentConfigItem(temperature=0.5, max_tokens=2000))
    proposal: AgentConfigItem = Field(default_factory=lambda: AgentConfigItem(temperature=0.7, max_tokens=3000))
    qa: AgentConfigItem = Field(default_factory=lambda: AgentConfigItem(temperature=0.2, max_tokens=2000))


class ProcessingConfig(BaseModel):
    """Processing configuration"""
    cache_transcripts: bool = True
    cache_dir: str = "~/.clipper/cache"
    parallel_agents: bool = True
    padding_seconds: float = Field(default=0.5, ge=0)
    video_bitrate: str = "5000k"
    audio_bitrate: str = "192k"


class ClipperConfig(BaseModel):
    """Complete Clipper configuration"""
    api: APIConfig
    defaults: DefaultsConfig = Field(default_factory=DefaultsConfig)
    platforms: Dict[str, PlatformConfig] = Field(default_factory=dict)
    agents: AgentConfig = Field(default_factory=AgentConfig)
    processing: ProcessingConfig = Field(default_factory=ProcessingConfig)


class ConfigManager:
    """Manages configuration loading and access"""
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize configuration manager
        
        Args:
            config_path: Optional path to config file. If None, uses default locations.
        """
        self.config_path = config_path or self._get_default_config_path()
        self.config = self._load_config()
    
    def _get_default_config_path(self) -> Optional[Path]:
        """Get default config file path"""
        # Check current directory
        local_config = Path("clipper.yaml")
        if local_config.exists():
            return local_config
        
        # Check user home directory
        home_config = Path.home() / ".clipper" / "config.yaml"
        if home_config.exists():
            return home_config
        
        return None
    
    def _load_config(self) -> ClipperConfig:
        """Load and validate configuration"""
        # Start with defaults
        config_dict = {}
        
        # Load from file if exists
        if self.config_path and self.config_path.exists():
            with open(self.config_path, 'r') as f:
                file_config = yaml.safe_load(f)
                if file_config:
                    config_dict.update(file_config)
        
        # Load API config from environment/file
        try:
            api_config = APIConfig()
        except Exception as e:
            # If no API key in env, check config file
            if 'api' in config_dict and 'gemini_api_key' in config_dict['api']:
                api_config = APIConfig(**config_dict['api'])
            else:
                raise ConfigurationError(f"Failed to load API configuration: {e}")
        
        config_dict['api'] = api_config
        
        # Apply default platforms if not specified
        if 'platforms' not in config_dict:
            config_dict['platforms'] = self._get_default_platforms()
        
        return ClipperConfig(**config_dict)
    
    def _get_default_platforms(self) -> Dict[str, PlatformConfig]:
        """Get default platform configurations"""
        return {
            "instagram": PlatformConfig(
                aspect_ratio="9:16",
                max_duration=90,
                captions_required=True,
                metric_weights=MetricWeights(
                    virality=0.25,
                    completeness=0.15,
                    engagement=0.25,
                    content_density=0.15,
                    trend_alignment=0.15,
                    audio_quality=0.05
                )
            ),
            "youtube": PlatformConfig(
                aspect_ratio="9:16",
                max_duration=60,
                captions_required=False,
                metric_weights=MetricWeights(
                    virality=0.15,
                    completeness=0.25,
                    engagement=0.20,
                    content_density=0.25,
                    trend_alignment=0.10,
                    audio_quality=0.05
                )
            ),
            "tiktok": PlatformConfig(
                aspect_ratio="9:16",
                max_duration=60,
                captions_required=True,
                metric_weights=MetricWeights(
                    virality=0.30,
                    completeness=0.10,
                    engagement=0.25,
                    content_density=0.10,
                    trend_alignment=0.20,
                    audio_quality=0.05
                )
            )
        }
    
    def get_api_config(self) -> APIConfig:
        """Get API configuration"""
        return self.config.api
    
    def get_platform_config(self, platform: str) -> PlatformConfig:
        """Get platform-specific configuration"""
        if platform not in self.config.platforms:
            raise ConfigurationError(f"Unknown platform: {platform}")
        return self.config.platforms[platform]
    
    def get_defaults(self) -> DefaultsConfig:
        """Get default settings"""
        return self.config.defaults
    
    def get_agent_config(self, agent_type: str) -> AgentConfigItem:
        """Get agent-specific configuration"""
        return getattr(self.config.agents, agent_type)


# Import after class definitions
from ..core.exceptions import ConfigurationError
