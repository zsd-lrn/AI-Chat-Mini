# AI Chat Mini Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a multi-turn AI chat web app with streaming output, session management, multi-model switching, and a polished dark/light UI.

**Architecture:** Vue3 + Vite frontend communicates with a FastAPI backend via REST + SSE. Backend uses openai SDK to call any OpenAI-compatible LLM. SQLite stores sessions and messages. Docker Compose bundles nginx (static + reverse proxy) and uvicorn.

**Tech Stack:** Python 3.11+, FastAPI, aiosqlite, openai SDK, Vue3, Vite, TypeScript, TailwindCSS, Pinia, markdown-it, highlight.js, Docker

---

## File Structure

```
ai-chat-mini/
├── backend/
│   ├── main.py                  # FastAPI app, CORS, lifespan, mount routers
│   ├── config.py                # Load config.yaml + env var overrides
│   ├── config.yaml              # Model definitions + defaults
│   ├── routers/
│   │   ├── chat.py              # POST /api/chat/stream, /regenerate, /stop
│   │   ├── sessions.py          # CRUD /api/sessions
│   │   └── models.py            # GET /api/models
│   ├── services/
│   │   ├── llm.py               # AsyncOpenAI wrapper, streaming generator
│   │   └── session.py           # Session/message DB operations
│   ├── db/
│   │   ├── database.py          # aiosqlite connection manager
│   │   └── init.sql             # CREATE TABLE statements
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.vue              # Root layout: sidebar + main
│   │   ├── components/
│   │   │   ├── Sidebar.vue      # Session list + new chat button
│   │   │   ├── ChatWindow.vue   # Message list + auto-scroll
│   │   │   ├── MessageBubble.vue# Single message: avatar + bubble + actions
│   │   │   ├── InputBar.vue     # Textarea + send/stop button
│   │   │   ├── SettingsPanel.vue# Model select + temperature slider
│   │   │   └── ThemeToggle.vue  # Dark/light switch
│   │   ├── stores/
│   │   │   └── chat.ts         # Pinia store: sessions, messages, streaming state
│   │   ├── utils/
│   │   │   ├── stream.ts       # SSE fetch + ReadableStream decoder
│   │   │   ├── markdown.ts     # markdown-it + highlight.js setup
│   │   │   └── api.ts          # HTTP helpers for all API calls
│   │   ├── styles/
│   │   │   └── main.css        # Tailwind directives + CSS variables for theming
│   │   └── types/
│   │       └── index.ts        # Shared TS interfaces
│   ├── index.html
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── tsconfig.json
│   ├── package.json
│   └── Dockerfile
├── nginx/
│   └── default.conf             # Proxy /api → backend:8000, serve frontend
├── docker-compose.yml
└── README.md
```

---

## Task 1: Project Scaffolding + Backend Skeleton

**Files:**
- Create: `backend/main.py`
- Create: `backend/config.py`
- Create: `backend/config.yaml`
- Create: `backend/requirements.txt`
- Create: `backend/db/database.py`
- Create: `backend/db/init.sql`
- Create: `backend/routers/__init__.py`
- Create: `backend/services/__init__.py`
- Create: `backend/db/__init__.py`

- [ ] **Step 1: Create backend/requirements.txt**

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
aiosqlite==0.20.0
openai==1.50.0
pyyaml==6.0.2
```

- [ ] **Step 2: Create backend/db/init.sql**

```sql
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT 'New Chat',
    model TEXT NOT NULL,
    temperature REAL NOT NULL DEFAULT 0.7,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    token_count INTEGER DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_session_id ON messages(session_id);
```

- [ ] **Step 3: Create backend/db/database.py**

```python
import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "chat.db")


async def get_db() -> aiosqlite.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db():
    db = await get_db()
    try:
        sql_path = os.path.join(os.path.dirname(__file__), "init.sql")
        with open(sql_path) as f:
            await db.executescript(f.read())
        await db.commit()
    finally:
        await db.close()
```

- [ ] **Step 4: Create backend/config.yaml**

```yaml
models:
  - name: "DeepSeek Chat"
    id: "deepseek-chat"
    base_url: "https://api.deepseek.com/v1"
    api_key: "sk-your-key-here"

defaults:
  model: "deepseek-chat"
  temperature: 0.7
  max_tokens: 2048

server:
  host: "0.0.0.0"
  port: 8000
```

- [ ] **Step 5: Create backend/config.py**

```python
import os
import yaml

_config = None


def load_config() -> dict:
    global _config
    if _config is not None:
        return _config
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(config_path) as f:
        _config = yaml.safe_load(f)
    # Allow env var overrides for API keys: MODEL_ID_API_KEY (uppercase, hyphens → underscores)
    for model in _config.get("models", []):
        env_key = f"{model['id'].upper().replace('-', '_')}_API_KEY"
        env_val = os.environ.get(env_key)
        if env_val:
            model["api_key"] = env_val
    return _config


def get_models() -> list[dict]:
    return load_config().get("models", [])


def get_model_by_id(model_id: str) -> dict | None:
    for m in get_models():
        if m["id"] == model_id:
            return m
    return None


def get_defaults() -> dict:
    return load_config().get("defaults", {})
```

- [ ] **Step 6: Create backend/main.py**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="AI Chat Mini", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers will be added in subsequent tasks

if __name__ == "__main__":
    import uvicorn
    from config import load_config

    cfg = load_config().get("server", {})
    uvicorn.run("main:app", host=cfg.get("host", "0.0.0.0"), port=cfg.get("port", 8000), reload=True)
```

- [ ] **Step 7: Create empty __init__.py files**

Create empty files at:
- `backend/routers/__init__.py`
- `backend/services/__init__.py`
- `backend/db/__init__.py`

- [ ] **Step 8: Verify backend starts**

Run:
```bash
cd backend && pip install -r requirements.txt && python main.py
```
Expected: Server starts on 0.0.0.0:8000, no errors. SQLite database created at `backend/data/chat.db`.

- [ ] **Step 9: Commit**

```bash
git add backend/
git commit -m "feat: backend scaffolding with FastAPI, SQLite, config"
```

---

## Task 2: Session Service + Session API

**Files:**
- Create: `backend/services/session.py`
- Create: `backend/routers/sessions.py`
- Modify: `backend/main.py` (add router)

- [ ] **Step 1: Create backend/services/session.py**

```python
import uuid
from datetime import datetime
from db.database import get_db


async def create_session(model: str, temperature: float = 0.7) -> dict:
    db = await get_db()
    try:
        session_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        await db.execute(
            "INSERT INTO sessions (id, title, model, temperature, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (session_id, "New Chat", model, temperature, now, now),
        )
        await db.commit()
        return {"id": session_id, "title": "New Chat", "model": model, "temperature": temperature, "created_at": now, "updated_at": now}
    finally:
        await db.close()


async def list_sessions() -> list[dict]:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM sessions ORDER BY updated_at DESC")
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


async def get_session(session_id: str) -> dict | None:
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        session = dict(row)
        msg_cursor = await db.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC", (session_id,)
        )
        session["messages"] = [dict(r) for r in await msg_cursor.fetchall()]
        return session
    finally:
        await db.close()


async def update_session(session_id: str, title: str | None = None, model: str | None = None, temperature: float | None = None) -> dict | None:
    db = await get_db()
    try:
        fields, values = [], []
        if title is not None:
            fields.append("title = ?")
            values.append(title)
        if model is not None:
            fields.append("model = ?")
            values.append(model)
        if temperature is not None:
            fields.append("temperature = ?")
            values.append(temperature)
        if not fields:
            return await get_session(session_id)
        fields.append("updated_at = ?")
        values.append(datetime.utcnow().isoformat())
        values.append(session_id)
        await db.execute(f"UPDATE sessions SET {', '.join(fields)} WHERE id = ?", values)
        await db.commit()
        return await get_session(session_id)
    finally:
        await db.close()


async def delete_session(session_id: str) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()


async def add_message(session_id: str, role: str, content: str, token_count: int = 0) -> dict:
    db = await get_db()
    try:
        msg_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        await db.execute(
            "INSERT INTO messages (id, session_id, role, content, token_count, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (msg_id, session_id, role, content, token_count, now),
        )
        await db.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
        await db.commit()
        return {"id": msg_id, "session_id": session_id, "role": role, "content": content, "token_count": token_count, "created_at": now}
    finally:
        await db.close()


async def get_messages(session_id: str) -> list[dict]:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC", (session_id,)
        )
        return [dict(r) for r in await cursor.fetchall()]
    finally:
        await db.close()


async def delete_last_assistant_message(session_id: str) -> bool:
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT id FROM messages WHERE session_id = ? AND role = 'assistant' ORDER BY created_at DESC LIMIT 1",
            (session_id,),
        )
        row = await cursor.fetchone()
        if not row:
            return False
        await db.execute("DELETE FROM messages WHERE id = ?", (row["id"],))
        await db.commit()
        return True
    finally:
        await db.close()


async def export_session(session_id: str, fmt: str = "markdown") -> str | None:
    session = await get_session(session_id)
    if not session:
        return None
    messages = session.get("messages", [])
    if fmt == "json":
        import json
        return json.dumps({"session": session}, ensure_ascii=False, indent=2)
    # markdown
    lines = [f"# {session['title']}\n"]
    for msg in messages:
        role = "User" if msg["role"] == "user" else "Assistant"
        lines.append(f"**{role}:**\n\n{msg['content']}\n")
    return "\n".join(lines)
```

- [ ] **Step 2: Create backend/routers/sessions.py**

```python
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
```

- [ ] **Step 3: Add sessions router to main.py**

Add to `backend/main.py` after CORS middleware:

```python
from routers import sessions

app.include_router(sessions.router)
```

- [ ] **Step 4: Verify sessions API**

Run server, then test:
```bash
# Create session
curl -X POST http://localhost:8000/api/sessions -H "Content-Type: application/json" -d '{}'
# List sessions
curl http://localhost:8000/api/sessions
# Get session detail (replace ID)
curl http://localhost:8000/api/sessions/<id>
```
Expected: 200 responses with correct JSON.

- [ ] **Step 5: Commit**

```bash
git add backend/services/session.py backend/routers/sessions.py backend/main.py
git commit -m "feat: session CRUD API with SQLite persistence"
```

---

## Task 3: LLM Service + Chat Streaming API

**Files:**
- Create: `backend/services/llm.py`
- Create: `backend/routers/chat.py`
- Create: `backend/routers/models.py`
- Modify: `backend/main.py` (add routers)

- [ ] **Step 1: Create backend/services/llm.py**

```python
import asyncio
from typing import AsyncGenerator
from openai import AsyncOpenAI
from config import get_model_by_id

# Active streaming sessions: session_id → asyncio.Event (set = stop)
_stop_events: dict[str, asyncio.Event] = {}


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
    model_config = get_model_by_id(model_id)
    if not model_config:
        yield {"type": "error", "content": f"Model '{model_id}' not found in config"}
        return

    client = AsyncOpenAI(base_url=model_config["base_url"], api_key=model_config["api_key"])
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
    model_config = get_model_by_id(model_id)
    if not model_config:
        return "New Chat"
    client = AsyncOpenAI(base_url=model_config["base_url"], api_key=model_config["api_key"])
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
```

- [ ] **Step 2: Create backend/routers/chat.py**

```python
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

    # Save user message
    await session_service.add_message(req.session_id, "user", req.message)

    # Build message history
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

        # Save assistant message after stream completes
        if full_content:
            await session_service.add_message(req.session_id, "assistant", full_content, token_count)

            # Auto-generate title if this is the first exchange
            msg_count = len(history) + 1  # +1 for the assistant message we just saved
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

    # Delete last assistant message
    deleted = await session_service.delete_last_assistant_message(req.session_id)
    if not deleted:
        raise HTTPException(status_code=400, detail="No assistant message to regenerate")

    # Rebuild history and stream again
    defaults = get_defaults()
    model_id = session.get("model") or defaults.get("model")
    temperature = session.get("temperature", defaults.get("temperature", 0.7))

    history = await session_service.get_messages(req.session_id)
    messages = [{"role": m["role"], "content": m["content"]} for m in history]
    last_user_msg = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")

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
```

- [ ] **Step 3: Create backend/routers/models.py**

```python
from fastapi import APIRouter
from config import get_models

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("")
async def list_models():
    models = get_models()
    return [{"id": m["id"], "name": m["name"]} for m in models]
```

- [ ] **Step 4: Register routers in main.py**

Update `backend/main.py` imports and router registration:

```python
from routers import sessions, chat, models

app.include_router(sessions.router)
app.include_router(chat.router)
app.include_router(models.router)
```

- [ ] **Step 5: Verify chat streaming**

With a valid API key in config.yaml, run:
```bash
curl -N -X POST http://localhost:8000/api/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"session_id":"<id-from-step-above>","message":"Hello"}'
```
Expected: SSE stream with `data: {"type":"chunk","content":"..."}` lines, ending with `data: {"type":"done","token_count":N}`.

- [ ] **Step 6: Commit**

```bash
git add backend/services/llm.py backend/routers/chat.py backend/routers/models.py backend/main.py
git commit -m "feat: LLM streaming service + chat/models API"
```

---

## Task 4: Frontend Scaffolding + Theming

**Files:**
- Create: all files under `frontend/` (Vite + Vue3 + Tailwind + Pinia setup)

- [ ] **Step 1: Scaffold Vue3 project**

```bash
cd /home/zsd/zsd && npm create vite@latest frontend -- --template vue-ts
cd frontend && npm install
```

- [ ] **Step 2: Install dependencies**

```bash
cd frontend
npm install pinia vue-router
npm install markdown-it highlight.js
npm install -D tailwindcss @tailwindcss/vite
```

- [ ] **Step 3: Configure Tailwind — frontend/src/styles/main.css**

```css
@import "tailwindcss";

:root {
  --color-primary: #667eea;
  --color-primary-end: #764ba2;
  --color-bg: #ffffff;
  --color-bg-secondary: #f3f4f6;
  --color-bg-sidebar: #f9fafb;
  --color-text: #1f2937;
  --color-text-secondary: #6b7280;
  --color-border: #e5e7eb;
  --color-bubble-user: #eff6ff;
  --color-bubble-user-text: #1e40af;
  --color-bubble-ai: #f3f4f6;
  --color-bubble-ai-text: #374151;
  --color-input-bg: #f9fafb;
}

.dark {
  --color-bg: #0f0d1a;
  --color-bg-secondary: #1e1b2e;
  --color-bg-sidebar: #1a1728;
  --color-text: #e2e8f0;
  --color-text-secondary: #8b8fa3;
  --color-border: #2a2740;
  --color-bubble-user: transparent;
  --color-bubble-user-text: #ffffff;
  --color-bubble-ai: #1e1b2e;
  --color-bubble-ai-text: #d1d5db;
  --color-input-bg: #1e1b2e;
}

* {
  transition: background-color 0.3s ease, color 0.3s ease, border-color 0.3s ease;
}

body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background-color: var(--color-bg);
  color: var(--color-text);
}

/* Gradient utilities */
.gradient-brand {
  background: linear-gradient(135deg, var(--color-primary), var(--color-primary-end));
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--color-border); border-radius: 3px; }

/* Typing cursor animation */
@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}
.typing-cursor::after {
  content: '▊';
  animation: blink 1s infinite;
  color: var(--color-primary);
}

/* Message animations */
@keyframes fadeSlideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
.message-enter {
  animation: fadeSlideUp 0.3s ease-out;
}
```

- [ ] **Step 4: Configure Vite — frontend/vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 5: Create frontend/src/types/index.ts**

```typescript
export interface Session {
  id: string
  title: string
  model: string
  temperature: number
  created_at: string
  updated_at: string
  messages?: Message[]
}

export interface Message {
  id: string
  session_id: string
  role: 'user' | 'assistant'
  content: string
  token_count: number
  created_at: string
}

export interface ModelInfo {
  id: string
  name: string
}

export interface StreamEvent {
  type: 'chunk' | 'done' | 'error' | 'stopped' | 'title_update'
  content?: string
  token_count?: number
  title?: string
}
```

- [ ] **Step 6: Create frontend/src/utils/api.ts**

```typescript
import type { Session, ModelInfo } from '../types'

const BASE = '/api'

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`API error: ${res.status}`)
  return res.json()
}

export const api = {
  listSessions: () => request<Session[]>('/sessions'),
  createSession: (model?: string, temperature?: number) =>
    request<Session>('/sessions', { method: 'POST', body: JSON.stringify({ model, temperature }) }),
  getSession: (id: string) => request<Session>(`/sessions/${id}`),
  updateSession: (id: string, data: Partial<Session>) =>
    request<Session>(`/sessions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteSession: (id: string) =>
    request<{ ok: boolean }>(`/sessions/${id}`, { method: 'DELETE' }),
  exportSession: (id: string, format: 'markdown' | 'json' = 'markdown') =>
    fetch(`${BASE}/sessions/${id}/export?format=${format}`).then(r => r.text()),
  listModels: () => request<ModelInfo[]>('/models'),
  stopGeneration: (sessionId: string) =>
    request<{ ok: boolean }>('/chat/stop', { method: 'POST', body: JSON.stringify({ session_id: sessionId }) }),
}
```

- [ ] **Step 7: Create frontend/src/utils/stream.ts**

```typescript
import type { StreamEvent } from '../types'

export async function fetchSSE(
  url: string,
  body: Record<string, unknown>,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })

  if (!res.ok || !res.body) throw new Error(`Stream error: ${res.status}`)

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''

    for (const line of lines) {
      const trimmed = line.trim()
      if (!trimmed.startsWith('data: ')) continue
      try {
        const event: StreamEvent = JSON.parse(trimmed.slice(6))
        onEvent(event)
      } catch { /* skip malformed */ }
    }
  }
}
```

- [ ] **Step 8: Create frontend/src/utils/markdown.ts**

```typescript
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'
import 'highlight.js/styles/github-dark.css'

const md = new MarkdownIt({
  html: false,
  linkify: true,
  typographer: true,
  highlight(str: string, lang: string) {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return `<pre class="hljs"><code>${hljs.highlight(str, { language: lang }).value}</code></pre>`
      } catch { /* fallback */ }
    }
    return `<pre class="hljs"><code>${md.utils.escapeHtml(str)}</code></pre>`
  },
})

export function renderMarkdown(text: string): string {
  return md.render(text)
}
```

- [ ] **Step 9: Update frontend/src/main.ts**

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import './styles/main.css'

const app = createApp(App)
app.use(createPinia())
app.mount('#app')
```

- [ ] **Step 10: Verify frontend starts**

```bash
cd frontend && npm run dev
```
Expected: Vite dev server starts at http://localhost:5173, no build errors.

- [ ] **Step 11: Commit**

```bash
git add frontend/
git commit -m "feat: frontend scaffolding with Vue3, Tailwind, Pinia, utils"
```

---

## Task 5: Pinia Store

**Files:**
- Create: `frontend/src/stores/chat.ts`

- [ ] **Step 1: Create frontend/src/stores/chat.ts**

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Session, Message, ModelInfo, StreamEvent } from '../types'
import { api } from '../utils/api'
import { fetchSSE } from '../utils/stream'

export const useChatStore = defineStore('chat', () => {
  // State
  const sessions = ref<Session[]>([])
  const currentSessionId = ref<string | null>(null)
  const messages = ref<Message[]>([])
  const models = ref<ModelInfo[]>([])
  const isStreaming = ref(false)
  const streamingContent = ref('')
  const theme = ref<'light' | 'dark'>(
    (localStorage.getItem('theme') as 'light' | 'dark') || 'dark'
  )

  // Getters
  const currentSession = computed(() =>
    sessions.value.find(s => s.id === currentSessionId.value) || null
  )

  // Actions
  function toggleTheme() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    localStorage.setItem('theme', theme.value)
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
  }

  function initTheme() {
    document.documentElement.classList.toggle('dark', theme.value === 'dark')
  }

  async function loadModels() {
    models.value = await api.listModels()
  }

  async function loadSessions() {
    sessions.value = await api.listSessions()
  }

  async function createSession(model?: string, temperature?: number) {
    const session = await api.createSession(model, temperature)
    sessions.value.unshift(session)
    await selectSession(session.id)
    return session
  }

  async function selectSession(id: string) {
    currentSessionId.value = id
    const session = await api.getSession(id)
    if (session) {
      messages.value = session.messages || []
    }
  }

  async function deleteSession(id: string) {
    await api.deleteSession(id)
    sessions.value = sessions.value.filter(s => s.id !== id)
    if (currentSessionId.value === id) {
      currentSessionId.value = sessions.value[0]?.id || null
      if (currentSessionId.value) {
        await selectSession(currentSessionId.value)
      } else {
        messages.value = []
      }
    }
  }

  async function updateSession(id: string, data: Partial<Session>) {
    const updated = await api.updateSession(id, data)
    const idx = sessions.value.findIndex(s => s.id === id)
    if (idx !== -1) sessions.value[idx] = { ...sessions.value[idx], ...updated }
  }

  async function sendMessage(content: string) {
    if (!currentSessionId.value || isStreaming.value) return

    // Add user message optimistically
    const userMsg: Message = {
      id: crypto.randomUUID(),
      session_id: currentSessionId.value,
      role: 'user',
      content,
      token_count: 0,
      created_at: new Date().toISOString(),
    }
    messages.value.push(userMsg)

    // Start streaming
    isStreaming.value = true
    streamingContent.value = ''

    const session = currentSession.value
    try {
      await fetchSSE('/api/chat/stream', {
        session_id: currentSessionId.value,
        message: content,
        model: session?.model,
        temperature: session?.temperature,
      }, (event: StreamEvent) => {
        if (event.type === 'chunk' && event.content) {
          streamingContent.value += event.content
        } else if (event.type === 'done') {
          // Finalize assistant message
          const assistantMsg: Message = {
            id: crypto.randomUUID(),
            session_id: currentSessionId.value!,
            role: 'assistant',
            content: streamingContent.value,
            token_count: event.token_count || 0,
            created_at: new Date().toISOString(),
          }
          messages.value.push(assistantMsg)
          streamingContent.value = ''
          isStreaming.value = false
        } else if (event.type === 'title_update' && event.title) {
          const idx = sessions.value.findIndex(s => s.id === currentSessionId.value)
          if (idx !== -1) sessions.value[idx].title = event.title
        } else if (event.type === 'error') {
          streamingContent.value = ''
          isStreaming.value = false
        } else if (event.type === 'stopped') {
          if (streamingContent.value) {
            const assistantMsg: Message = {
              id: crypto.randomUUID(),
              session_id: currentSessionId.value!,
              role: 'assistant',
              content: streamingContent.value,
              token_count: 0,
              created_at: new Date().toISOString(),
            }
            messages.value.push(assistantMsg)
          }
          streamingContent.value = ''
          isStreaming.value = false
        }
      })
    } catch {
      isStreaming.value = false
      streamingContent.value = ''
    }
  }

  async function regenerate() {
    if (!currentSessionId.value || isStreaming.value) return
    isStreaming.value = true
    streamingContent.value = ''

    // Remove last assistant message from local state
    const lastIdx = messages.value.findLastIndex(m => m.role === 'assistant')
    if (lastIdx !== -1) messages.value.splice(lastIdx, 1)

    try {
      await fetchSSE('/api/chat/regenerate', {
        session_id: currentSessionId.value,
      }, (event: StreamEvent) => {
        if (event.type === 'chunk' && event.content) {
          streamingContent.value += event.content
        } else if (event.type === 'done') {
          const assistantMsg: Message = {
            id: crypto.randomUUID(),
            session_id: currentSessionId.value!,
            role: 'assistant',
            content: streamingContent.value,
            token_count: event.token_count || 0,
            created_at: new Date().toISOString(),
          }
          messages.value.push(assistantMsg)
          streamingContent.value = ''
          isStreaming.value = false
        }
      })
    } catch {
      isStreaming.value = false
      streamingContent.value = ''
    }
  }

  async function stopGeneration() {
    if (!currentSessionId.value) return
    await api.stopGeneration(currentSessionId.value)
  }

  async function exportSession(format: 'markdown' | 'json' = 'markdown') {
    if (!currentSessionId.value) return
    const content = await api.exportSession(currentSessionId.value, format)
    const ext = format === 'json' ? 'json' : 'md'
    const blob = new Blob([content], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `chat-export.${ext}`
    a.click()
    URL.revokeObjectURL(url)
  }

  return {
    sessions, currentSessionId, messages, models, isStreaming, streamingContent, theme,
    currentSession,
    toggleTheme, initTheme, loadModels, loadSessions, createSession, selectSession,
    deleteSession, updateSession, sendMessage, regenerate, stopGeneration, exportSession,
  }
})
```

- [ ] **Step 2: Verify store compiles**

```bash
cd frontend && npx vue-tsc --noEmit
```
Expected: No type errors.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/stores/chat.ts
git commit -m "feat: Pinia chat store with streaming, sessions, theme"
```

---

## Task 6: UI Components — Sidebar

**Files:**
- Create: `frontend/src/components/Sidebar.vue`

- [ ] **Step 1: Create frontend/src/components/Sidebar.vue**

```vue
<script setup lang="ts">
import { computed } from 'vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()

const emit = defineEmits<{ (e: 'close'): void }>()

const groupedSessions = computed(() => {
  const today = new Date()
  const yesterday = new Date(today)
  yesterday.setDate(yesterday.getDate() - 1)

  const groups: { label: string; items: typeof store.sessions }[] = [
    { label: 'Today', items: [] },
    { label: 'Yesterday', items: [] },
    { label: 'Earlier', items: [] },
  ]

  for (const s of store.sessions) {
    const d = new Date(s.updated_at)
    if (d.toDateString() === today.toDateString()) groups[0].items.push(s)
    else if (d.toDateString() === yesterday.toDateString()) groups[1].items.push(s)
    else groups[2].items.push(s)
  }
  return groups.filter(g => g.items.length > 0)
})

async function handleNew() {
  await store.createSession()
  emit('close')
}

async function handleSelect(id: string) {
  await store.selectSession(id)
  emit('close')
}

async function handleDelete(e: Event, id: string) {
  e.stopPropagation()
  await store.deleteSession(id)
}
</script>

<template>
  <div class="flex flex-col h-full" style="background-color: var(--color-bg-sidebar);">
    <!-- Logo -->
    <div class="flex items-center gap-2 p-4 pb-2">
      <div class="w-8 h-8 rounded-lg gradient-brand flex items-center justify-center text-white text-sm font-bold">AI</div>
      <span class="font-semibold text-base" style="color: var(--color-text);">AI Chat Mini</span>
    </div>

    <!-- New chat button -->
    <div class="px-3 py-2">
      <button
        @click="handleNew"
        class="w-full py-2.5 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 cursor-pointer"
      >
        + New Chat
      </button>
    </div>

    <!-- Session list -->
    <div class="flex-1 overflow-y-auto px-3 py-1">
      <template v-for="group in groupedSessions" :key="group.label">
        <div class="text-xs font-medium mt-3 mb-1 px-2" style="color: var(--color-text-secondary);">
          {{ group.label }}
        </div>
        <div
          v-for="s in group.items"
          :key="s.id"
          @click="handleSelect(s.id)"
          class="group flex items-center gap-2 px-3 py-2.5 rounded-lg cursor-pointer transition-all duration-200 mb-0.5"
          :style="{
            backgroundColor: s.id === store.currentSessionId ? 'var(--color-bg-secondary)' : 'transparent',
          }"
        >
          <span class="flex-1 text-sm truncate" style="color: var(--color-text);">{{ s.title }}</span>
          <button
            @click="(e) => handleDelete(e, s.id)"
            class="opacity-0 group-hover:opacity-100 text-xs transition-opacity duration-200 hover:text-red-400"
            style="color: var(--color-text-secondary);"
          >
            ✕
          </button>
        </div>
      </template>
    </div>
  </div>
</template>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/Sidebar.vue
git commit -m "feat: Sidebar component with session list and grouping"
```

---

## Task 7: UI Components — MessageBubble

**Files:**
- Create: `frontend/src/components/MessageBubble.vue`

- [ ] **Step 1: Create frontend/src/components/MessageBubble.vue**

```vue
<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Message } from '../types'
import { renderMarkdown } from '../utils/markdown'

const props = defineProps<{
  message: Message
  isStreaming?: boolean
}>()

const emit = defineEmits<{ (e: 'regenerate'): void }>()

const isUser = computed(() => props.message.role === 'user')
const rendered = computed(() => isUser.value ? props.message.content : renderMarkdown(props.message.content))
const copied = ref(false)

function copyContent() {
  navigator.clipboard.writeText(props.message.content)
  copied.value = true
  setTimeout(() => (copied.value = false), 2000)
}
</script>

<template>
  <div class="message-enter flex gap-3 px-4 py-2" :class="isUser ? 'flex-row-reverse' : 'flex-row'">
    <!-- Avatar -->
    <div
      class="w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center text-white text-xs font-bold"
      :class="isUser ? 'gradient-brand' : ''"
      :style="!isUser ? 'background: var(--color-bg-secondary); color: var(--color-primary);' : ''"
    >
      {{ isUser ? 'U' : 'AI' }}
    </div>

    <!-- Bubble -->
    <div :class="isUser ? 'max-w-[70%]' : 'max-w-[75%]'">
      <div
        class="px-4 py-3 text-sm leading-relaxed"
        :class="isUser
          ? 'rounded-2xl rounded-br-sm gradient-brand text-white'
          : 'rounded-2xl rounded-bl-sm'"
        :style="!isUser ? `background-color: var(--color-bubble-ai); color: var(--color-bubble-ai-text);` : ''"
      >
        <div v-if="isUser">{{ message.content }}</div>
        <div v-else v-html="rendered" class="prose prose-sm max-w-none" :class="isStreaming ? 'typing-cursor' : ''" />
      </div>

      <!-- Actions (AI messages only) -->
      <div v-if="!isUser && !isStreaming" class="flex items-center gap-3 mt-1.5 pl-1 opacity-0 hover:opacity-100 transition-opacity duration-200"
           style="color: var(--color-text-secondary);">
        <button @click="copyContent" class="text-xs hover:text-[var(--color-primary)] transition-colors cursor-pointer">
          {{ copied ? '✓ Copied' : '📋 Copy' }}
        </button>
        <button @click="emit('regenerate')" class="text-xs hover:text-[var(--color-primary)] transition-colors cursor-pointer">
          🔄 Regenerate
        </button>
        <span v-if="message.token_count" class="text-xs ml-auto">{{ message.token_count }} tokens</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.prose :deep(pre) {
  border-radius: 8px;
  margin: 8px 0;
  padding: 12px;
  overflow-x: auto;
  font-size: 13px;
}
.prose :deep(code:not(pre code)) {
  background: var(--color-bg);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}
.prose :deep(p) { margin: 4px 0; }
.prose :deep(ul), .prose :deep(ol) { padding-left: 20px; margin: 4px 0; }
</style>
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/MessageBubble.vue
git commit -m "feat: MessageBubble with markdown, copy, regenerate, token count"
```

---

## Task 8: UI Components — ChatWindow + InputBar

**Files:**
- Create: `frontend/src/components/ChatWindow.vue`
- Create: `frontend/src/components/InputBar.vue`

- [ ] **Step 1: Create frontend/src/components/ChatWindow.vue**

```vue
<script setup lang="ts">
import { ref, watch, nextTick, computed } from 'vue'
import { useChatStore } from '../stores/chat'
import MessageBubble from './MessageBubble.vue'

const store = useChatStore()
const container = ref<HTMLElement>()
const userScrolled = ref(false)
const showScrollBtn = ref(false)

const streamingMessage = computed(() => {
  if (!store.isStreaming || !store.streamingContent) return null
  return {
    id: 'streaming',
    session_id: store.currentSessionId || '',
    role: 'assistant' as const,
    content: store.streamingContent,
    token_count: 0,
    created_at: new Date().toISOString(),
  }
})

function scrollToBottom() {
  if (container.value) {
    container.value.scrollTop = container.value.scrollHeight
    userScrolled.value = false
    showScrollBtn.value = false
  }
}

function onScroll() {
  if (!container.value) return
  const { scrollTop, scrollHeight, clientHeight } = container.value
  const atBottom = scrollHeight - scrollTop - clientHeight < 50
  userScrolled.value = !atBottom
  showScrollBtn.value = !atBottom
}

watch(
  () => [store.messages.length, store.streamingContent],
  () => {
    if (!userScrolled.value) nextTick(scrollToBottom)
  },
)

const suggestions = ['What is a closure in JavaScript?', 'Explain async/await in Python', 'How does Docker work?', 'Write a Vue3 component example']

async function handleSuggestion(text: string) {
  if (!store.currentSessionId) {
    await store.createSession()
  }
  store.sendMessage(text)
}
</script>

<template>
  <div class="flex-1 flex flex-col overflow-hidden relative">
    <!-- Header -->
    <div class="flex items-center justify-between px-4 py-3 border-b" style="border-color: var(--color-border);">
      <span class="font-medium text-sm" style="color: var(--color-text);">
        {{ store.currentSession?.title || 'AI Chat Mini' }}
      </span>
      <div class="flex items-center gap-2">
        <span v-if="store.currentSession" class="text-xs px-2 py-1 rounded" style="background-color: var(--color-bg-secondary); color: var(--color-text-secondary);">
          {{ store.currentSession.model }}
        </span>
      </div>
    </div>

    <!-- Messages or Empty state -->
    <div
      v-if="store.messages.length || store.isStreaming"
      ref="container"
      @scroll="onScroll"
      class="flex-1 overflow-y-auto py-4"
    >
      <MessageBubble
        v-for="msg in store.messages"
        :key="msg.id"
        :message="msg"
        @regenerate="store.regenerate()"
      />
      <MessageBubble
        v-if="streamingMessage"
        :message="streamingMessage"
        :is-streaming="true"
      />
    </div>

    <!-- Empty state -->
    <div v-else class="flex-1 flex flex-col items-center justify-center px-4">
      <div class="w-16 h-16 rounded-2xl gradient-brand flex items-center justify-center text-white text-2xl font-bold mb-4">AI</div>
      <h2 class="text-xl font-semibold mb-2" style="color: var(--color-text);">Welcome to AI Chat Mini</h2>
      <p class="text-sm mb-6" style="color: var(--color-text-secondary);">Start a conversation or pick a suggestion below</p>
      <div class="grid grid-cols-2 gap-2 max-w-md">
        <button
          v-for="s in suggestions"
          :key="s"
          @click="handleSuggestion(s)"
          class="text-left text-xs px-3 py-2.5 rounded-lg border transition-all duration-200 hover:scale-[1.02] cursor-pointer"
          style="border-color: var(--color-border); color: var(--color-text-secondary); background-color: var(--color-bg-secondary);"
        >
          {{ s }}
        </button>
      </div>
    </div>

    <!-- Scroll to bottom -->
    <Transition name="fade">
      <button
        v-if="showScrollBtn"
        @click="scrollToBottom"
        class="absolute bottom-20 right-4 w-10 h-10 rounded-full shadow-lg flex items-center justify-center transition-all duration-200 hover:scale-110 cursor-pointer"
        style="background-color: var(--color-bg-secondary); color: var(--color-text);"
      >
        ↓
      </button>
    </Transition>
  </div>
</template>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 2: Create frontend/src/components/InputBar.vue**

```vue
<script setup lang="ts">
import { ref } from 'vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()
const input = ref('')
const textarea = ref<HTMLTextAreaElement>()

function autoResize() {
  if (!textarea.value) return
  textarea.value.style.height = 'auto'
  textarea.value.style.height = Math.min(textarea.value.scrollHeight, 150) + 'px'
}

async function handleSend() {
  const text = input.value.trim()
  if (!text || store.isStreaming) return

  if (!store.currentSessionId) {
    await store.createSession()
  }

  input.value = ''
  if (textarea.value) textarea.value.style.height = 'auto'
  store.sendMessage(text)
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSend()
  }
}
</script>

<template>
  <div class="px-4 py-3 border-t" style="border-color: var(--color-border);">
    <div class="flex items-end gap-2 max-w-4xl mx-auto">
      <textarea
        ref="textarea"
        v-model="input"
        @input="autoResize"
        @keydown="handleKeydown"
        :placeholder="store.isStreaming ? 'AI is thinking...' : 'Type a message... (Shift+Enter for new line)'"
        :disabled="store.isStreaming"
        rows="1"
        class="flex-1 resize-none rounded-xl px-4 py-3 text-sm border outline-none transition-all duration-200 focus:ring-2 focus:ring-[var(--color-primary)]/30"
        style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);"
      />
      <button
        v-if="!store.isStreaming"
        @click="handleSend"
        :disabled="!input.trim()"
        class="px-5 py-3 rounded-xl text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-95 transition-all duration-200 disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
      >
        Send
      </button>
      <button
        v-else
        @click="store.stopGeneration()"
        class="px-5 py-3 rounded-xl text-white text-sm font-medium bg-red-500 hover:bg-red-600 active:scale-95 transition-all duration-200 cursor-pointer"
      >
        Stop
      </button>
    </div>
  </div>
</template>
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/ChatWindow.vue frontend/src/components/InputBar.vue
git commit -m "feat: ChatWindow with auto-scroll + InputBar with keyboard shortcuts"
```

---

## Task 9: UI Components — SettingsPanel + ThemeToggle

**Files:**
- Create: `frontend/src/components/SettingsPanel.vue`
- Create: `frontend/src/components/ThemeToggle.vue`

- [ ] **Step 1: Create frontend/src/components/SettingsPanel.vue**

```vue
<script setup lang="ts">
import { ref, watch } from 'vue'
import { useChatStore } from '../stores/chat'

const store = useChatStore()
const props = defineProps<{ visible: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const selectedModel = ref(store.currentSession?.model || '')
const temperature = ref(store.currentSession?.temperature || 0.7)

watch(() => store.currentSession, (s) => {
  if (s) {
    selectedModel.value = s.model
    temperature.value = s.temperature
  }
})

async function handleSave() {
  if (store.currentSessionId) {
    await store.updateSession(store.currentSessionId, {
      model: selectedModel.value,
      temperature: temperature.value,
    })
  }
  emit('close')
}

function handleExport(format: 'markdown' | 'json') {
  store.exportSession(format)
}
</script>

<template>
  <Transition name="slide">
    <div v-if="visible" class="fixed inset-0 z-50 flex justify-end" @click.self="emit('close')">
      <div
        class="w-80 h-full shadow-2xl p-6 flex flex-col border-l overflow-y-auto"
        style="background-color: var(--color-bg); border-color: var(--color-border);"
      >
        <div class="flex items-center justify-between mb-6">
          <h3 class="font-semibold" style="color: var(--color-text);">Settings</h3>
          <button @click="emit('close')" class="text-lg cursor-pointer" style="color: var(--color-text-secondary);">✕</button>
        </div>

        <!-- Model select -->
        <label class="text-xs font-medium mb-2" style="color: var(--color-text-secondary);">Model</label>
        <select
          v-model="selectedModel"
          class="w-full rounded-lg px-3 py-2.5 text-sm mb-5 border outline-none"
          style="background-color: var(--color-input-bg); border-color: var(--color-border); color: var(--color-text);"
        >
          <option v-for="m in store.models" :key="m.id" :value="m.id">{{ m.name }}</option>
        </select>

        <!-- Temperature -->
        <label class="text-xs font-medium mb-2" style="color: var(--color-text-secondary);">
          Temperature: {{ temperature.toFixed(1) }}
        </label>
        <input
          v-model.number="temperature"
          type="range" min="0" max="2" step="0.1"
          class="w-full mb-5 accent-[var(--color-primary)]"
        />

        <!-- Save button -->
        <button
          @click="handleSave"
          class="w-full py-2.5 rounded-lg text-white text-sm font-medium gradient-brand hover:opacity-90 active:scale-[0.98] transition-all duration-200 mb-6 cursor-pointer"
        >
          Save
        </button>

        <!-- Export -->
        <label class="text-xs font-medium mb-2" style="color: var(--color-text-secondary);">Export Chat</label>
        <div class="flex gap-2">
          <button
            @click="handleExport('markdown')"
            class="flex-1 py-2 rounded-lg text-sm border transition-all duration-200 hover:scale-[1.02] cursor-pointer"
            style="border-color: var(--color-border); color: var(--color-text);"
          >
            Markdown
          </button>
          <button
            @click="handleExport('json')"
            class="flex-1 py-2 rounded-lg text-sm border transition-all duration-200 hover:scale-[1.02] cursor-pointer"
            style="border-color: var(--color-border); color: var(--color-text);"
          >
            JSON
          </button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.slide-enter-active, .slide-leave-active { transition: all 0.3s ease; }
.slide-enter-from, .slide-leave-to { opacity: 0; }
.slide-enter-from > div, .slide-leave-to > div { transform: translateX(100%); }
</style>
```

- [ ] **Step 2: Create frontend/src/components/ThemeToggle.vue**

```vue
<script setup lang="ts">
import { useChatStore } from '../stores/chat'

const store = useChatStore()
</script>

<template>
  <button
    @click="store.toggleTheme()"
    class="w-10 h-10 rounded-lg flex items-center justify-center transition-all duration-200 hover:scale-110 cursor-pointer"
    style="background-color: var(--color-bg-secondary);"
    :title="store.theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'"
  >
    <span class="text-base">{{ store.theme === 'dark' ? '☀️' : '🌙' }}</span>
  </button>
</template>
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/SettingsPanel.vue frontend/src/components/ThemeToggle.vue
git commit -m "feat: SettingsPanel with model/temperature + ThemeToggle"
```

---

## Task 10: App.vue — Assemble All Components

**Files:**
- Modify: `frontend/src/App.vue`

- [ ] **Step 1: Write frontend/src/App.vue**

```vue
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useChatStore } from './stores/chat'
import Sidebar from './components/Sidebar.vue'
import ChatWindow from './components/ChatWindow.vue'
import InputBar from './components/InputBar.vue'
import SettingsPanel from './components/SettingsPanel.vue'
import ThemeToggle from './components/ThemeToggle.vue'

const store = useChatStore()
const sidebarOpen = ref(false)
const settingsOpen = ref(false)

onMounted(async () => {
  store.initTheme()
  await Promise.all([store.loadModels(), store.loadSessions()])
  if (store.sessions.length) {
    await store.selectSession(store.sessions[0].id)
  }
})
</script>

<template>
  <div class="h-screen flex overflow-hidden" style="background-color: var(--color-bg);">
    <!-- Desktop sidebar -->
    <div class="hidden md:flex w-[220px] flex-shrink-0 border-r" style="border-color: var(--color-border);">
      <Sidebar class="w-full" />
    </div>

    <!-- Mobile sidebar overlay -->
    <Transition name="slide-left">
      <div v-if="sidebarOpen" class="fixed inset-0 z-40 md:hidden flex">
        <div class="w-[260px] shadow-2xl">
          <Sidebar @close="sidebarOpen = false" />
        </div>
        <div class="flex-1 bg-black/30" @click="sidebarOpen = false" />
      </div>
    </Transition>

    <!-- Main area -->
    <div class="flex-1 flex flex-col min-w-0">
      <!-- Mobile header -->
      <div class="flex md:hidden items-center gap-3 px-4 py-2 border-b" style="border-color: var(--color-border);">
        <button @click="sidebarOpen = true" class="text-lg cursor-pointer" style="color: var(--color-text);">☰</button>
        <span class="text-sm font-medium flex-1 truncate" style="color: var(--color-text);">
          {{ store.currentSession?.title || 'AI Chat Mini' }}
        </span>
        <button @click="settingsOpen = true" class="text-sm cursor-pointer" style="color: var(--color-text-secondary);">⚙️</button>
        <ThemeToggle />
      </div>

      <!-- Desktop settings trigger row (inside chat header area) -->
      <div class="hidden md:flex items-center justify-end gap-2 px-4 py-2">
        <button @click="settingsOpen = true" class="text-sm px-3 py-1.5 rounded-lg transition-colors duration-200 cursor-pointer"
          style="color: var(--color-text-secondary);" title="Settings">
          ⚙️ Settings
        </button>
        <ThemeToggle />
      </div>

      <ChatWindow />
      <InputBar />
    </div>

    <SettingsPanel :visible="settingsOpen" @close="settingsOpen = false" />
  </div>
</template>

<style scoped>
.slide-left-enter-active, .slide-left-leave-active { transition: all 0.3s ease; }
.slide-left-enter-from, .slide-left-leave-to { opacity: 0; }
.slide-left-enter-from > div:first-child, .slide-left-leave-to > div:first-child { transform: translateX(-100%); }
</style>
```

- [ ] **Step 2: Verify full app works**

Start both backend and frontend:
```bash
# Terminal 1
cd backend && python main.py

# Terminal 2
cd frontend && npm run dev
```
Open http://localhost:5173. Expected: full chat interface with sidebar, theme toggle, settings panel.

- [ ] **Step 3: Commit**

```bash
git add frontend/src/App.vue
git commit -m "feat: assemble all components in App.vue with responsive layout"
```

---

## Task 11: Docker Deployment

**Files:**
- Create: `backend/Dockerfile`
- Create: `frontend/Dockerfile`
- Create: `nginx/default.conf`
- Create: `docker-compose.yml`

- [ ] **Step 1: Create backend/Dockerfile**

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /app/data

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Create frontend/Dockerfile**

```dockerfile
FROM node:20-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
```

- [ ] **Step 3: Create nginx/default.conf**

```nginx
server {
    listen 80;
    server_name localhost;

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 300s;
    }
}
```

- [ ] **Step 4: Create docker-compose.yml**

```yaml
version: "3.8"

services:
  backend:
    build: ./backend
    volumes:
      - db_data:/app/data
      - ./backend/config.yaml:/app/config.yaml:ro
    environment:
      - DEEPSEEK_CHAT_API_KEY=${DEEPSEEK_CHAT_API_KEY:-}
    restart: unless-stopped

  frontend:
    build: ./frontend
    ports:
      - "80:80"
    volumes:
      - ./nginx/default.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - backend
    restart: unless-stopped

volumes:
  db_data:
```

- [ ] **Step 5: Test Docker build**

```bash
docker compose build
docker compose up -d
```
Open http://localhost. Expected: full working app.

- [ ] **Step 6: Commit**

```bash
git add backend/Dockerfile frontend/Dockerfile nginx/default.conf docker-compose.yml
git commit -m "feat: Docker Compose deployment with nginx reverse proxy"
```

---

## Task 12: README

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create README.md**

```markdown
# AI Chat Mini

A multi-turn AI chat web app with streaming output, session management, and multi-model switching.

## Features

- Multi-turn conversation with context memory
- Streaming output (typewriter effect)
- Session management (create, switch, delete, export)
- Multi-model support (any OpenAI-compatible API)
- Model switching + temperature adjustment
- Markdown rendering + code syntax highlighting
- Dark / Light theme toggle
- Responsive design (desktop + mobile)
- Docker one-click deployment

## Tech Stack

- **Backend:** Python, FastAPI, SQLite (aiosqlite), openai SDK
- **Frontend:** Vue3, TypeScript, Vite, TailwindCSS, Pinia
- **Deploy:** Docker Compose, Nginx

## Quick Start

### Prerequisites

- Python 3.11+ and Node.js 20+ (for local dev)
- OR Docker + Docker Compose (for container deploy)

### 1. Configure Models

Edit `backend/config.yaml`:

```yaml
models:
  - name: "DeepSeek Chat"
    id: "deepseek-chat"
    base_url: "https://api.deepseek.com/v1"
    api_key: "sk-your-key-here"
```

Or set env vars: `DEEPSEEK_CHAT_API_KEY=sk-xxx`

### 2a. Local Development

```bash
# Backend
cd backend
pip install -r requirements.txt
python main.py

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 2b. Docker Deployment

```bash
docker compose up -d
```

Open http://localhost

## Project Structure

```
├── backend/         # FastAPI backend
├── frontend/        # Vue3 frontend
├── nginx/           # Nginx config
├── docker-compose.yml
└── README.md
```

## License

MIT
```

- [ ] **Step 2: Create .gitignore**

```
# Python
__pycache__/
*.pyc
backend/data/

# Node
node_modules/
frontend/dist/

# IDE
.vscode/
.idea/

# Env
.env
*.log

# Superpowers
.superpowers/
```

- [ ] **Step 3: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: add README with setup instructions and .gitignore"
```
