from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from db.database import init_db, close_db
from routers import sessions, chat, models
from config import load_config
from services.model import seed_from_config


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    config = load_config()
    await seed_from_config(config.get("models", []))
    yield
    await close_db()


app = FastAPI(title="AI Chat Mini", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sessions.router)
app.include_router(chat.router)
app.include_router(models.router)

if __name__ == "__main__":
    import uvicorn
    from config import load_config

    cfg = load_config().get("server", {})
    uvicorn.run("main:app", host=cfg.get("host", "0.0.0.0"), port=cfg.get("port", 8000), reload=True)
