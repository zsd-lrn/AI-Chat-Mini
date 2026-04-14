import asyncio
from typing import AsyncGenerator
from openai import AsyncOpenAI
from services.model import get_model_by_model_id

_stop_events: dict[str, asyncio.Event] = {}
_clients: dict[str, AsyncOpenAI] = {}


def _get_client(model_config: dict) -> AsyncOpenAI:
    key = f"{model_config['base_url']}:{model_config['api_key']}"
    if key not in _clients:
        _clients[key] = AsyncOpenAI(base_url=model_config["base_url"], api_key=model_config["api_key"])
    return _clients[key]


def get_stop_event(session_id: str) -> asyncio.Event:
    if session_id not in _stop_events:
        _stop_events[session_id] = asyncio.Event()
    return _stop_events[session_id]


def clear_stop_event(session_id: str):
    _stop_events.pop(session_id, None)


async def stream_chat(
    model_id: str,
    messages: list[dict],
    temperature: float = 0.7,
    max_tokens: int = 2048,
    session_id: str | None = None,
) -> AsyncGenerator[dict, None]:
    model_config = await get_model_by_model_id(model_id)
    if not model_config:
        yield {"type": "error", "content": f"Model '{model_id}' not found in config"}
        return

    client = _get_client(model_config)
    stop_event = get_stop_event(session_id) if session_id else None

    try:
        response = await client.chat.completions.create(
            model=model_id,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
            stream_options={"include_usage": True},
        )

        total_tokens = 0
        async for chunk in response:
            if stop_event and stop_event.is_set():
                yield {"type": "stopped"}
                return

            if chunk.choices and chunk.choices[0].delta.content:
                yield {"type": "chunk", "content": chunk.choices[0].delta.content}

            if hasattr(chunk, "usage") and chunk.usage:
                total_tokens = chunk.usage.completion_tokens or 0

        yield {"type": "done", "token_count": total_tokens}

    except Exception as e:
        yield {"type": "error", "content": str(e)}
    finally:
        if session_id:
            clear_stop_event(session_id)


async def generate_title(model_id: str, user_message: str, assistant_message: str) -> str:
    model_config = await get_model_by_model_id(model_id)
    if not model_config:
        return "New Chat"
    client = _get_client(model_config)
    try:
        response = await client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": "用4-6个中文字概括以下对话的主题，只输出标题文字，不要标点符号。"},
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": assistant_message[:200]},
            ],
            temperature=0.3,
            max_tokens=20,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return "New Chat"
