from fastapi import APIRouter
from config import get_models

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
async def list_models():
    models = get_models()
    return [{"id": m["id"], "name": m["name"]} for m in models]
