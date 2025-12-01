from __future__ import annotations


class ValutaError(Exception):
    pass


class InsufficientFundsError(ValutaError):
    def __init__(self, code: str, available: float, required: float):
        self.code = code
        self.available = available
        self.required = required
        super().__init__(f"Недостаточно средств: доступно {available} {code}, требуется {required} {code}")


class CurrencyNotFoundError(ValutaError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(f"Неизвестная валюта '{code}'")


class ApiRequestError(ValutaError):
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"Ошибка при обращении к внешнему API: {reason}")


class ValidationError(ValutaError):
    pass


class AuthError(ValutaError):
    pass