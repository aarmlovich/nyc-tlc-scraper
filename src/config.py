"""Configuration management for NYC TLC data scraper."""

import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

import yaml

logger = logging.getLogger(__name__)


class Config:
    """Configuration manager with YAML file support."""

    DEFAULT_CONFIG = {
        "data_dir": "data",
        "scraper": {
            "base_url": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
            "timeout": 30,
        },
        "downloader": {
            "max_retries": 3,
            "timeout": 30,
            "chunk_size": 8192,
            "verify_ssl": True,
        },
        "storage": {
            "validate_parquet": True,
            "cleanup_missing": True,
        },
        "filters": {
            "trip_types": None,  # None means all types
            "years": None,  # None means all years
            "months": None,  # None means all months
        },
    }

    def __init__(self, config_file: Optional[Path] = None):
        """Initialize configuration.

        Args:
            config_file: Path to YAML configuration file. If None, uses defaults.
        """
        self.config = self.DEFAULT_CONFIG.copy()

        if config_file and config_file.exists():
            self.load_from_file(config_file)
        elif config_file:
            logger.warning(f"Config file not found: {config_file}, using defaults")

    def load_from_file(self, config_file: Path):
        """Load configuration from YAML file.

        Args:
            config_file: Path to YAML configuration file
        """
        try:
            with open(config_file, "r") as f:
                file_config = yaml.safe_load(f) or {}

            # Merge with defaults (deep merge for nested dicts)
            self.config = self._merge_dicts(self.DEFAULT_CONFIG, file_config)
            logger.info(f"Loaded configuration from {config_file}")

        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML config file: {e}")
            raise
        except IOError as e:
            logger.error(f"Error reading config file: {e}")
            raise

    def _merge_dicts(self, default: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries.

        Args:
            default: Default dictionary
            override: Override dictionary

        Returns:
            Merged dictionary
        """
        result = default.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_dicts(result[key], value)
            else:
                result[key] = value
        return result

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key (supports dot notation).

        Args:
            key: Configuration key (e.g., "downloader.max_retries")
            default: Default value if key not found

        Returns:
            Configuration value
        """
        keys = key.split(".")
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def get_data_dir(self) -> Path:
        """Get data directory path.

        Returns:
            Path to data directory
        """
        return Path(self.get("data_dir", "data"))

    def get_scraper_config(self) -> Dict:
        """Get scraper configuration.

        Returns:
            Scraper configuration dictionary
        """
        return self.get("scraper", {})

    def get_downloader_config(self) -> Dict:
        """Get downloader configuration.

        Returns:
            Downloader configuration dictionary
        """
        return self.get("downloader", {})

    def get_storage_config(self) -> Dict:
        """Get storage configuration.

        Returns:
            Storage configuration dictionary
        """
        return self.get("storage", {})

    def get_filters(self) -> Dict:
        """Get filter configuration.

        Returns:
            Filter configuration dictionary
        """
        return self.get("filters", {})

    def to_dict(self) -> Dict:
        """Convert configuration to dictionary.

        Returns:
            Configuration as dictionary
        """
        return self.config.copy()


def create_example_config(config_file: Path):
    """Create an example configuration file.

    Args:
        config_file: Path where to create the example config file
    """
    example_config = {
        "data_dir": "data",
        "scraper": {
            "base_url": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
            "timeout": 30,
        },
        "downloader": {
            "max_retries": 3,
            "timeout": 30,
            "chunk_size": 8192,
            "verify_ssl": True,
        },
        "storage": {
            "validate_parquet": True,
            "cleanup_missing": True,
        },
        "filters": {
            # Uncomment and modify to filter downloads
            # "trip_types": ["yellow", "green"],
            # "years": ["2024", "2025"],
            # "months": ["01", "02", "03"],
        },
    }

    with open(config_file, "w") as f:
        yaml.dump(example_config, f, default_flow_style=False, sort_keys=False)

    logger.info(f"Created example configuration file: {config_file}")

