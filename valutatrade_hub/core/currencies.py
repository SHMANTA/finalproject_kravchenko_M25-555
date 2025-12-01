from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict
import re
from .exceptions import CurrencyNotFoundError, ValidationError

CODE_RE = re.compile(r'^[A-Z0-9]{2,5}$')


class Currency(ABC):
    """Абстрактный базовый класс валюты.

    Атрибуты (public):
      - name: str
      - code: str (upper-case)
    """

    name: str
    code: str

    def __init__(self, code: str, name: str):
        code = (code or '').upper()
        if not isinstance(name, str) or not name.strip():
            raise ValidationError('name must be non-empty')
        if not CODE_RE.match(code):
            raise ValidationError('code must be 2-5 uppercase alnum characters')
        self.code = code
        self.name = name

    @abstractmethod
    def get_display_info(self) -> str:
        ...


class FiatCurrency(Currency):
    def __init__(self, code: str, name: str, issuing_country: str):
        super().__init__(code, name)
        self.issuing_country = issuing_country

    def get_display_info(self) -> str:
        return f"[FIAT] {self.code} — {self.name} (Issuing: {self.issuing_country})"


class CryptoCurrency(Currency):
    def __init__(self, code: str, name: str, algorithm: str, market_cap: float | None = None):
        super().__init__(code, name)
        self.algorithm = algorithm
        self.market_cap = float(market_cap) if market_cap is not None else None

    def get_display_info(self) -> str:
        mc = f"{self.market_cap:.2e}" if self.market_cap is not None else 'N/A'
        return f"[CRYPTO] {self.code} — {self.name} (Algo: {self.algorithm}, MCAP: {mc})"


_registry: Dict[str, Currency] = {}


def register_currency(cur: Currency):
    _registry[cur.code] = cur


def get_currency(code: str) -> Currency:
    code = (code or '').upper()
    if code in _registry:
        return _registry[code]
    raise CurrencyNotFoundError(code)


def get_supported_codes() -> list[str]:
    return sorted(_registry.keys())


register_currency(FiatCurrency('USD', 'US Dollar', 'United States'))
register_currency(FiatCurrency('EUR', 'Euro', 'Eurozone'))
register_currency(FiatCurrency('RUB', 'Russian Ruble', 'Russian Federation'))
register_currency(CryptoCurrency('BTC', 'Bitcoin', 'SHA-256', 1.12e12))
register_currency(CryptoCurrency('ETH', 'Ethereum', 'Ethash', 4.3e11))