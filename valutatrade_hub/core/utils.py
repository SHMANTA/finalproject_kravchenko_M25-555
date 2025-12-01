from __future__ import annotations
from .exceptions import ValidationError, CurrencyNotFoundError
from .currencies import get_currency


def validate_currency_code(code: str) -> str:
    code = (code or '').upper().strip()
    if not code:
        raise ValidationError('currency_code must be non-empty')
    try:
        get_currency(code)
    except CurrencyNotFoundError as _:
        raise 
    return code


def convert_amount(amount: float, frm: str, to: str, rates: dict) -> float | None:
    pair = f"{frm}_{to}"
    rev = f"{to}_{frm}"
    if pair in rates and isinstance(rates[pair], dict) and 'rate' in rates[pair]:
        return amount * float(rates[pair]['rate'])
    if rev in rates and isinstance(rates[rev], dict) and 'rate' in rates[rev]:
        return amount / float(rates[rev]['rate'])
    return None