from __future__ import annotations
from typing import Dict
from ..infra.settings import settings
from .exceptions import ValidationError, InsufficientFundsError
from ..core.utils import validate_currency_code
import secrets
import hashlib


class User:
    def __init__(self, user_id: int, username: str, hashed_password: str, salt: str, registration_date: str):
        self._user_id = int(user_id)
        self._username = username
        self._hashed_password = hashed_password
        self._salt = salt
        self._registration_date = registration_date
        self._validate()

    def _validate(self):
        if not isinstance(self._username, str) or not self._username.strip():
            raise ValidationError('Имя не может быть пустым')

    @property
    def user_id(self):
        return self._user_id

    @property
    def username(self):
        return self._username

    @property
    def registration_date(self):
        return self._registration_date

    def get_user_info(self) -> dict:
        return {'user_id': self._user_id, 'username': self._username, 'registration_date': self._registration_date}

    def verify_password(self, password: str) -> bool:
        return hashlib.sha256((password + self._salt).encode('utf-8')).hexdigest() == self._hashed_password

    def change_password(self, new_password: str):
        if not isinstance(new_password, str) or len(new_password) < 4:
            raise ValidationError('Пароль должен быть не короче 4 символов')
        new_salt = secrets.token_hex(8)
        new_hash = hashlib.sha256((new_password + new_salt).encode('utf-8')).hexdigest()
        self._salt = new_salt
        self._hashed_password = new_hash
        return True


class Wallet:
    def __init__(self, currency_code: str, balance: float = 0.0):
        self._code = validate_currency_code(currency_code)
        if not isinstance(balance, (int, float)):
            raise ValidationError('balance must be numeric')
        if balance < 0:
            raise ValidationError('balance cannot be negative')
        self._balance = float(balance)

    @property
    def currency_code(self) -> str:
        return self._code

    @property
    def balance(self) -> float:
        return self._balance

    @balance.setter
    def balance(self, value: float):
        if not isinstance(value, (int, float)):
            raise ValidationError('balance must be numeric')
        if value < 0:
            raise ValidationError('balance cannot be negative')
        self._balance = float(value)

    def deposit(self, amount: float):
        if amount <= 0:
            raise ValidationError("'amount' должен быть положительным числом")
        self._balance += float(amount)

    def withdraw(self, amount: float):
        if amount <= 0:
            raise ValidationError("'amount' должен быть положительным числом")
        if amount > self._balance:
            raise InsufficientFundsError(self._code, self._balance, amount)
        self._balance -= float(amount)

    def get_balance_info(self) -> dict:
        return {'currency_code': self._code, 'balance': round(self._balance, 8)}


class Portfolio:
    def __init__(self, user_id: int, wallets: Dict[str, dict] | None = None):
        self._user_id = int(user_id)
        self._wallets: Dict[str, Wallet] = {}
        if wallets:
            for code, data in wallets.items():
                bal = data.get('balance', 0.0) if isinstance(data, dict) else 0.0
                try:
                    self._wallets[code.upper()] = Wallet(code.upper(), bal)
                except Exception:
                    # ignore invalid wallet entries
                    continue

    @property
    def user(self):
        return self._user_id

    @property
    def wallets(self) -> Dict[str, Wallet]:
        return dict(self._wallets)

    def add_currency(self, currency_code: str) -> Wallet:
        code = currency_code.upper()
        if code in self._wallets:
            raise ValidationError(f'Кошелек {code} уже существует')
        w = Wallet(code, 0.0)
        self._wallets[code] = w
        return w

    def get_wallet(self, currency_code: str) -> Wallet | None:
        return self._wallets.get(currency_code.upper())

    def get_total_value(self, base_currency: str = None, exchange_rates: dict | None = None) -> float:
        base = (base_currency or settings.get('DEFAULT_BASE_CURRENCY')).upper()
        total = 0.0
        if exchange_rates is None:
            exchange_rates = {}
        for code, wallet in self._wallets.items():
            if code == base:
                total += wallet.balance
                continue
            pair = f"{code}_{base}"
            rate = None
            if pair in exchange_rates and isinstance(exchange_rates[pair], dict):
                rate = exchange_rates[pair].get('rate')
            else:
                rev = f"{base}_{code}"
                if rev in exchange_rates and isinstance(exchange_rates[rev], dict) and exchange_rates[rev].get('rate'):
                    rate = 1.0 / float(exchange_rates[rev]['rate'])
            if rate is None:
                continue
            total += wallet.balance * float(rate)
        return float(total)

    def to_dict(self) -> dict:
        return {'user_id': self._user_id, 'wallets': {c: {'balance': w.balance} for c, w in self._wallets.items()}}