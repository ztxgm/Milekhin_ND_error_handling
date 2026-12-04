from pathlib import Path

from fastapi.testclient import TestClient
from loguru import logger

from app.config import settings
from app.main import app

# raise_server_exceptions=False: неожиданные исключения приходят как ответ 500,
# а не пробрасываются в тест
client = TestClient(app, raise_server_exceptions=False)

INVALID_USER = {
    "username": "a",
    "age": 17,
    "email": "not-email",
    "password": "short",
}


def read_log() -> str:
    logger.complete()  # дождаться записи из очереди (enqueue=True)
    path = Path(settings.log_file)
    return path.read_text(encoding="utf-8") if path.exists() else ""


def test_custom_exception_a():
    response = client.get("/test/a/-5")
    assert response.status_code == 409
    assert response.json()["error_type"] == "CustomAError"


def test_custom_exception_b():
    response = client.get("/test/b/200")
    assert response.status_code == 404
    assert response.json()["error_type"] == "CustomBError"


def test_validation_error_problem_details():
    response = client.post("/users/register", json=INVALID_USER)
    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["title"] == "Validation Error"
    assert body["instance"] == "/users/register"
    assert any(error["field"] == "body.age" for error in body["errors"])


def test_unexpected_exception():
    response = client.get("/test/boom")
    assert response.status_code == 500
    assert response.json()["error_type"] == "InternalServerError"
    assert "Unexpected internal error" not in response.text  # детали не утекают клиенту


def test_http_exception():
    response = client.get("/test/forbidden")
    assert response.status_code == 403
    assert response.json()["error_type"] == "HTTPException"


def test_request_id_header():
    response = client.get("/test/a/-5", headers={"X-Request-ID": "pytest-id-1"})
    assert response.headers["X-Request-ID"] == "pytest-id-1"
    assert "X-Request-ID" in client.get("/").headers


def test_errors_are_written_to_log_file():
    client.get("/test/boom", headers={"X-Request-ID": "pytest-log-check-001"})
    assert "pytest-log-check-001" in read_log()


def test_password_is_masked_in_log_file():
    secret = "Zz9!uniqueSecret"
    client.post(
        "/users/register",
        json={
            "username": "alice",
            "age": 17,  # невалидный возраст, чтобы вызвать ошибку и запись в лог
            "email": "alice@example.com",
            "password": secret,
        },
    )
    log = read_log()
    assert "/users/register" in log
    assert secret not in log
