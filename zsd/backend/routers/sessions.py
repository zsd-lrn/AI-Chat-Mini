from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel
from services import session as session_service
from config import get_defaults

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


class CreateSessionRequest(BaseModel):
    model: str | None = None
    temperature: float | None = None


class UpdateSessionRequest(BaseModel):
    title: str | None = None
    model: str | None = None
    temperature: float | None = None


@router.get("")
async def list_sessions():
    return await session_service.list_sessions()


@router.post("")
async def create_session(req: CreateSessionRequest = CreateSessionRequest()):
    defaults = get_defaults()
    model = req.model or defaults.get("model", "deepseek-chat")
    temperature = req.temperature if req.temperature is not None else defaults.get("temperature", 0.7)
    return await session_service.create_session(model=model, temperature=temperature)


@router.get("/{session_id}")
async def get_session(session_id: str):
    session = await session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.put("/{session_id}")
async def update_session(session_id: str, req: UpdateSessionRequest):
    session = await session_service.update_session(session_id, title=req.title, model=req.model, temperature=req.temperature)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.delete("/{session_id}")
async def delete_session(session_id: str):
    deleted = await session_service.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"ok": True}


@router.get("/{session_id}/export")
async def export_session(session_id: str, format: str = "markdown"):
    if format not in ("markdown", "json"):
        raise HTTPException(status_code=400, detail="Format must be 'markdown' or 'json'")
    result = await session_service.export_session(session_id, fmt=format)
    if result is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if format == "json":
        return JSONResponse(content={"data": result}, media_type="application/json")
    return PlainTextResponse(content=result, media_type="text/markdown")
