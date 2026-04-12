import aiosqlite
import os
from contextlib import asynccontextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "chat.db")

_db: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    global _db
    if _db is not None:
        return _db
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    _db = await aiosqlite.connect(DB_PATH)
    _db.row_factory = aiosqlite.Row
    await _db.execute("PRAGMA journal_mode=WAL")
    await _db.execute("PRAGMA foreign_keys=ON")
    return _db


@asynccontextmanager
async def db_session():
    db = await get_db()
    yield db


async def init_db():
    db = await get_db()
    sql_path = os.path.join(os.path.dirname(__file__), "init.sql")
    with open(sql_path) as f:
        await db.executescript(f.read())
    await db.commit()


async def close_db():
    global _db
    if _db is not None:
        await _db.close()
        _db = None
