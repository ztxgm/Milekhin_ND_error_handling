from app.log_rotation import Rotator
import json
import sys
import uuid

from fastapi import Request
from loguru import logger

from app.config import settings

# Чувствительные заголовки и поля тела, которые маскируются в логах
SENSITIVE_HEADERS = {"authorization", "cookie", "set-cookie", "x-api-key"}
SENSITIVE_BODY_FIELDS = {
    "password", "token", "refresh_token", "access_token", "secret", "api_key",
}


def mask_sensitive_data(data, mask: str = "***"):
    """Рекурсивно маскирует чувствительные поля в dict/list."""
    if isinstance(data, dict):
        return {
            key: mask if key.lower() in SENSITIVE_BODY_FIELDS else mask_sensitive_data(value, mask)
            for key, value in data.items()
        }
    if isinstance(data, list):
        return [mask_sensitive_data(item, mask) for item in data]
    return data


def mask_headers(headers: dict) -> dict:
    """Маскирует значения чувствительных заголовков."""
    return {
        key: "***" if key.lower() in SENSITIVE_HEADERS else value
        for key, value in headers.items()
    }


def setup_logging():
    logger.remove()
    logger.configure(extra={"request_id": "-"})

    # Консоль: формат для разработки
    logger.add(
        sys.stdout,
        format=(
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | "
            "{name}:{function}:{line} | {extra[request_id]} | {message}"
        ),
        level=settings.log_level,
        colorize=True,
    )

    # Файл: JSON, ротация раз в сутки, хранение 7 дней, сжатие
    logger.add(
        settings.log_file,
        rotation=Rotator(size_bytes=10 * 1024 * 1024).should_rotate,  # 10 МБ + раз в сутки
        retention="7 days",
        compression="gz",
        serialize=True,
        level="ERROR",
        enqueue=True,
    )


# Инициализируем логгер при импорте
setup_logging()


def get_request_id(request: Request) -> str:
    """ID запроса: из request.state, из заголовка X-Request-ID или новый."""
    request_id = getattr(request.state, "request_id", None)
    if not request_id:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
    return request_id


async def get_request_body(request: Request, max_bytes: int = 2048) -> str:
    """Тело запроса; при превышении размера содержимое не логируется."""
    try:
        body = await request.body()
        if len(body) > max_bytes:
            return f"[TRUNCATED: {len(body)} bytes]"
        return body.decode("utf-8", errors="replace")
    except Exception:
        return "[UNABLE TO READ BODY]"


async def log_error(
    request: Request, exc: Exception, status_code: int, request_id: str | None = None
):
    """Логирует ошибку с полным контекстом запроса."""
    request_id = request_id or get_request_id(request)

    method = url = client_host = client_port = content_type = body = None
    headers = query_params = path_params = cookies = None

    try:
        method = request.method
        url = str(request.url)
        client_host = request.client.host if request.client else None
        client_port = request.client.port if request.client else None
        headers = mask_headers(dict(request.headers))
        query_params = dict(request.query_params)
        path_params = dict(request.path_params)
        cookies = {name: "***" for name in request.cookies}
        content_type = request.headers.get("content-type")

        if method in ("POST", "PUT", "PATCH"):
            body = await get_request_body(request)
            if body and not body.startswith(("[TRUNCATED", "[UNABLE")):
                try:
                    body = json.dumps(
                        mask_sensitive_data(json.loads(body)), ensure_ascii=False
                    )
                except ValueError:
                    pass
    except Exception as e:  # логгер не должен падать
        logger.warning(f"Failed to extract request context: {e}")

    logger.bind(
        request_id=request_id,
        method=method,
        path=url,
        client_host=client_host,
        client_port=client_port,
        query_params=query_params,
        path_params=path_params,
        headers=headers,
        cookies=cookies,
        body=body,
        content_type=content_type,
        status_code=status_code,
        error_type=type(exc).__name__,
        error_message=str(exc),
    ).opt(exception=exc).error("Request error")
