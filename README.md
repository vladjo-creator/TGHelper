# TGHelper

Асинхронный скелет менеджера авторизаций Telegram с поддержкой провайдеров виртуальных номеров.

Ветка init/tgmanager-skeleton — начальная реализация. Содержит:
- базовый интерфейс провайдера (providers/base.py)
- mock-провайдер для тестов (providers/mock_provider.py)
- пример адаптера для HTTP API (providers/example_api.py)
- менеджер задач (manager.py)
- обвязка Telethon с режимом mock (telegram_signin.py)
- sqlite-хранилище (storage.py)
- логгер (logger.py)
- простой CLI (main.py)
- пример конфигурации (config.example.yaml)

Как начать (локально / Termux):
1) Установите Python 3 и pip.
2) pip install -r requirements.txt
3) Скопируйте config.example.yaml → config.yaml и отредактируйте (если нужно установить реальный провайдер или Telethon API ключи).
4) python -m tgmanager.main

Примечание по безопасности: не кладите реальные API-ключи в публичные репозитории.
