from fastapi.exceptions import RequestValidationError
from fastapi import FastAPI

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
