# Трекер финансов — бэкенд

## Запуск локально (Docker)

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000 (docs: http://localhost:8000/docs)
- PostgreSQL: localhost:5432 (finance/finance)
- Миграции применяются автоматически при старте контейнера (`alembic upgrade head`).

## Запуск без Docker

Нужен Python 3.10+ и PostgreSQL:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # указать свой DATABASE_URL
alembic upgrade head
uvicorn app.main:app --reload
```

## Тесты

Создайте отдельную пустую PostgreSQL БД. Примените к ней миграции, указав
её URL в `DATABASE_URL`, затем задайте тот же URL в
`FINANCE_TEST_DATABASE_URL` и запустите тесты. После каждого теста таблицы
пользователей, операций и категорий в тестовой БД очищаются.

```bash
python -m alembic upgrade head
python -m pytest
```


## Измерение производительности

На отдельной тестовой PostgreSQL БД примените миграции и укажите её URL через
FINANCE_TEST_DATABASE_URL. Запустите python -m scripts.benchmark_api.
Скрипт создаёт двух пользователей по 10 000 операций, выполняет по 30 запросов
списка, итогов, статистики и категорий через FastAPI TestClient и выводит JSON
с медианой, p95 и максимумом. Созданные им пользователи удаляются по завершении.
Метрика описывает локальный API с БД и не включает задержку внешней сети.
