import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.api.routes import router
from app.core.config import settings
from app.services.detector import detector
from app.services.depth_estimation_service import depth_estimator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        await run_in_threadpool(detector.load)
    except Exception:
        logger.exception("YOLO model initialization failed; health endpoints remain available.")
    try:
        await run_in_threadpool(depth_estimator.load)
    except Exception:
        logger.exception("Metric depth model initialization failed; object detection remains available.")
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/")
async def root() -> JSONResponse:
    return JSONResponse({"name": settings.app_name, "docs": "/docs"})
