"""
FastAPI main application.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers import bilibili, session, favorites

app = FastAPI(title="Dy2Scroll Backend", version="2.0.0")

# ─── CORS ────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Startup ─────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    init_db()


# ─── Health Check ────────────────────────────────────────────────────
@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "2.0.0"}


# ─── Include routers ────────────────────────────────────────────────
app.include_router(bilibili.router)
app.include_router(session.router)
app.include_router(favorites.router)
