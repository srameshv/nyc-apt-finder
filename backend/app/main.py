import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.tasks.scheduler import scheduler
    scheduler.start()
    logger.info("Scheduler started")
    yield
    scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")


app = FastAPI(title="NYC Apartment Finder", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

from app.routers import listings, pipeline, preferences, scrape  # noqa: E402

app.include_router(listings.router, prefix="/api")
app.include_router(pipeline.router, prefix="/api")
app.include_router(preferences.router, prefix="/api")
app.include_router(scrape.router, prefix="/api")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
