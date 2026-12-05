"""Локальное измерение API на отдельной БД из FINANCE_TEST_DATABASE_URL."""
import json
import os
from datetime import date
from decimal import Decimal
from statistics import median
from time import perf_counter
from uuid import uuid4

os.environ["DATABASE_URL"] = os.environ["FINANCE_TEST_DATABASE_URL"]

from fastapi.testclient import TestClient
from sqlalchemy import insert, select, text

from app.core.db import SessionLocal
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Category, Transaction, User


def main():
    user_ids = []
    try:
        with SessionLocal.begin() as db:
            for _ in range(2):
                user = User(username=f"bench_{uuid4().hex[:16]}", password_hash=hash_password("benchmark-password"))
                db.add(user)
                db.flush()
                user_ids.append(user.id)
                category = Category(user_id=user.id, name="Benchmark")
                db.add(category)
                db.flush()
                db.execute(insert(Transaction), [
                    {"user_id": user.id, "category_id": category.id, "amount": Decimal("1.00"),
                     "type": "expense", "date": date.today(), "comment": "benchmark"}
                    for _ in range(10000)
                ])
        with SessionLocal.begin() as db:
            db.execute(text("ANALYZE transactions"))
            indexes = db.scalars(text(
                "SELECT indexname FROM pg_indexes WHERE tablename = 'transactions' ORDER BY indexname"
            )).all()
        headers = {"Authorization": f"Bearer {create_access_token(user_ids[0])}"}
        measurements = {}
        with TestClient(app) as client:
            for endpoint in ("/operations", "/operations/summary", "/statistics/categories", "/categories"):
                for _ in range(3):
                    assert client.get("/api/v1" + endpoint, headers=headers).status_code == 200
                durations = []
                for _ in range(30):
                    start = perf_counter()
                    response = client.get("/api/v1" + endpoint, headers=headers)
                    durations.append((perf_counter() - start) * 1000)
                    assert response.status_code == 200, response.text
                measurements[endpoint] = {
                    "median_ms": round(median(durations), 2),
                    "p95_ms": round(sorted(durations)[28], 2),
                    "max_ms": round(max(durations), 2),
                }
            assert client.get("/api/v1/operations", headers=headers).json()["total"] == 10000
            assert client.get("/api/v1/statistics/categories", headers=headers).json()["total"] == "10000.00"
        print(json.dumps({
            "operations_per_user": 10000, "users": 2, "samples": 30,
            "transport": "FastAPI TestClient, local PostgreSQL",
            "indexes": list(indexes), "measurements": measurements,
        }, ensure_ascii=False, indent=2))
    finally:
        with SessionLocal.begin() as db:
            for user in db.scalars(select(User).where(User.id.in_(user_ids))):
                db.delete(user)


if __name__ == "__main__":
    main()
