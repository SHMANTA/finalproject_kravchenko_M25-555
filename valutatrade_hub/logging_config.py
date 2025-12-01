from __future__ import annotations
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parents[1] / '..' / 'logs'
LOG_DIR = LOG_DIR.resolve()
LOG_DIR.mkdir(parents=True, exist_ok=True)

ACTION_LOG = LOG_DIR / 'actions.log'
ACTION_LOG.parent.mkdir(parents=True, exist_ok=True)

_formatter = logging.Formatter("%(levelname)s %(asctime)s %(message)s")

def configure_logging(level: int = logging.INFO, rotate_bytes: int = 5_000_000, backup_count: int = 5):
    root = logging.getLogger()
    root.setLevel(level)

    ch = logging.StreamHandler()
    ch.setFormatter(_formatter)
    root.addHandler(ch)

    rh = RotatingFileHandler(ACTION_LOG, maxBytes=rotate_bytes, backupCount=backup_count, encoding='utf-8')
    rh.setFormatter(_formatter)
    rh.setLevel(level)

    actions_logger = logging.getLogger('valutatrade.actions')
    actions_logger.setLevel(level)
    actions_logger.addHandler(rh)
    
    return root

logger = configure_logging()