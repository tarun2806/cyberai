"""
Configuration Loader Module
Loads and provides access to YAML configuration files.
"""
import yaml
import os
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

class ConfigLoader:
    """
    Singleton class to load and manage application configuration from YAML files.
    Provides easy access to configuration values with dot-notation path support.
    """
    _instance = None
    _configs: Dict[str, Any] = {}
    _loaded = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigLoader, cls).__new__(cls)
            cls._instance._load_all()
        return cls._instance
    
    def _load_all(self):
        """Load all configuration files from the config directory."""
        if self._loaded:
            return
            
        try:
            # Get config directory path
            config_dir = os.path.dirname(os.path.abspath(__file__))
            
            # List of configuration files to load
            config_files = ['thresholds', 'models', 'system']
            
            for config_name in config_files:
                config_path = os.path.join(config_dir, f"{config_name}.yaml")
                
                if os.path.exists(config_path):
                    try:
                        with open(config_path, 'r') as f:
                            self._configs[config_name] = yaml.safe_load(f) or {}
                        logger.info(f"✓ Loaded configuration: {config_name}.yaml")
                    except Exception as e:
                        logger.error(f"✗ Failed to load {config_name}.yaml: {e}")
                        self._configs[config_name] = {}
                else:
                    logger.warning(f"⚠ Configuration file not found: {config_path}")
                    self._configs[config_name] = {}
            
            self._loaded = True
            logger.info(f"Configuration loading complete. Loaded {len([c for c in self._configs.values() if c])} config files.")
            
        except Exception as e:
            logger.error(f"Failed to load configurations: {e}", exc_info=True)
            self._configs = {}
    
    def get(self, config_name: str, key_path: Optional[str] = None, default: Any = None) -> Any:
        """
        Get configuration value(s).
        
        Args:
            config_name: Name of the config file (e.g., 'thresholds', 'models', 'system')
            key_path: Dot-separated path to nested value (e.g., 'severity_levels.critical.min_score')
            default: Default value if key not found
            
        Returns:
            Configuration value or entire config dict if key_path is None
            
        Examples:
            config.get('thresholds', 'severity_levels.critical.min_score')
            config.get('system', 'performance.max_concurrent_requests', 100)
            config.get('models', 'ensemble_weights')  # Returns entire dict
        """
        if config_name not in self._configs:
            logger.warning(f"Configuration '{config_name}' not found. Available: {list(self._configs.keys())}")
            return default
        
        config = self._configs[config_name]
        
        if key_path is None:
            return config
        
        # Navigate through nested keys
        keys = key_path.split('.')
        current = config
        
        try:
            for key in keys:
                if isinstance(current, dict) and key in current:
                    current = current[key]
                else:
                    logger.debug(f"Key path '{key_path}' not found in '{config_name}'. Returning default.")
                    return default
            return current
        except (TypeError, AttributeError) as e:
            logger.warning(f"Error accessing key path '{key_path}' in '{config_name}': {e}")
            return default
    
    def reload(self):
        """Reload all configuration files (useful for hot-reloading in development)."""
        self._loaded = False
        self._configs = {}
        self._load_all()
        logger.info("Configurations reloaded.")
    
    def get_threshold(self, severity_level: str, threshold_type: str = 'max_score', default: int = 0) -> int:
        """Convenience method to get severity threshold values."""
        return self.get('thresholds', f'severity_levels.{severity_level.lower()}.{threshold_type}', default)
    
    def get_model_threshold(self, model_type: str, threshold_level: str, default: float = 0.5) -> float:
        """Convenience method to get model-specific thresholds."""
        return self.get('thresholds', f'model_thresholds.{model_type}.{threshold_level}', default)
    
    def get_ensemble_weight(self, score_type: str, default: float = 0.0) -> float:
        """Convenience method to get ensemble weights."""
        return self.get('models', f'ensemble_weights.{score_type}', default)
    
    def get_system_config(self, key_path: str, default: Any = None) -> Any:
        """Convenience method to get system configuration."""
        return self.get('system', key_path, default)


# Global instance accessor
_config_loader_instance: Optional[ConfigLoader] = None

def get_config() -> ConfigLoader:
    """Get the global configuration loader instance."""
    global _config_loader_instance
    if _config_loader_instance is None:
        _config_loader_instance = ConfigLoader()
    return _config_loader_instance
