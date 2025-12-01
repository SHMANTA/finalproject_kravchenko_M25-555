import argparse
from ..core.usecases import UseCases
from ..core.exceptions import ValidationError, AuthError, CurrencyNotFoundError, ApiRequestError, InsufficientFundsError
from ..core.currencies import get_supported_codes
from valutatrade_hub.parser_service.config import ParserConfig
from valutatrade_hub.parser_service.api_clients import CoinGeckoClient, ExchangeRateApiClient
from valutatrade_hub.parser_service.storage import Storage
from valutatrade_hub.parser_service.updater import RatesUpdater


uc = UseCases()

def build_parser():
    parser = argparse.ArgumentParser(prog="valutatrade", add_help=False)
    sub = parser.add_subparsers(dest='cmd')

    reg = sub.add_parser('register')
    reg.add_argument('--username', required=True)
    reg.add_argument('--password', required=True)

    login = sub.add_parser('login')
    login.add_argument('--username', required=True)
    login.add_argument('--password', required=True)

    show = sub.add_parser('show-portfolio')
    show.add_argument('--base', default=None)

    buy = sub.add_parser('buy')
    buy.add_argument('--currency', required=True)
    buy.add_argument('--amount', type=float, required=True)

    sell = sub.add_parser('sell')
    sell.add_argument('--currency', required=True)
    sell.add_argument('--amount', type=float, required=True)

    rate = sub.add_parser('get-rate')
    rate.add_argument('--from', dest='frm', required=True)
    rate.add_argument('--to', dest='to', required=True)
    
    up = sub.add_parser('update-rates')
    up.add_argument('--source', choices=['coingecko', 'exchangerate', 'all'], default='all')

    show_r = sub.add_parser('show-rates')
    show_r.add_argument('--currency')
    show_r.add_argument('--top', type=int)

    _ = sub.add_parser('help')
    _ = sub.add_parser('exit')

    return parser

def execute_command(argv, parser):
    try:
        args = parser.parse_args(argv)
        
        if args.cmd == 'register':
            uid = uc.register(args.username, args.password)
            print(f"Пользователь '{args.username}' зарегистрирован (id={uid}).")
        elif args.cmd == 'login':
            user = uc.login(args.username, args.password)
            print(f"Вы вошли как '{user.username}'")
        elif args.cmd == 'show-portfolio':
            res = uc.show_portfolio(args.base)
            port = res['portfolio']
            base = res['base']
            print(f"Портфель пользователя '{uc._current_user.username}' (база: {base}):")
            if not port.wallets:
                print('Кошельков нет.')
            else:
                for c, w in port.wallets.items():
                    print(f"- {c}: {w.balance:.4f}")
                print('---------------------------------')
                print(f"ИТОГО: {res['total']:.2f} {base}")
        elif args.cmd == 'buy':
            r = uc.buy(args.currency, args.amount)
            print(f"Покупка выполнена: {args.amount:.4f} {args.currency.upper()}")
            if r.get('estimated_cost_usd') is not None:
                print(f"Оценочная стоимость покупки: {r['estimated_cost_usd']:.2f} USD")
            print(f"Изменение: {r['before']:.4f} → {r['after']:.4f} {args.currency.upper()}")
        elif args.cmd == 'sell':
            r = uc.sell(args.currency, args.amount)
            print(f"Продажа выполнена: {args.amount:.4f} {args.currency.upper()}")
            if r.get('estimated_revenue_usd') is not None:
                print(f"Оценочная выручка: {r['estimated_revenue_usd']:.2f} USD")
            print(f"Изменение: {r['before']:.4f} → {r['after']:.4f} {args.currency.upper()}")
        elif args.cmd == 'get-rate':
            r = uc.get_rate(args.frm, args.to)
            print(f"Курс {args.frm}→{args.to}: {r['rate']} (обновлено: {r.get('updated_at')})")
        elif args.cmd == 'update-rates':
            config = ParserConfig()
            if args.source == 'all':
                clients = [CoinGeckoClient(config), ExchangeRateApiClient(config)]
            elif args.source == 'coingecko':
                clients = [CoinGeckoClient(config)]
            else:
                clients = [ExchangeRateApiClient(config)]

            storage = Storage(config)
            updater = RatesUpdater(clients, storage)

            print("Обновление курсов...")
            updater.run_update()
            print("Готово! Курсы сохранены в локальный кеш.")
        elif args.cmd == 'show-rates':
            config = ParserConfig()
            storage = Storage(config)
            data = storage.load_rates()

            if not data.get('pairs'):
                print("Локальный кеш пуст. Выполните 'update-rates'")
                return True

            pairs = data['pairs']

            if args.currency:
                pairs = {
                    k: v for k, v in pairs.items()
                    if k.startswith(args.currency.upper())
                }
                if not pairs:
                    print(f"Курс '{args.currency}' не найден.")
                    return True

            if args.top:
                pairs = dict(sorted(pairs.items(), key=lambda x: x[1]['rate'], reverse=True)[:args.top])

            print(f"Rates (updated {data['last_refresh']}):")
            for pair, info in pairs.items():
                print(f"- {pair}: {info['rate']} ({info['source']})")
        elif args.cmd == 'help' or args.cmd is None:
            print("Доступные команды:")
            print(" register --username NAME --password PASS")
            print(" login --username NAME --password PASS")
            print(" show-portfolio [--base USD]")
            print(" buy --currency CUR --amount X")
            print(" sell --currency CUR --amount X")
            print(" get-rate --from CUR1 --to CUR2")
            print(" update-rates [--source all|coingecko|exchangerate]")
            print(" show-rates [--currency USD] [--top 10]")
            print(" help")
            print(" exit")
        elif args.cmd == 'exit':
            return False
        else:
            print("Неизвестная команда. Введите 'help'")

    except CurrencyNotFoundError as e:
        print(e)
        print('Поддерживаемые коды:', ', '.join(get_supported_codes()))
    except InsufficientFundsError as e:
        print(e)
    except ApiRequestError as e:
        print(e)
        print('Повторите попытку позже.')
    except AuthError as e:
        print('Ошибка авторизации:', e)
    except ValidationError as e:
        print('Ошибка:', e)
    except SystemExit:
        pass
    except Exception as e:
        print('Неожиданная ошибка:', e)

    return True

def main():
    parser = build_parser()
    print("ValutaTrade REPL. Введите 'help' для списка команд.")
    while True:
        try:
            raw = input('> ').strip()
        except (EOFError, KeyboardInterrupt):
            print("Выход.")
            break

        if not raw:
            continue

        argv = raw.split()
        if not execute_command(argv, parser):
            break
