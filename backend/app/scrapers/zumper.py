import json
import logging
import re
from datetime import date

from playwright.async_api import Browser

from app.config import settings
from app.scrapers.base import BaseScraper, RawListing, SearchParams

logger = logging.getLogger(__name__)

_NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)


class ZumperScraper(BaseScraper):
    BASE_URL = "https://www.zumper.com/apartments-for-rent/new-york-city-ny"

    def __init__(self, browser: Browser) -> None:
        super().__init__(browser)

    async def search(self, params: SearchParams) -> list[RawListing]:
        if not settings.scraper_enabled:
            return []

        results: list[RawListing] = []
        for page_num in range(1, params.max_pages + 1):
            url = self._build_url(params, page_num)
            logger.info("Zumper scraping page %d: %s", page_num, url)
            try:
                listings = await self._scrape_page(url)
                if not listings:
                    break
                results.extend(listings)
            except Exception:
                logger.exception("Zumper error on page %d", page_num)
                break

        logger.info("Zumper found %d listings", len(results))
        return results

    def _build_url(self, params: SearchParams, page: int) -> str:
        qs_parts: list[str] = []
        if params.min_price:
            qs_parts.append(f"min_price={params.min_price}")
        if params.max_price:
            qs_parts.append(f"max_price={params.max_price}")
        if params.min_beds > 0:
            qs_parts.append(f"min_beds={int(params.min_beds)}")
        if page > 1:
            qs_parts.append(f"page_size=20&page={page}")
        qs = "?" + "&".join(qs_parts) if qs_parts else ""
        return f"{self.BASE_URL}{qs}"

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
            logger.warning("Zumper: no __NEXT_DATA__ found")
            return []

        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            logger.warning("Zumper: failed to parse __NEXT_DATA__")
            return []

        listings_raw: list = []
        try:
            props = data["props"]["pageProps"]
            listings_raw = (
                props.get("listings", [])
                or props.get("initialListings", [])
                or []
            )
        except (KeyError, TypeError):
            pass

        results = []
        for item in listings_raw:
            try:
                raw = self._parse_listing(item)
                if raw:
                    results.append(raw)
            except Exception:
                logger.debug("Zumper: skipped malformed listing", exc_info=True)

        return results

    def _parse_listing(self, item: dict) -> RawListing | None:
        address = item.get("address")
        if not address:
            return None

        price_raw = item.get("price") or item.get("pricingMin", 0)
        price_cents = int(price_raw) * 100 if price_raw else 0

        images = [
            img.get("src") or img.get("url", "")
            for img in (item.get("photos") or item.get("media") or [])
            if isinstance(img, dict)
        ]
        images = [i for i in images if i]

        lat = item.get("latitude") or (item.get("location") or {}).get("lat")
        lng = item.get("longitude") or (item.get("location") or {}).get("lng")

        avail_raw = item.get("availableDate") or item.get("moveInDate")
        avail_date: date | None = None
        if avail_raw:
            try:
                avail_date = date.fromisoformat(str(avail_raw)[:10])
            except ValueError:
                pass

        listing_id = str(item.get("id", "") or item.get("zpid", ""))
        source_url = item.get("url", "") or f"https://www.zumper.com/apartments-for-rent/p{listing_id}"

        amenities_raw = item.get("amenities", []) or []
        if isinstance(amenities_raw, dict):
            amenities = [k for k, v in amenities_raw.items() if v]
        else:
            amenities = list(amenities_raw)

        return self._build_raw_listing(
            platform="zumper",
            source_url=source_url,
            source_id=listing_id or None,
            address=address,
            unit=item.get("unit") or item.get("unitNumber"),
            price=price_cents,
            beds=float(item.get("bedrooms", 0) or item.get("beds", 0) or 0),
            baths=float(item.get("bathrooms", 0) or item.get("baths", 0) or 0),
            sqft=item.get("sqft") or item.get("squareFeet"),
            amenities=amenities,
            description=item.get("description", ""),
            available_date=avail_date,
            images=images,
            neighborhood=item.get("neighborhood") or item.get("area"),
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
            raw_json=item,
        )
