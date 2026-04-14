import uuid
from db.database import db_session
from openai import AsyncOpenAI


def _mask_api_key(key: str) -> str:
    if len(key) <= 6:
        return "***"
    return key[:3] + "***" + key[-3:]


async def list_models() -> list[dict]:
    async with db_session() as db:
        cursor = await db.execute("SELECT * FROM models ORDER BY created_at ASC")
        rows = await cursor.fetchall()
        result = []
        for row in rows:
            d = dict(row)
            d["api_key_masked"] = _mask_api_key(d.pop("api_key"))
            result.append(d)
        return result


async def get_model(model_id: str) -> dict | None:
    async with db_session() as db:
        cursor = await db.execute("SELECT * FROM models WHERE id = ?", (model_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_model_by_model_id(model_id: str) -> dict | None:
    async with db_session() as db:
        cursor = await db.execute("SELECT * FROM models WHERE model_id = ?", (model_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_model(name: str, model_id: str, base_url: str, api_key: str) -> dict:
    async with db_session() as db:
        row_id = str(uuid.uuid4())
        await db.execute(
            "INSERT INTO models (id, name, model_id, base_url, api_key) VALUES (?, ?, ?, ?, ?)",
            (row_id, name, model_id, base_url, api_key),
        )
        await db.commit()
        return {"id": row_id, "name": name, "model_id": model_id, "base_url": base_url, "api_key_masked": _mask_api_key(api_key)}


async def update_model(row_id: str, name: str | None = None, model_id: str | None = None,
                       base_url: str | None = None, api_key: str | None = None) -> dict | None:
    async with db_session() as db:
        fields, values = [], []
        if name is not None:
            fields.append("name = ?")
            values.append(name)
        if model_id is not None:
            fields.append("model_id = ?")
            values.append(model_id)
        if base_url is not None:
            fields.append("base_url = ?")
            values.append(base_url)
        if api_key is not None:
            fields.append("api_key = ?")
            values.append(api_key)
        if not fields:
            return await get_model(row_id)
        values.append(row_id)
        await db.execute(f"UPDATE models SET {', '.join(fields)} WHERE id = ?", values)
        await db.commit()
    model = await get_model(row_id)
    if model:
        model["api_key_masked"] = _mask_api_key(model.pop("api_key"))
    return model


async def delete_model(row_id: str) -> bool:
    async with db_session() as db:
        cursor = await db.execute("DELETE FROM models WHERE id = ?", (row_id,))
        await db.commit()
        return cursor.rowcount > 0


async def test_connection(model_id: str, base_url: str, api_key: str) -> dict:
    try:
        client = AsyncOpenAI(base_url=base_url, api_key=api_key, timeout=30.0)
        await client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": "hi"}],
            max_tokens=1,
        )
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


async def test_connection_by_id(row_id: str) -> dict:
    model = await get_model(row_id)
    if not model:
        return {"success": False, "error": "Model not found"}
    return await test_connection(model["model_id"], model["base_url"], model["api_key"])


async def seed_from_config(models_config: list[dict]):
    """Migrate models from config.yaml to DB if models table is empty."""
    async with db_session() as db:
        cursor = await db.execute("SELECT COUNT(*) FROM models")
        count = (await cursor.fetchone())[0]
        if count > 0:
            return
        for m in models_config:
            row_id = str(uuid.uuid4())
            await db.execute(
                "INSERT INTO models (id, name, model_id, base_url, api_key) VALUES (?, ?, ?, ?, ?)",
                (row_id, m["name"], m["id"], m["base_url"], m.get("api_key", "")),
            )
        await db.commit()
