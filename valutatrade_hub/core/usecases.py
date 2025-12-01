from __future__ import annotations
from .models import User, Portfolio
from .exceptions import ValidationError, AuthError, CurrencyNotFoundError, ApiRequestError
from ..infra.database import db
from ..infra.settings import settings
from .currencies import get_currency
from .utils import convert_amount
from ..decorators import log_action
from datetime import datetime, timezone
import hashlib
import secrets


class UseCases:
    def __init__(self):
        self._db = db
        self._settings = settings
        self._current_user: User | None = None

    def _find_user_record(self, username: str):
        users = self._db.load_users()
        for u in users:
            if u.get('username') == username:
                return u
        return None

    @log_action('REGISTER', verbose=False)
    def register(self, username: str, password: str) -> int:
        username = username.strip()
        if not username:
            raise ValidationError('Имя пользователя не может быть пустым')
        if len(password) < 4:
            raise ValidationError('Пароль должен быть не короче 4 символов')
        users = self._db.load_users()
        if any(u.get('username') == username for u in users):
            raise ValidationError(f"Имя пользователя '{username}' уже занято")
        new_id = 1 + max((u.get('user_id', 0) for u in users), default=0)
        salt = secrets.token_hex(8)
        hashed = hashlib.sha256((password + salt).encode('utf-8')).hexdigest()
        rec = {'user_id': new_id, 'username': username, 'hashed_password': hashed, 'salt': salt, 'registration_date': datetime.now(timezone.utc).isoformat()}
        users.append(rec)
        self._db.save_users(users)

        portfolios = self._db.load_portfolios()
        portfolios.append({'user_id': new_id, 'wallets': {}})
        self._db.save_portfolios(portfolios)
        return new_id

    @log_action('LOGIN', verbose=False)
    def login(self, username: str, password: str) -> User:
        rec = self._find_user_record(username)
        if not rec:
            raise AuthError(f"Пользователь '{username}' не найден")
        user = User(rec['user_id'], rec['username'], rec['hashed_password'], rec['salt'], rec['registration_date'])
        if not user.verify_password(password):
            raise AuthError('Неверный пароль')
        self._current_user = user
        return user

    def logout(self):
        self._current_user = None

    def _get_portfolio_record(self, user_id: int):
        portfolios = self._db.load_portfolios()
        for p in portfolios:
            if p.get('user_id') == user_id:
                return p

        rec = {'user_id': user_id, 'wallets': {}}
        portfolios.append(rec)
        self._db.save_portfolios(portfolios)
        return rec

    @log_action('BUY', verbose=True)
    def buy(self, currency_code: str, amount: float):
        if not self._current_user:
            raise AuthError('Сначала выполните login')
        if amount <= 0:
            raise ValidationError("'amount' должен быть положительным числом")
        try:
            cur = get_currency(currency_code)
        except CurrencyNotFoundError:
            raise
        rec = self._get_portfolio_record(self._current_user.user_id)
        port = Portfolio(rec['user_id'], rec.get('wallets'))
        code = cur.code
        if not port.get_wallet(code):
            port.add_currency(code)
        wallet = port.get_wallet(code)
        before = wallet.balance
        wallet.deposit(amount)
        after = wallet.balance

        rec['wallets'] = {c: {'balance': w.balance} for c, w in port.wallets.items()}
        portfolios = self._db.load_portfolios()

        for i, p in enumerate(portfolios):
            if p.get('user_id') == rec['user_id']:
                portfolios[i] = rec
                break
        self._db.save_portfolios(portfolios)

        rates = self._db.load_rates()
        est = convert_amount(amount, code, self._settings.get('DEFAULT_BASE_CURRENCY'), rates)
        return {'wallet': wallet, 'before': before, 'after': after, 'estimated_cost_usd': est}

    @log_action('SELL', verbose=True)
    def sell(self, currency_code: str, amount: float):
        if not self._current_user:
            raise AuthError('Сначала выполните login')
        if amount <= 0:
            raise ValidationError("'amount' должен быть положительным числом")
        try:
            cur = get_currency(currency_code)
        except CurrencyNotFoundError:
            raise
        rec = self._get_portfolio_record(self._current_user.user_id)
        port = Portfolio(rec['user_id'], rec.get('wallets'))
        code = cur.code
        wallet = port.get_wallet(code)
        if not wallet:
            raise ValidationError(f"У вас нет кошелька '{code}'. Добавьте валюту: она создаётся автоматически при первой покупке.")
        before = wallet.balance
        wallet.withdraw(amount)  
        after = wallet.balance

        rec['wallets'] = {c: {'balance': w.balance} for c, w in port.wallets.items()}
        portfolios = self._db.load_portfolios()
        for i, p in enumerate(portfolios):
            if p.get('user_id') == rec['user_id']:
                portfolios[i] = rec
                break
        self._db.save_portfolios(portfolios)
        rates = self._db.load_rates()
        est_rev = convert_amount(amount, code, self._settings.get('DEFAULT_BASE_CURRENCY'), rates)
        return {'wallet': wallet, 'before': before, 'after': after, 'estimated_revenue_usd': est_rev}

    def show_portfolio(self, base: str | None = None):
        if not self._current_user:
            raise AuthError('Сначала выполните login')
        rec = self._get_portfolio_record(self._current_user.user_id)
        port = Portfolio(rec['user_id'], rec.get('wallets'))
        rates = self._db.load_rates()
        total = port.get_total_value(base_currency=base or self._settings.get('DEFAULT_BASE_CURRENCY'), exchange_rates=rates)
        return {'portfolio': port, 'total': total, 'base': base or self._settings.get('DEFAULT_BASE_CURRENCY')}

    def get_rate(self, frm: str, to: str):
        try:
            get_currency(frm)
        except CurrencyNotFoundError:
            raise
        try:
            get_currency(to)
        except CurrencyNotFoundError:
            raise
        rates = self._db.load_rates()

        import datetime
        last = rates.get('last_refresh')
        ttl = int(self._settings.get('RATES_TTL_SECONDS', 300))
        now = datetime.datetime.utcnow()
        if last:
            try:
                then = datetime.datetime.fromisoformat(last)
                delta = (now - then).total_seconds()
                if delta > ttl:
                    try:
                        rates = self._db.fetch_and_update_rates()
                    except Exception as e:
                        raise ApiRequestError(str(e))
        
            except ValueError:
                try:
                    rates = self._db.fetch_and_update_rates()
                except Exception as e:
                    raise ApiRequestError(str(e))
        else:
            try:
                rates = self._db.fetch_and_update_rates()
            except Exception as e:
                raise ApiRequestError(str(e))

        pair = f"{frm.upper()}_{to.upper()}"
        rev = f"{to.upper()}_{frm.upper()}"
        if pair in rates and isinstance(rates[pair], dict) and 'rate' in rates[pair]:
            return {'rate': rates[pair]['rate'], 'updated_at': rates[pair].get('updated_at', rates.get('last_refresh'))}
        if rev in rates and isinstance(rates[rev], dict) and 'rate' in rates[rev]:
            r = rates[rev]['rate']
            return {'rate': 1.0 / r, 'updated_at': rates[rev].get('updated_at', rates.get('last_refresh'))}
        raise ValidationError(f'Курс {frm}→{to} недоступен. Повторите попытку позже.')

