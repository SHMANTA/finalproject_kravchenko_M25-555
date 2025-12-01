# finalproject_kravchenko_m25-555 — Валютный кошелёк (CLI-приложение)

# Описание проекта
Этот проект представляет собой консольное приложение, имитирующее работу мультивалютного кошелька.
Пользователь может зарегистрироваться, авторизоваться, управлять своим балансам, покупать/продавать валюту, просматривать историю транзакций и обращаться к сервису актуальных курсов валют.

## Структура каталогов
finalproject_kravchenko_m25-555/
│  
├── data/
│    ├── users.json          
│    ├── portfolios.json       
│    ├── rates.json              
│    └── exchange_rates.json                 
├── valutatrade_hub/
│    ├── __init__.py
│    ├── logging_config.py         
│    ├── decorators.py            
│    ├── core/
│    │    ├── __init__.py
│    │    ├── currencies.py         
│    │    ├── exceptions.py         
│    │    ├── models.py           
│    │    ├── usecases.py          
│    │    └── utils.py             
│    ├── infra/
│    │    ├─ __init__.py
│    │    ├── settings.py           
│    │    └── database.py          
│    ├── parser_service/
│    │    ├── __init__.py
│    │    ├── config.py             
│    │    ├── api_clients.py        
│    │    ├── updater.py            
│    │    ├── storage.py            
│    │    └── scheduler.py          
│    └── cli/
│         ├─ __init__.py
│         └─ interface.py     
│
├── main.py
├── Makefile
├── poetry.lock
├── pyproject.toml
├── README.md
└── .gitignore               

## Демонстрация
[![asciicast](https://asciinema.org/a/F071moJoKiozDWMhagkFeD04V.svg)](https://asciinema.org/a/F071moJoKiozDWMhagkFeD04V)


---

### Установка зависимостей:
```bash
make install
```

### Запуск программы:
```bash
make project
```

### Сборка пакета:
```bash
make build
```

### Тестовая публикация:
```bash
make publish
```

### Линтер:
```bash
make lint

Поддерживаемые команды:

* register --username NAME --password PASS
* login --username NAME --password PASS
* show-portfolio [--base USD]
* buy --currency CUR --amount X
* sell --currency CUR --amount X
* get-rate --from CUR1 --to CUR2
* update-rates [--source all|coingecko|exchangerate]
* show-rates [--currency USD] [--top 10]
* help
* exit
