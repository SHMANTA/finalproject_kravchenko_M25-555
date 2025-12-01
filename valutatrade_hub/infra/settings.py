from __future__ import annotations
import json
from pathlib import Path
from typing import Any


class SettingsLoader:
    _instance = None

    def __new__(cls, config_path: str | Path | None = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, config_path: str | Path | None = None):
        if getattr(self, '_initialized', False):
            return
        self._initialized = True
        self.config_path = Path(config_path) if config_path else Path(__file__).resolve().parents[2] / 'data' / 'config.json'
        self._data = self._load_defaults()
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    self._data.update(cfg)
            except Exception:
                pass

    def _load_defaults(self) -> dict:
        basedir = str(Path(__file__).resolve().parents[2] / 'data')
        return {
            'DATA_DIR': basedir,
            'USERS_FILE': Path(basedir) / 'users.json',
            'PORTFOLIOS_FILE': Path(basedir) / 'portfolios.json',
            'RATES_FILE': Path(basedir) / 'rates.json',
            'RATES_TTL_SECONDS': 300,
            'DEFAULT_BASE_CURRENCY': 'USD',
            'LOG_PATH': str(Path(__file__).resolve().parents[2] / 'logs' / 'actions.log')
        }

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def reload(self):
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                    self._data.update(cfg)
            except Exception:
                pass


settings = SettingsLoader()