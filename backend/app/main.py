import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import create_tables
from .routers import auth, subscriptions, analytics, alice

# Настройка логирования — видно в консоли при запуске uvicorn
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(title="SubTrack API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # в продакшене ограничить доменом фронтенда
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(subscriptions.router, prefix="/api/subscriptions", tags=["subscriptions"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
app.include_router(alice.router, prefix="/api/alice", tags=["alice"])


@app.on_event("startup")
def on_startup():
    create_tables()


@app.get("/api/health")
def health():
    return {"status": "ok"}
