from fastapi import APIRouter

from app.schemas import ProblemDetails, UserCreate

router = APIRouter(prefix="/users", tags=["users"])


@router.post(
    "/register",
    responses={
        422: {
            "model": ProblemDetails,
            "description": "Validation Error",
            "content": {
                "application/problem+json": {
                    "schema": {"$ref": "#/components/schemas/ProblemDetails"},
                    "example": {
                        "type": "https://example.com/problems/validation-error",
                        "title": "Validation Error",
                        "status": 422,
                        "detail": "The request body failed validation.",
                        "instance": "/users/register",
                        "errors": [
                            {
                                "field": "body.age",
                                "message": "Input should be greater than 18",
                                "code": "greater_than",
                            },
                            {
                                "field": "body.email",
                                "message": "value is not a valid email address",
                                "code": "value_error",
                            },
                        ],
                    },
                }
            },
        }
    },
)
async def register(user: UserCreate):
    return {"username": user.username, "email": user.email}
