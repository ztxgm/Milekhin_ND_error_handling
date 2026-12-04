from fastapi import APIRouter, HTTPException, Request

from app.exceptions import CustomExceptionA, CustomExceptionB

router = APIRouter(prefix="/test", tags=["error tests"])


@router.get("/a/{value}")
async def trigger_a(value: int):
    if value < 0:
        raise CustomExceptionA("Value cannot be negative (CustomA)")
    return {"message": f"OK, value={value}"}


@router.get("/b/{item_id}")
async def trigger_b(item_id: int):
    if item_id > 100:
        raise CustomExceptionB(f"Item {item_id} not found")
    return {"message": f"Item {item_id} exists"}


@router.get("/boom")
async def boom():
    raise RuntimeError("Unexpected internal error")


@router.post("/echo")
async def echo(request: Request):
    return await request.json()


@router.post("/echo-error")
async def echo_error(request: Request):
    # читаем тело и падаем, чтобы увидеть маскирование в логе
    data = await request.json()
    raise CustomExceptionA(f"Echo error, keys: {list(data)}")


@router.get("/forbidden")
async def forbidden():
    raise HTTPException(status_code=403, detail="Access denied")
