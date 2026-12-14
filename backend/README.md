# Бэкенд финансового трекера

Python 3.10+, FastAPI, SQLAlchemy 2, PostgreSQL 16, Alembic. Версия API — v1,
метаданные приложения — 1.0.0. Весь продукт запускается через корневой
[Compose](../README.md); ниже описан отдельный сервер для разработки.

## Локальный запуск

Из каталога `backend` создать окружение:

```sh
python -m venv .venv
```

На Windows использовать `.venv\Scripts\python.exe`, на Linux — `.venv/bin/python`.
В командах ниже `python` означает интерпретатор этого окружения:

```sh
python -m pip install -r requirements.txt
python -m scripts.init_env
```

В `.env` задать `DATABASE_URL` существующей PostgreSQL БД. Либо из этого
каталога поднять выделенную БД: `docker compose up -d db`. Она использует
`POSTGRES_PASSWORD` из локального `.env` и порт 5432. Если нужен другой порт,
задать `DB_PORT` в `.env` и тот же порт в `DATABASE_URL`.

```sh
python -m alembic upgrade head
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Swagger: http://localhost:8000/docs. `GET /health` проверяет процесс;
`GET /ready` — соединение с БД (200 при готовности, 503 при недоступности).
API и БД в отдельных контейнерах: `docker compose up -d --build` из `backend`.
Не запускать одновременно с корневым Compose на тех же портах.

## Конфигурация

| Переменная | Значение |
| --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://user:password@host:port/database` |
| `JWT_SECRET_KEY` | Обязательный случайный секрет, минимум 32 символа |
| `JWT_ALGORITHM` | Только `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | По умолчанию 30, допустимо 1–60 |
| `CORS_ORIGINS` | JSON-массив адресов UI; по умолчанию localhost/127.0.0.1:5500 |

Старый `change-me` не принимается. `scripts.init_env` генерирует значения
через `secrets` и сохраняет существующую конфигурацию. При смене JWT-секрета
старые токены перестают действовать; потребуется повторный вход.
За пределами локального стенда API и UI обслуживаются через HTTPS.

## Миграции и администратор

```sh
python -m alembic current
python -m alembic upgrade head
python -m scripts.create_admin admin
```

Имя: 3–50 символов, латиница, цифры, `_` и `-`. Новый пароль: минимум 8
символов, максимум 72 байта UTF-8. Если аккаунт существует, CLI повышает
его роль, сохраняя пароль. Аргумент `-p` предназначен для автоматизированной
тестовой среды; пользовательский пароль вводится по приглашению.

## Тестирование

Тесты очищают таблицы после каждого случая. Использовать отдельную БД,
например `finance_test`, и отдельного тестового пользователя PostgreSQL.
`DATABASE_URL` и `FINANCE_TEST_DATABASE_URL` должны указывать на эту БД.

PowerShell:

```powershell
$env:DATABASE_URL='postgresql+psycopg://test_user:test_password@localhost:5432/finance_test'
$env:FINANCE_TEST_DATABASE_URL=$env:DATABASE_URL
$env:JWT_SECRET_KEY='isolated-test-secret-with-at-least-32-characters'
$env:PYTHONIOENCODING='utf-8'
python -m alembic upgrade head
python -m pytest -q
```

Linux:

```sh
export DATABASE_URL='postgresql+psycopg://test_user:test_password@localhost:5432/finance_test'
export FINANCE_TEST_DATABASE_URL="$DATABASE_URL"
export JWT_SECRET_KEY='isolated-test-secret-with-at-least-32-characters'
python -m alembic upgrade head
python -m pytest -q
```

На отдельной тестовой БД `python -m scripts.benchmark_api` создаёт двух
пользователей по 10 000 операций, делает 3 прогрева и 30 замеров каждого
запроса, выводит JSON с медианой/p95/максимумом и удаляет свои данные.
Измеряется API с БД через TestClient, без задержки внешней сети.
Протокол ошибок, форматы и ограничения — в [api.md](docs/api.md).
