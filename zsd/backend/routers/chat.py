import json
from typing import AsyncGenerator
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


def _resolve_model_params(session: dict, req_model: str | None = None, req_temp: float | None = None) -> tuple[str, float, int]:
    defaults = get_defaults()
    model_id = req_model or session.get("model") or defaults.get("model")
    temperature = req_temp if req_temp is not None else session.get("temperature", defaults.get("temperature", 0.7))
    max_tokens = defaults.get("max_tokens", 2048)
    return model_id, temperature, max_tokens


async def _stream_and_save(
    session_id: str, model_id: str, messages: list[dict],
    temperature: float, max_tokens: int,
) -> AsyncGenerator[str, None]:
    full_content = ""
    token_count = 0
    async for event in llm.stream_chat(
        model_id=model_id, messages=messages,
        temperature=temperature, max_tokens=max_tokens,
        session_id=session_id,
    ):
        if event["type"] == "chunk":
            full_content += event["content"]
        if event["type"] == "done":
            token_count = event.get("token_count", 0)
        yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    if full_content:
        await session_service.add_message(session_id, "assistant", full_content, token_count)


@router.post("/stream")
async def chat_stream(req: ChatRequest):
    session = await session_service.get_session(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    model_id, temperature, max_tokens = _resolve_model_params(session, req.model, req.temperature)

    await session_service.add_message(req.session_id, "user", req.message)

    # Reuse messages already loaded by get_session, append the new user message
    history = session.get("messages", [])
    history.append({"role": "user", "content": req.message})
    messages = [{"role": m["role"], "content": m["content"]} for m in history]

    async def event_generator():
        async for chunk in _stream_and_save(req.session_id, model_id, messages, temperature, max_tokens):
            yield chunk

        # Auto-generate title on first exchange
        if len(history) <= 2 and session.get("title") == "New Chat":
            assistant_msgs = [m for m in await session_service.get_messages(req.session_id) if m["role"] == "assistant"]
            if assistant_msgs:
                title = await llm.generate_title(model_id, req.message, assistant_msgs[-1]["content"])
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

    model_id, temperature, max_tokens = _resolve_model_params(session)

    # Remove last assistant message from the in-memory list (already deleted from DB)
    session_msgs = session.get("messages", [])
    for i in range(len(session_msgs) - 1, -1, -1):
        if session_msgs[i]["role"] == "assistant":
            session_msgs.pop(i)
            break
    messages = [{"role": m["role"], "content": m["content"]} for m in session_msgs]

    return StreamingResponse(
        _stream_and_save(req.session_id, model_id, messages, temperature, max_tokens),
        media_type="text/event-stream",
    )


@router.post("/stop")
async def stop_generation(req: StopRequest):
    event = llm.get_stop_event(req.session_id)
    event.set()
    return {"ok": True}
