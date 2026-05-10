import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(timezone="America/New_York")


async def run_scrape_job() -> None:
    from playwright.async_api import async_playwright

    from app.deduplication.matcher import deduplicate
    from app.scrapers.base import SearchParams
    from app.scrapers.craigslist import CraigslistScraper
    from app.scrapers.streeteasy import StreetEasyScraper
    from app.scrapers.zumper import ZumperScraper

    logger.info("Scrape job starting")
    params = SearchParams(max_pages=5)

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            se = StreetEasyScraper(browser)
            zp = ZumperScraper(browser)
            cl = CraigslistScraper()

            se_results, zp_results, cl_results = await asyncio.gather(
                se.search(params),
                zp.search(params),
                cl.search(params),
            )
        finally:
            await browser.close()

    all_raw = se_results + zp_results + cl_results
    logger.info("Scrape job: %d total raw listings", len(all_raw))

    async with AsyncSessionLocal() as session:
        await deduplicate(all_raw, session)

    logger.info("Scrape job complete")


async def run_enrichment_job() -> None:
    from app.enrichment.nyc_open_data import enrich_all_listings

    logger.info("Enrichment job starting")
    async with AsyncSessionLocal() as session:
        await enrich_all_listings(session)
    logger.info("Enrichment job complete")


async def run_scoring_job() -> None:
    from app.scoring.engine import score_all_listings

    logger.info("Scoring job starting")
    async with AsyncSessionLocal() as session:
        await score_all_listings(session)
    logger.info("Scoring job complete")


async def run_digest_job() -> None:
    from app.digest.email import send_daily_digest

    logger.info("Digest job starting")
    async with AsyncSessionLocal() as session:
        await send_daily_digest(session)
    logger.info("Digest job complete")


scheduler.add_job(run_scrape_job, "cron", hour=6, minute=0, id="scrape")
scheduler.add_job(run_enrichment_job, "cron", hour=7, minute=0, id="enrich")
scheduler.add_job(run_scoring_job, "cron", hour=8, minute=0, id="score")
scheduler.add_job(run_digest_job, "cron", hour=9, minute=0, id="digest")
