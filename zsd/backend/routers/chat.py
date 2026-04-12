import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from services import llm, session as session_service
from config import get_defaults

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    session_id: str
    message: str
    model: str | None = None
    temperature: float | None = None


class RegenerateRequest(BaseModel):
    session_id: str


class StopRequest(BaseModel):
    session_id: str


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    session = await session_service.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    defaults = get_defaults()
    model_id = req.model or session.get("model") or defaults.get("model")
    temperature = req.temperature if req.temperature is not None else session.get("temperature", defaults.get("temperature", 0.7))

    await session_service.add_message(req.session_id, "user", req.message)

    history = await session_service.get_messages(req.session_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in history]

    async def event_generator():
        full_content = ""
        token_count = 0

        async for event in llm.stream_chat(
            model_id=model_id,
            messages=messages,
            temperature=temperature,
            max_tokens=defaults.get("max_tokens", 2048),
            session_id=req.session_id,
        ):
            if event["type"] == "chunk":
                full_content += event["content"]
            if event["type"] == "done":
                token_count = event.get("token_count", 0)
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        if full_content:
            await session_service.add_message(req.session_id, "assistant", full_content, token_count)

            msg_count = len(history) + 1
            if msg_count <= 2 and session.get("title") == "New Chat":
                title = await llm.generate_title(model_id, req.message, full_content)
                await session_service.update_session(req.session_id, title=title)
                yield f"data: {json.dumps({'type': 'title_update', 'title': title}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/regenerate")
async def regenerate(req: RegenerateRequest):
    session = await session_service.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    deleted = await session_service.delete_last_assistant_message(req.session_id)
    if not deleted:
        raise HTTPException(status_code=400, detail="No assistant message to regenerate")

    defaults = get_defaults()
    model_id = session.get("model") or defaults.get("model")
    temperature = session.get("temperature", defaults.get("temperature", 0.7))

    history = await session_service.get_messages(req.session_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in history]

    async def event_generator():
        full_content = ""
        token_count = 0
        async for event in llm.stream_chat(
            model_id=model_id,
            messages=messages,
            temperature=temperature,
            max_tokens=defaults.get("max_tokens", 2048),
            session_id=req.session_id,
        ):
            if event["type"] == "chunk":
                full_content += event["content"]
            if event["type"] == "done":
                token_count = event.get("token_count", 0)
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        if full_content:
            await session_service.add_message(req.session_id, "assistant", full_content, token_count)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/stop")
async def stop_generation(req: StopRequest):
    event = llm.get_stop_event(req.session_id)
    event.set()
    return {"ok": True}
