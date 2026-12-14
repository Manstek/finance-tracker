from datetime import date
import json
import os
import subprocess
import sys

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.main import app
from app.core.config import Settings
from app.core.db import get_db
from test_mvp import account


def test_invalid_database_text_and_large_page_return_422():
    with TestClient(app, raise_server_exceptions=False) as client:
        _, headers = account(client, "release_input")
        def post(path, payload):
            return client.post(path, headers={**headers, "Content-Type": "application/json"}, content=json.dumps(payload, ensure_ascii=True))
        for value in ("bad\0text", "bad\ud800text"):
            category = post("/api/v1/categories", {"name": value})
            assert category.status_code == 422, category.text
            operation = post("/api/v1/operations", {
                "type": "expense", "amount": "1.00", "date": date.today().isoformat(), "comment": value,
            })
            assert operation.status_code == 422, operation.text
            registration = post("/api/v1/auth/register", {
                "username": "release_invalid", "password": "valid-test-password", "email": value + "@example.com",
            })
            assert registration.status_code == 422, registration.text
            password = client.post("/api/v1/auth/login", headers={"Content-Type":"application/json"}, content=json.dumps({"username":"release_input", "password":value}, ensure_ascii=True))
            assert password.status_code == (401 if "\0" in value else 422), password.text
        response = client.get("/api/v1/operations", headers=headers, params={"page": 10**40})
        assert response.status_code == 422, response.text
        assert client.get("/api/v1/operations", headers=headers).status_code == 200


def test_invalid_ids_are_rejected_before_database_queries():
    with TestClient(app) as client:
        _, headers = account(client, "release_ids")
        for value in (0, -1, 2147483648, 10**40):
            for method, path, payload in [
                ("DELETE", f"/api/v1/operations/{value}", None),
                ("PATCH", f"/api/v1/operations/{value}", {"amount":"1.00"}),
                ("DELETE", f"/api/v1/categories/{value}", None),
                ("GET", f"/api/v1/operations?category_id={value}", None),
                ("POST", "/api/v1/operations", {"type":"expense", "amount":"1.00", "date":date.today().isoformat(), "category_id":value}),
            ]:
                response = client.request(method, path, headers=headers, json=payload)
                assert response.status_code == 422, response.text


@pytest.mark.parametrize("overrides", [
    {"jwt_secret_key":"change-me"}, {"jwt_secret_key":""}, {"jwt_algorithm":"none"},
    {"access_token_expire_minutes":0}, {"access_token_expire_minutes":61},
])
def test_unsafe_settings_fail_early(overrides):
    values = {"jwt_secret_key":"a-test-secret-at-least-32-characters", **overrides}
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **values)


def test_readiness_and_safe_database_error():
    class Unavailable:
        def execute(self, query):
            raise SQLAlchemyError("private database details")
    with TestClient(app) as client:
        assert client.get("/ready").json() == {"status":"ready"}
        app.dependency_overrides[get_db] = lambda: Unavailable()
        try:
            response = client.get("/ready")
            assert response.status_code == 503
            assert response.json() == {"detail":"База данных недоступна"}
            assert response.headers["Cache-Control"] == "no-store"
            assert client.get("/health").status_code == 200
        finally:
            app.dependency_overrides.pop(get_db)


def test_environment_generator_preserves_existing_file(tmp_path):
    target = tmp_path / ".env"
    command = [sys.executable, "-m", "scripts.init_env", "--output", str(target)]
    first = subprocess.run(command, capture_output=True)
    assert first.returncode == 0
    contents = target.read_text(encoding="utf8")
    values = dict(line.split("=",1) for line in contents.splitlines() if "=" in line)
    assert len(values["JWT_SECRET_KEY"]) >= 32
    assert values["JWT_SECRET_KEY"] != values["POSTGRES_PASSWORD"]
    assert values["JWT_SECRET_KEY"].encode() not in first.stdout + first.stderr
    assert subprocess.run(command, capture_output=True).returncode == 1
    assert target.read_text(encoding="utf8") == contents


def test_admin_cli_rejects_invalid_username():
    for username in ("xx", "x"*51, "<admin>"):
        result = subprocess.run([sys.executable,"-m","scripts.create_admin",username,"-p","local-test-password"], capture_output=True)
        assert result.returncode == 2
