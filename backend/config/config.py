"""
CareerOS - Config Loader
Sprint 1
"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv
from backend.utils.logger import get_logger

logger = get_logger(__name__)

CONFIG_PATH = Path(__file__).parent / "config.yaml"
ENV_PATH = Path(__file__).parent.parent.parent / ".env"


class Config:

    def __init__(self):
        load_dotenv(ENV_PATH)
        self._data = self._load_yaml()

    def _load_yaml(self) -> dict:
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, "r") as f:
                    return yaml.safe_load(f) or {}
            except Exception as e:
                logger.error(f"Config load error: {e}")
        return {}

    @property
    def sources(self) -> dict:
        return self._data.get("sources", {
            "internshala": True,
            "remoteok": True,
            "wellfound": True,
        })

    @property
    def filters(self) -> dict:
        return self._data.get("filters", {})

    @property
    def request_timeout(self) -> int:
        return int(os.getenv("REQUEST_TIMEOUT", 20))

    @property
    def user_agent(self) -> str:
        return os.getenv("USER_AGENT", "CareerOS/1.0")

    @property
    def log_level(self) -> str:
        return os.getenv("LOG_LEVEL", "INFO")
