"""
Configuration management for RAG Knowledge System.
Loads and validates user configuration from YAML files.
"""
import os
import yaml
from pathlib import Path
from typing import Any, Dict
from loguru import logger


class Settings:
    """Application settings manager."""
    
    def __init__(self, config_path: str = None):
        """Initialize settings from config file.
        
        Args:
            config_path: Path to user config file. If None, uses default config.
        """
        self.project_root = Path(__file__).parent.parent.parent
        self.config_dir = self.project_root / "config"
        self.data_dir = self.project_root / "data"
        self.logs_dir = self.project_root / "logs"
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Ensure directories exist
        self._ensure_directories()
        
    def _load_config(self, config_path: str = None) -> Dict[str, Any]:
        """Load configuration from YAML file.
        
        Args:
            config_path: Path to config file. If None, uses default.
            
        Returns:
            Configuration dictionary.
        """
        # Load default config
        default_config_path = self.config_dir / "default_config.yaml"
        
        try:
            with open(default_config_path, 'r') as f:
                config = yaml.safe_load(f)
        except FileNotFoundError:
            raise RuntimeError(f"Default config not found: {default_config_path}")
        except yaml.YAMLError as e:
            raise RuntimeError(f"Error parsing default config: {e}")
        
        # Override with user config if provided
        if config_path:
            user_config_path = Path(config_path)
            if user_config_path.exists():
                try:
                    with open(user_config_path, 'r') as f:
                        user_config = yaml.safe_load(f)
                    config = self._merge_configs(config, user_config)
                except yaml.YAMLError as e:
                    logger.warning(f"Error parsing user config: {e}. Using defaults.")
            else:
                logger.warning(f"User config not found: {config_path}. Using defaults.")
        
        return config
    
    def _merge_configs(self, default: Dict, override: Dict) -> Dict:
        """Recursively merge two configuration dictionaries.
        
        Args:
            default: Default configuration
            override: Override configuration
            
        Returns:
            Merged configuration
        """
        merged = default.copy()
        
        for key, value in override.items():
            if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
                merged[key] = self._merge_configs(merged[key], value)
            else:
                merged[key] = value
                
        return merged
    
    def _ensure_directories(self):
        """Ensure all required directories exist."""
        dirs = [
            self.data_dir,
            self.data_dir / "documents",
            self.data_dir / "processed",
            self.data_dir / "vector_store",
            self.logs_dir,
        ]
        
        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to config value (e.g., 'ollama.chat_model')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
                
        return value
    
    def set(self, key_path: str, value: Any):
        """Set configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to config value
            value: Value to set
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def save(self, path: str = None):
        """Save current configuration to file.
        
        Args:
            path: Path to save config. If None, saves to config/config.yaml
        """
        if path is None:
            path = self.config_dir / "config.yaml"
        else:
            path = Path(path)
        
        try:
            with open(path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False, sort_keys=False)
            logger.info(f"Configuration saved to {path}")
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            raise
    
    @property
    def ollama_base_url(self) -> str:
        """Get Ollama base URL."""
        return self.get('ollama.base_url', 'http://localhost:11434')
    
    @property
    def chat_model(self) -> str:
        """Get chat model name."""
        return self.get('ollama.chat_model', 'llama3.1:8b')
    
    @property
    def embedding_model(self) -> str:
        """Get embedding model name."""
        return self.get('ollama.embedding_model', 'bge-large-en')
    
    @property
    def temperature(self) -> float:
        """Get LLM temperature."""
        return self.get('ollama.temperature', 0.7)
    
    @property
    def vector_store_path(self) -> Path:
        """Get vector store persist directory."""
        persist_dir = self.get('vector_store.persist_directory', './data/vector_store')
        return self.project_root / persist_dir.lstrip('./')
    
    @property
    def collection_name(self) -> str:
        """Get vector store collection name."""
        return self.get('vector_store.collection_name', 'knowledge_base')
    
    @property
    def chunk_size(self) -> int:
        """Get text chunk size."""
        return self.get('chunking.chunk_size', 1000)
    
    @property
    def chunk_overlap(self) -> int:
        """Get text chunk overlap."""
        return self.get('chunking.chunk_overlap', 200)
    
    @property
    def top_k(self) -> int:
        """Get number of documents to retrieve."""
        return self.get('retrieval.top_k', 5)
    
    @property
    def hybrid_search_enabled(self) -> bool:
        """Check if hybrid search is enabled."""
        return self.get('retrieval.hybrid_search', True)
    
    @property
    def web_search_enabled(self) -> bool:
        """Check if web search is enabled."""
        return self.get('web_search.enabled', True)
    
    @property
    def conversational_memory_enabled(self) -> bool:
        """Check if conversational memory is enabled."""
        return self.get('conversational_memory.enabled', True)
    
    @property
    def log_level(self) -> str:
        """Get logging level."""
        return self.get('logging.level', 'INFO')
    
    @property
    def log_file(self) -> Path:
        """Get log file path."""
        log_file = self.get('logging.file', './logs/app.log')
        return self.project_root / log_file.lstrip('./')


# Global settings instance
_settings = None


def get_settings(config_path: str = None) -> Settings:
    """Get or create global settings instance.
    
    Args:
        config_path: Path to config file (only used on first call)
        
    Returns:
        Settings instance
    """
    global _settings
    if _settings is None:
        _settings = Settings(config_path)
    return _settings
