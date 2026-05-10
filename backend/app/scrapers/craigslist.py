import logging
import re
from datetime import date

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.scrapers.base import RawListing, SearchParams, sanitize_description

logger = logging.getLogger(__name__)

_PRICE_RE = re.compile(r"\$?([\d,]+)")


class CraigslistScraper:
    """Plain HTTP scraper — Craigslist renders HTML server-side, no Playwright needed."""

    BASE_URL = "https://newyork.craigslist.org/search/apa"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    async def search(self, params: SearchParams) -> list[RawListing]:
        if not settings.scraper_enabled:
            return []

        results: list[RawListing] = []
        async with httpx.AsyncClient(headers=self.HEADERS, follow_redirects=True, timeout=20) as client:
            for page_num in range(params.max_pages):
                url = self._build_url(params, page_num)
                logger.info("Craigslist scraping offset %d: %s", page_num * 120, url)
                try:
                    listings = await self._scrape_page(client, url)
                    if not listings:
                        break
                    results.extend(listings)
                    await self._delay()
                except Exception:
                    logger.exception("Craigslist error at offset %d", page_num * 120)
                    break

        logger.info("Craigslist found %d listings", len(results))
        return results

    def _build_url(self, params: SearchParams, page_num: int) -> str:
        qs: list[str] = ["hasPic=1", "availabilityMode=0"]
        if params.max_price:
            qs.append(f"max_price={params.max_price}")
        if params.min_price:
            qs.append(f"min_price={params.min_price}")
        if params.min_beds > 0:
            qs.append(f"min_bedrooms={int(params.min_beds)}")
        offset = page_num * 120
        if offset:
            qs.append(f"s={offset}")
        return f"{self.BASE_URL}?{'&'.join(qs)}"

    async def _scrape_page(self, client: httpx.AsyncClient, url: str) -> list[RawListing]:
        resp = await client.get(url)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        items = soup.select("li.cl-search-result")
        if not items:
            items = soup.select(".result-row")
        return [r for item in items for r in [self._parse_item(item)] if r]

    def _parse_item(self, item) -> RawListing | None:
        title_tag = item.select_one("a.cl-app-anchor") or item.select_one(".result-title")
        if not title_tag:
            return None
        title = title_tag.get_text(strip=True)
        source_url = title_tag.get("href", "")
        if not source_url.startswith("http"):
            source_url = "https://newyork.craigslist.org" + source_url

        price_tag = item.select_one(".priceinfo") or item.select_one(".result-price")
        price_text = price_tag.get_text(strip=True) if price_tag else "0"
        price_match = _PRICE_RE.search(price_text)
        price_cents = int(price_match.group(1).replace(",", "")) * 100 if price_match else 0

        meta = item.select_one(".housing") or item.select_one(".result-meta")
        meta_text = meta.get_text(strip=True) if meta else ""
        beds_match = re.search(r"(\d+)br", meta_text)
        baths_match = re.search(r"([\d.]+)ba", meta_text)
        beds = float(beds_match.group(1)) if beds_match else 0.0
        baths = float(baths_match.group(1)) if baths_match else 0.0

        hood_tag = item.select_one(".result-hood") or item.select_one(".cl-app-anchor--subdued")
        neighborhood = hood_tag.get_text(strip=True).strip("() ") if hood_tag else None

        listing_id = item.get("data-pid") or ""

        return RawListing(
            platform="craigslist",
            source_url=source_url,
            source_id=listing_id or None,
            address=title,
            unit=None,
            price=price_cents,
            beds=beds,
            baths=baths,
            sqft=None,
            amenities=[],
            description=sanitize_description(title),
            available_date=None,
            images=[],
            neighborhood=neighborhood,
            latitude=None,
            longitude=None,
            raw_json={},
        )

    async def _delay(self) -> None:
        import asyncio
        await asyncio.sleep(settings.scraper_delay_seconds)
