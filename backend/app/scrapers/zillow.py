import json
import logging
import re
from datetime import date

from playwright.async_api import Browser

from app.config import settings
from app.scrapers.base import BaseScraper, RawListing, SearchParams

logger = logging.getLogger(__name__)

_NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)


class ZillowScraper(BaseScraper):
    BASE_URL = "https://www.zillow.com/new-york-ny/rentals/"

    def __init__(self, browser: Browser) -> None:
        super().__init__(browser)

    async def search(self, params: SearchParams) -> list[RawListing]:
        if not settings.scraper_enabled:
            return []

        results: list[RawListing] = []
        for page_num in range(1, params.max_pages + 1):
            url = self._build_url(params, page_num)
            logger.info("Zillow scraping page %d", page_num)
            try:
                listings = await self._scrape_page(url)
                if not listings:
                    break
                results.extend(listings)
            except Exception:
                logger.exception("Zillow error on page %d", page_num)
                break

        logger.info("Zillow found %d listings", len(results))
        return results

    def _build_url(self, params: SearchParams, page: int) -> str:
        qs: list[str] = []
        if params.max_price:
            qs.append(f"price-max={params.max_price}")
        if params.min_beds > 0:
            qs.append(f"beds-min={int(params.min_beds)}")
        qs_str = f"?{'&'.join(qs)}" if qs else ""
        if page > 1:
            return f"{self.BASE_URL}{page}_p/{qs_str}"
        return f"{self.BASE_URL}{qs_str}"

    async def _scrape_page(self, url: str) -> list[RawListing]:
        page, ctx = await self._get_page(url)
        try:
            html = await page.content()
            return self._parse_next_data(html)
        finally:
            await ctx.close()

    def _parse_next_data(self, html: str) -> list[RawListing]:
        m = _NEXT_DATA_RE.search(html)
        if not m:
            logger.warning("Zillow: no __NEXT_DATA__ found")
            return []
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            return []

        listings_raw: list = []
        try:
            cat1 = data["props"]["pageProps"]["searchPageState"]["cat1"]
            listings_raw = cat1["searchResults"]["listResults"]
        except (KeyError, TypeError):
            pass

        results = []
        for item in listings_raw:
            try:
                raw = self._parse_listing(item)
                if raw:
                    results.append(raw)
            except Exception:
                logger.debug("Zillow: skipped malformed listing", exc_info=True)

        return results

    def _parse_listing(self, item: dict) -> RawListing | None:
        address = item.get("address")
        if not address:
            return None

        price_raw = item.get("price", "")
        price_match = re.search(r"([\d,]+)", str(price_raw))
        price_cents = int(price_match.group(1).replace(",", "")) * 100 if price_match else 0

        details = item.get("hdpData", {}).get("homeInfo", {})
        lat = item.get("latLong", {}).get("latitude") or details.get("latitude")
        lng = item.get("latLong", {}).get("longitude") or details.get("longitude")

        images = item.get("carouselPhotos", [])
        image_urls = [img.get("url", "") for img in images if isinstance(img, dict)]
        image_urls = [u for u in image_urls if u]

        listing_id = str(item.get("zpid", ""))
        source_url = item.get("detailUrl", "")
        if source_url and not source_url.startswith("http"):
            source_url = "https://www.zillow.com" + source_url

        return self._build_raw_listing(
            platform="zillow",
            source_url=source_url,
            source_id=listing_id or None,
            address=address,
            unit=None,
            price=price_cents,
            beds=float(item.get("beds", 0) or 0),
            baths=float(item.get("baths", 0) or 0),
            sqft=item.get("area"),
            amenities=[],
            description=details.get("description", ""),
            available_date=None,
            images=image_urls,
            neighborhood=item.get("area"),
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
            raw_json=item,
        )
