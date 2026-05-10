from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends

from app.auth import require_auth

router = APIRouter(prefix="/scrape", tags=["scrape"], dependencies=[Depends(require_auth)])

_last_run: dict[str, datetime | None] = {
    "scrape": None,
    "enrich": None,
    "score": None,
    "digest": None,
}


@router.post("/run", status_code=202)
async def trigger_scrape(background_tasks: BackgroundTasks) -> dict:
    from app.tasks.scheduler import (
        run_scrape_job, run_enrichment_job, run_scoring_job
    )

    async def _pipeline():
        await run_scrape_job()
        _last_run["scrape"] = datetime.now(timezone.utc)
        await run_enrichment_job()
        _last_run["enrich"] = datetime.now(timezone.utc)
        await run_scoring_job()
        _last_run["score"] = datetime.now(timezone.utc)

    background_tasks.add_task(_pipeline)
    return {"status": "accepted", "message": "Scrape pipeline started in background"}


@router.get("/status")
async def scrape_status() -> dict:
    return {
        "last_scrape": _last_run["scrape"],
        "last_enrich": _last_run["enrich"],
        "last_score": _last_run["score"],
        "last_digest": _last_run["digest"],
    }
