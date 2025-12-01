from __future__ import annotations
import functools
import logging
from datetime import datetime, timezone
from typing import Callable

actions_logger = logging.getLogger('valutatrade.actions')


def _iso_now():
    return datetime.now(timezone.utc).isoformat()


def log_action(action: str, verbose: bool = False):
    """
    Записывает в лог попытку выполнить действие.
    """
    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            ctx = {}
            try:
                for a in args:
                    if hasattr(a, 'user_id'):
                        ctx['user_id'] = getattr(a, 'user_id')
                    if hasattr(a, 'username'):
                        ctx['username'] = getattr(a, 'username')
                ctx.update({k: v for k, v in kwargs.items() if k in ('currency', 'currency_code', 'amount', 'base', 'rate')})
            except Exception:
                ctx = {}
            start = _iso_now()
            try:
                result = func(*args, **kwargs)
                record = {
                    'timestamp': start,
                    'action': action,
                    'result': 'OK',
                    **ctx
                }
                if verbose:
                    record['detail'] = str(result)
                actions_logger.info(_fmt(record))
                return result
            except Exception as e:
                record = {
                    'timestamp': start,
                    'action': action,
                    'result': 'ERROR',
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                    **ctx
                }
                actions_logger.exception(_fmt(record))
                raise
        return wrapper
    return decorator


def _fmt(d: dict) -> str:
    parts = [f"{k}={v}" for k, v in d.items()]
    return ' '.join(parts)