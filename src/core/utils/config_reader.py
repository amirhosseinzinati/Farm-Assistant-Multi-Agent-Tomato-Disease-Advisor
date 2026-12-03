import os
import yaml
from pathlib import Path
from typing import Dict, Any

from dotenv import load_dotenv

from src.core.errors import ConfigurationError

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class ConfigReader:
    """
    Configuration reader for loading and managing application settings from config.yaml.
    Secrets (API keys) are read from environment variables / .env, never from YAML.
    """

    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigReader, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if self._config is None:
            load_dotenv(PROJECT_ROOT / ".env")
            self._load_config()

    def _load_config(self):
        """Load configuration from config.yaml (or the file named by CONFIG_PATH)."""
        try:
            config_path = Path(os.getenv("CONFIG_PATH", PROJECT_ROOT / "config.yaml"))
            if not config_path.exists():
                raise FileNotFoundError(f"Configuration file not found: {config_path}")
            with open(config_path, "r", encoding="utf-8") as file:
                self._config = yaml.safe_load(file)
        except Exception as e:
            print(f"Error loading configuration: {str(e)}")
            self._config = self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if config.yaml is not available"""
        return {
            "app": {"name": "Farm Assistant API", "version": "1.0.0",
                    "description": "Farm assistant", "environment": "development"},
            "server": {"host": "0.0.0.0", "port": 5000, "debug": False},
            "api": {"prefix": "/api/v1",
                    "cors": {"allow_origins": ["*"], "allow_credentials": False,
                             "allow_methods": ["*"], "allow_headers": ["*"]}},
            "health_check": {"enabled": True, "timeout": 30},
        }

    # ---------- generic access ----------
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation (e.g., 'app.version')"""
        try:
            value = self._config
            for k in key.split("."):
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default

    def resolve_path(self, relative: str) -> Path:
        """Resolve a config path relative to the project root."""
        p = Path(relative)
        return p if p.is_absolute() else PROJECT_ROOT / p

    # ---------- app / server ----------
    def get_app_version(self) -> str:
        return self.get("app.version", "1.0.0")

    def get_app_name(self) -> str:
        return self.get("app.name", "Farm Assistant API")

    def get_app_description(self) -> str:
        return self.get("app.description", "")

    def get_server_host(self) -> str:
        return self.get("server.host", "0.0.0.0")

    def get_server_port(self) -> int:
        return self.get("server.port", 5000)

    def get_api_prefix(self) -> str:
        return self.get("api.prefix", "/api/v1")

    def get_cors_config(self) -> Dict[str, Any]:
        return self.get("api.cors", {})

    def get_health_check_config(self) -> Dict[str, Any]:
        return self.get("health_check", {})

    # ---------- secrets / environment overrides ----------
    def get_openai_api_key(self) -> str:
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise ConfigurationError(
                "OPENAI_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        return key

    def get_llm_base_url(self) -> str:
        return os.getenv("OPENAI_BASE_URL") or self.get("llm.base_url")

    def get_qdrant_host(self) -> str:
        return os.getenv("QDRANT_HOST") or self.get("qdrant.host", "localhost")

    def get_qdrant_port(self) -> int:
        return int(os.getenv("QDRANT_PORT") or self.get("qdrant.port", 6333))

    def reload(self):
        """Reload configuration from file"""
        self._config = None
        self._load_config()

    @property
    def config(self) -> Dict[str, Any]:
        return self._config.copy()
