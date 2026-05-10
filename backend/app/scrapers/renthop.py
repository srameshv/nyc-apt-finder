import json
import logging
import re

from playwright.async_api import Browser

from app.config import settings
from app.scrapers.base import BaseScraper, RawListing, SearchParams

logger = logging.getLogger(__name__)

_NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)


class RentHopScraper(BaseScraper):
    BASE_URL = "https://www.renthop.com/nyc/apartments-for-rent"

    def __init__(self, browser: Browser) -> None:
        super().__init__(browser)

    async def search(self, params: SearchParams) -> list[RawListing]:
        if not settings.scraper_enabled:
            return []

        results: list[RawListing] = []
        for page_num in range(1, params.max_pages + 1):
            url = self._build_url(params, page_num)
            logger.info("RentHop scraping page %d", page_num)
            try:
                listings = await self._scrape_page(url)
                if not listings:
                    break
                results.extend(listings)
            except Exception:
                logger.exception("RentHop error on page %d", page_num)
                break

        logger.info("RentHop found %d listings", len(results))
        return results

    def _build_url(self, params: SearchParams, page: int) -> str:
        qs: list[str] = []
        if params.min_price:
            qs.append(f"price_min={params.min_price}")
        if params.max_price:
            qs.append(f"price_max={params.max_price}")
        if params.min_beds > 0:
            qs.append(f"bedrooms_min={int(params.min_beds)}")
        if page > 1:
            qs.append(f"page={page}")
        qs_str = f"?{'&'.join(qs)}" if qs else ""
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
            return []
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            return []

        listings_raw: list = []
        try:
            listings_raw = data["props"]["pageProps"].get("listings", [])
        except (KeyError, TypeError):
            pass

        results = []
        for item in listings_raw:
            try:
                raw = self._parse_listing(item)
                if raw:
                    results.append(raw)
            except Exception:
                logger.debug("RentHop: skipped listing", exc_info=True)

        return results

    def _parse_listing(self, item: dict) -> RawListing | None:
        address = item.get("address") or item.get("street_address")
        if not address:
            return None

        price_raw = item.get("price") or item.get("rent", 0)
        price_match = re.search(r"([\d,]+)", str(price_raw))
        price_cents = int(price_match.group(1).replace(",", "")) * 100 if price_match else 0

        listing_id = str(item.get("id", ""))
        source_url = item.get("url", "") or f"https://www.renthop.com/listings/{listing_id}"

        images_raw = item.get("photos", []) or item.get("images", [])
        images = [img.get("url", "") if isinstance(img, dict) else str(img) for img in images_raw]
        images = [i for i in images if i]

        return self._build_raw_listing(
            platform="renthop",
            source_url=source_url,
            source_id=listing_id or None,
            address=address,
            unit=item.get("unit"),
            price=price_cents,
            beds=float(item.get("bedrooms", 0) or 0),
            baths=float(item.get("bathrooms", 0) or 0),
            sqft=item.get("size"),
            amenities=item.get("amenities", []) or [],
            description=item.get("description", ""),
            available_date=None,
            images=images,
            neighborhood=item.get("neighborhood"),
            latitude=float(item["latitude"]) if item.get("latitude") else None,
            longitude=float(item["longitude"]) if item.get("longitude") else None,
            raw_json=item,
        )
