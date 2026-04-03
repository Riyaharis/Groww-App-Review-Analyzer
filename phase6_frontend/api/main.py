"""
Phase 6 — FastAPI application entry point.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()  # Load .env before anything reads os.getenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from phase6_frontend.api.routes import pipeline as pipeline_router
from phase6_frontend.api.routes import history as history_router
from phase6_frontend.api.routes import scheduler as scheduler_router
from phase6_frontend.api import scheduler_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler_service.start()
    yield
    scheduler_service.stop()


app = FastAPI(
    title="Groww App Reviews API",
    description="Backend API for the Groww App Reviews Analyzer dashboard.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pipeline_router.router, prefix="/api")
app.include_router(history_router.router, prefix="/api")
app.include_router(scheduler_router.router, prefix="/api")


@app.get("/health")
async def health_check() -> dict:
    return {"status": "ok"}
