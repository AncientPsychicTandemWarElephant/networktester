"""
Configuration for AI Validation Module
Handles API settings, rate limiting, and caching configuration
"""

import os
from typing import Optional, Dict, Any
from dataclasses import dataclass, field
from datetime import timedelta


@dataclass
class AIValidationConfig:
    """Configuration for AI-based visual validation"""
    
    # Claude API Configuration
    claude_api_key: Optional[str] = field(default_factory=lambda: os.getenv('CLAUDE_API_KEY'))
    claude_api_url: str = "https://api.anthropic.com/v1/messages"
    claude_model: str = "claude-3-sonnet-20240229"  # Vision-capable model
    claude_max_tokens: int = 1024
    claude_temperature: float = 0.0  # For consistent validation results
    
    # Rate Limiting Configuration
    rate_limit_requests_per_minute: int = 50
    rate_limit_cooldown_seconds: float = 1.0
    rate_limit_burst_size: int = 10
    
    # Caching Configuration
    enable_cache: bool = True
    cache_ttl_seconds: int = 3600  # 1 hour
    cache_max_size: int = 1000  # Maximum number of cached results
    cache_directory: str = field(default_factory=lambda: os.path.join(
        os.path.expanduser("~"), ".wintestlab", "ai_cache"
    ))
    
    # Fallback Configuration (Local CV)
    enable_cv_fallback: bool = True
    cv_confidence_threshold: float = 0.8
    cv_template_matching_threshold: float = 0.85
    
    # Request Configuration
    request_timeout_seconds: float = 30.0
    max_retries: int = 3
    retry_backoff_factor: float = 2.0
    
    # Image Processing Configuration
    max_image_size_mb: float = 5.0
    jpeg_quality: int = 85  # For compression before sending
    supported_formats: tuple = ('.png', '.jpg', '.jpeg', '.bmp', '.gif')
    
    # Validation Configuration
    default_visual_tolerance: float = 0.95  # 95% similarity threshold
    element_detection_confidence: float = 0.9
    layout_deviation_threshold: int = 10  # pixels
    
    def __post_init__(self):
        """Validate configuration after initialization"""
        if self.enable_cache and not os.path.exists(self.cache_directory):
            os.makedirs(self.cache_directory, exist_ok=True)
            
        if not self.claude_api_key and not self.enable_cv_fallback:
            raise ValueError(
                "Either CLAUDE_API_KEY must be set or enable_cv_fallback must be True"
            )
    
    @classmethod
    def from_env(cls) -> 'AIValidationConfig':
        """Create configuration from environment variables"""
        config_dict = {}
        
        # Map environment variables to config fields
        env_mapping = {
            'CLAUDE_API_KEY': 'claude_api_key',
            'CLAUDE_API_URL': 'claude_api_url',
            'CLAUDE_MODEL': 'claude_model',
            'AI_RATE_LIMIT_RPM': 'rate_limit_requests_per_minute',
            'AI_CACHE_ENABLED': 'enable_cache',
            'AI_CACHE_TTL': 'cache_ttl_seconds',
            'AI_CV_FALLBACK': 'enable_cv_fallback',
            'AI_REQUEST_TIMEOUT': 'request_timeout_seconds',
            'AI_MAX_RETRIES': 'max_retries',
            'AI_VISUAL_TOLERANCE': 'default_visual_tolerance',
        }
        
        for env_var, config_field in env_mapping.items():
            value = os.getenv(env_var)
            if value is not None:
                # Convert to appropriate type
                if config_field in ['enable_cache', 'enable_cv_fallback']:
                    config_dict[config_field] = value.lower() in ['true', '1', 'yes']
                elif config_field in ['rate_limit_requests_per_minute', 'cache_ttl_seconds', 
                                    'max_retries']:
                    config_dict[config_field] = int(value)
                elif config_field in ['request_timeout_seconds', 'default_visual_tolerance']:
                    config_dict[config_field] = float(value)
                else:
                    config_dict[config_field] = value
        
        return cls(**config_dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'claude_api_key': '***' if self.claude_api_key else None,  # Hide API key
            'claude_api_url': self.claude_api_url,
            'claude_model': self.claude_model,
            'claude_max_tokens': self.claude_max_tokens,
            'claude_temperature': self.claude_temperature,
            'rate_limit_requests_per_minute': self.rate_limit_requests_per_minute,
            'rate_limit_cooldown_seconds': self.rate_limit_cooldown_seconds,
            'enable_cache': self.enable_cache,
            'cache_ttl_seconds': self.cache_ttl_seconds,
            'cache_directory': self.cache_directory,
            'enable_cv_fallback': self.enable_cv_fallback,
            'cv_confidence_threshold': self.cv_confidence_threshold,
            'request_timeout_seconds': self.request_timeout_seconds,
            'max_retries': self.max_retries,
            'default_visual_tolerance': self.default_visual_tolerance,
        }


# Default configuration instance
default_config = AIValidationConfig()