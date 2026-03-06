"""
DisasterResponse AI  –  FastAPI Backend Entry Point
Run with:  uvicorn app.main:app --reload --port 8000
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import engine, Base
from app.routers import incidents, resources, evacuation, alerts, disasters

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()

# ── Create all DB tables (if they don't exist yet) ──────────────────────────
Base.metadata.create_all(bind=engine)

# ── FastAPI App ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="DisasterResponse AI",
    description=(
        "Emergency Management System – real-time disaster tracking, "
        "resource allocation, evacuation routing, and SMS alerting."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(incidents.router)
app.include_router(resources.router)
app.include_router(evacuation.router)
app.include_router(alerts.router)
app.include_router(disasters.router)


# ── Health Check ────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "version": "1.0.0"}


# ── Root ─────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Root"])
def root():
    return {
        "message": "DisasterResponse AI API is running.",
        "docs":    "/docs",
        "redoc":   "/redoc",
    }
