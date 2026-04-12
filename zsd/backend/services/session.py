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
    lines = [f"# {session['title']}\n"]
    for msg in messages:
        role = "User" if msg["role"] == "user" else "Assistant"
        lines.append(f"**{role}:**\n\n{msg['content']}\n")
    return "\n".join(lines)
