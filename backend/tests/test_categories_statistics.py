from datetime import date

import pytest
from fastapi.testclient import TestClient
from app.core.config import get_settings
from app.core.db import SessionLocal
from app.main import app
from app.models import User
from test_mvp import account


def test_category_crud_preserves_operations_and_owners():
    with TestClient(app) as client:
        _, headers = account(client, "category_owner")
        _, other = account(client, "category_other")
        endpoint = "/api/v1/categories"
        created = client.post(endpoint, headers=headers, json={"name": "  Учёба  "})
        assert created.status_code == 201
        category = created.json()
        assert category["name"] == "Учёба"
        assert client.post(endpoint, headers=headers, json={"name": "Учёба"}).status_code == 409
        assert client.post(endpoint, headers=other, json={"name": "Учёба"}).status_code == 201
        for name in ("", "   ", "x" * 101):
            assert client.post(endpoint, headers=headers, json={"name": name}).status_code == 422
        assert client.post(endpoint, headers=headers, json={"name": None}).status_code == 422
        assert client.post(endpoint, headers=headers, json={"name": " " + "x" * 100 + " "}).status_code == 201
        target = f"{endpoint}/{category['id']}"
        assert client.patch(target, headers=other, json={"name": "Other"}).status_code == 404
        assert client.delete(target, headers=other).status_code == 404
        assert client.patch(target, headers=headers, json={"name": "Книги"}).json()["name"] == "Книги"
        assert client.patch(target, headers=headers, json={"name": "Продукты"}).status_code == 409
        response = client.post("/api/v1/operations", headers=headers, json={
            "type": "expense", "amount": "12.30", "category_id": category["id"], "date": date.today().isoformat(),
        })
        assert response.status_code == 201, response.text
        assert client.delete(target, headers=headers).status_code == 204
        assert client.delete(target, headers=headers).status_code == 404
        operation = client.get("/api/v1/operations", headers=headers).json()["items"][0]
        assert operation["category_id"] is None
        assert operation["amount"] == "12.30"
        stats = client.get("/api/v1/statistics/categories", headers=headers).json()
        assert stats["items"] == [{"category_id": None, "name": "Без категории", "amount": "12.30", "percent": 100.0}]


def test_category_statistics_filters_rounding_and_isolation():
    with TestClient(app) as client:
        _, headers = account(client, "stats_owner")
        _, other = account(client, "stats_other")
        categories = client.get("/api/v1/categories", headers=headers).json()
        category_ids = [item["id"] for item in categories]
        for category_id, amount, kind, day in [
            (category_ids[0], "0.10", "expense", "2026-11-01"),
            (category_ids[0], "0.20", "expense", "2026-11-30"),
            (category_ids[1], "0.60", "expense", "2026-11-10"),
            (None, "0.10", "expense", "2026-11-10"),
            (None, "10.00", "income", "2026-11-10"),
            (None, "90.00", "expense", "2026-10-31"),
        ]:
            response = client.post("/api/v1/operations", headers=headers, json={
                "type": kind, "amount": amount, "category_id": category_id, "date": day,
            })
            assert response.status_code == 201, response.text
        endpoint = "/api/v1/statistics/categories"
        params = {"date_from": "2026-11-01", "date_to": "2026-11-30"}
        response = client.get(endpoint, headers=headers, params=params)
        assert response.status_code == 200, response.text
        result = response.json()
        assert result["total"] == "1.00"
        assert [x["amount"] for x in result["items"]] == ["0.60", "0.30", "0.10"]
        assert sum(x["percent"] for x in result["items"]) == 100
        assert client.get(endpoint, headers=other, params=params).json()["items"] == []
        assert client.get(endpoint, headers=headers, params={**params, "type": "income"}).json()["total"] == "10.00"
        assert client.get(endpoint, headers=headers, params={"date_from": "2026-12-01", "date_to": "2026-11-01"}).status_code == 400
        assert client.get(endpoint, headers=headers, params={"type": "transfer"}).status_code == 422


@pytest.mark.parametrize("endpoint", ["/api/v1/categories", "/api/v1/statistics/categories", "/api/v1/admin/users", "/api/v1/operations"])
def test_protected_endpoints_reject_bad_tokens(endpoint):
    import jwt
    settings = get_settings()
    tokens = ["not-a-token", jwt.encode({"sub": "1"}, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)]
    for sub in ("-1", "0", "999999999999999999999999", [], None, "abc"):
        tokens.append(jwt.encode({"sub": sub, "exp": 9999999999}, settings.jwt_secret_key, algorithm=settings.jwt_algorithm))
    tokens.append(jwt.encode({"sub": "1", "exp": 9999999999}, "wrong-secret", algorithm="HS256"))
    with TestClient(app) as client:
        # A real id=1 exists, so missing-expiry tokens cannot fail only because
        # their user is absent from the database.
        user_id, headers = account(client, "jwt_existing_user")
        assert user_id == 1
        assert client.get(endpoint, headers=headers).status_code == (403 if "/admin/" in endpoint else 200)
        for token in tokens:
            assert client.get(endpoint, headers={"Authorization": f"Bearer {token}"}).status_code == 401
        assert client.get(endpoint).status_code == 401


def test_admin_authorization_and_deleted_user_token():
    with TestClient(app) as client:
        uid, headers = account(client, "authorization_owner")
        for method, target, payload in [
            ("GET", "/api/v1/admin/users", None),
            ("GET", f"/api/v1/admin/users/{uid}", None),
            ("DELETE", f"/api/v1/admin/users/{uid}", None),
            ("POST", f"/api/v1/admin/users/{uid}/reset-password", {"new_password": "replacement-password"}),
        ]:
            assert client.request(method, target, headers=headers, json=payload).status_code == 403
        with SessionLocal.begin() as db:
            user = db.get(User, uid)
            db.delete(user)
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
