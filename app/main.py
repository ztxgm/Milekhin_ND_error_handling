from starlette.exceptions import HTTPException as StarletteHTTPException
import uuid
from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI, Request

from app import handlers
from app.config import settings
from app.exceptions import CustomExceptionA, CustomExceptionB
from app.routers import test_router, users_router

app = FastAPI(title=settings.app_name)
app.include_router(users_router)
app.include_router(test_router)

app.add_exception_handler(CustomExceptionA, handlers.custom_exception_a_handler)
app.add_exception_handler(CustomExceptionB, handlers.custom_exception_b_handler)


@app.get("/")
async def root():
    return {"message": "Hello, Error Handling Lab!"}

app.add_exception_handler(Exception, handlers.global_exception_handler)
app.add_exception_handler(RequestValidationError, handlers.validation_exception_handler)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
app.add_exception_handler(StarletteHTTPException, handlers.http_exception_handler)
