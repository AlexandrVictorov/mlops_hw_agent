## Домашняя работа 3 по MLops
# Студент: Викторов Александр Евгеньевич

TG: a_victorov

## Запуск

Требуются Docker Desktop с WSL integration, Docker Compose, GNU Make, curl, Python 3.12 и uv. На Windows команды Make выполняются в Ubuntu WSL из корня проекта. Сохраните существующие `pyproject.toml`, `uv.lock`, `src/mlops/__init__.py` и исходные данные в `src/data/`. Для нового клона эти файлы должны быть в Git. Архив является обновлением существующего проекта.

1. Создайте `.env` из `.env.example` (если файла ещё нет). Заполните API_KEY_YANDEX, MODEL_NAME (полный gpt:// URI), YANDEX_CLOUD_FOLDER. Задайте локальные пароли PostgreSQL. Не публикуйте `.env` и старый `init.sql`.
2. Выполните `uv run python src/tools/setup_tokens.py` (генерирует токены для четырёх учебных пользователей и внутренний ключ).
3. В Ubuntu выполните:

```bash
make up && make health && make seed && make test
```

Первый запуск скачивает CPU PyTorch и модель эмбеддингов; требуется интернет и несколько ГБ диска. `make seed` переиндексирует корпус и актуальную память; существующие обращения сохраняются. Не используйте `make clean` при наличии нужных данных. Bootstrap SQL создаёт роли из переменных окружения без файла с паролями. При обновлении существующей БД пароли должны совпадать с ранее созданными ролями.

## Интерфейс

`make cli` — консоль Alice. `/proposal` показывает предложение; `/confirm ID` подтверждает конкретное предложение; `/quit` завершает CLI. Swagger: http://localhost:8000/docs и http://localhost:8001/docs. Jaeger: http://localhost:16686. Авторизация — Bearer TOKEN_ALICE / TOKEN_ANTON / TOKEN_OLGA / TOKEN_BORIS из `.env`. POST `/memory` принимает key, value, deleted. POST `/message` принимает text, session, config, idempotency_key. SSE события status, text, done, error. Текущая версия передаёт готовый текст, а не дельты провайдера; TTFT отражает первый выданный текст, не TTFT модели.

## Эксперименты

```bash
make eval CONFIG=baseline
make eval CONFIG=candidate
make load CONFIG=baseline CONCURRENCY=1
make load CONFIG=baseline CONCURRENCY=4
make load CONFIG=baseline CONCURRENCY=8
```

Команды расходуют квоту Yandex Cloud. Результаты JSONL сохраняются в корне. Оценочный скрипт текущей версии поддерживает только сценарии из сообщений; остальные помечает not_run. Нагрузочный скрипт выдаёт отдельные измерения, включая прогрев. Не считать not_run успехом. Для сдачи необходимо завершить недостающие сценарии, ручную оценку фактов, изоляцию состояния и анализ результатов. Гипотеза: BM25 улучшит поиск точных терминов без снижения качества ответов. Предварительные критерии: отсутствие утечек/дубликатов/неподтверждённых записей; recall@5 не ниже baseline; p95 не выше baseline более чем на 20%. Решение о выпуске пока не принято.

## Переключение и откат

```bash
make up CONFIG=candidate
make health
make up CONFIG=baseline
make health
```

По умолчанию используется конфигурация из окружения, запрос может явно выбрать baseline/candidate. PostgreSQL volume сохраняется. `make down` останавливает сервисы, `make clean` удаляет данные и кэш модели. `make logs`, `make ps` — диагностика.

## Результаты выполнения работы

Файлы тестов в корне проекта: 

eval-baseline.jsonl

eval-candidate.jsonl

Результаты кастомных 12 сценариев:

custom-baseline.jsonl

custom-candidate.jsonl

Результаты запросов нагрузочного тестирования:

load-baseline-1.jsonl

load-baseline-4.jsonl

load-baseline-8.jsonl

Итоги описаны в итоговом отчете: src\reports\REPORT.md

Трассера из Jaeger: src\reports\traces-1797081376233.json

