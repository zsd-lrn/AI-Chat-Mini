from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services import model as model_service

router = APIRouter(prefix="/api/models", tags=["models"])


class ModelCreate(BaseModel):
    name: str
    model_id: str
    base_url: str
    api_key: str


class ModelUpdate(BaseModel):
    name: str | None = None
    model_id: str | None = None
    base_url: str | None = None
    api_key: str | None = None


class ModelTest(BaseModel):
    model_id: str
    base_url: str
    api_key: str


@router.get("")
async def list_models():
    return await model_service.list_models()


@router.post("")
async def create_model(req: ModelCreate):
    return await model_service.create_model(req.name, req.model_id, req.base_url, req.api_key)


@router.put("/{row_id}")
async def update_model(row_id: str, req: ModelUpdate):
    result = await model_service.update_model(row_id, req.name, req.model_id, req.base_url, req.api_key)
    if not result:
        raise HTTPException(status_code=404, detail="Model not found")
    return result


@router.delete("/{row_id}")
async def delete_model(row_id: str):
    deleted = await model_service.delete_model(row_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Model not found")
    return {"ok": True}


@router.post("/test")
async def test_model(req: ModelTest):
    return await model_service.test_connection(req.model_id, req.base_url, req.api_key)


@router.post("/{row_id}/test")
async def test_model_by_id(row_id: str):
    return await model_service.test_connection_by_id(row_id)
