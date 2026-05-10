import json
import logging
import re
from datetime import date

from playwright.async_api import Browser

from app.config import settings
from app.scrapers.base import BaseScraper, RawListing, SearchParams

logger = logging.getLogger(__name__)

_NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL)


class StreetEasyScraper(BaseScraper):
    BASE_URL = "https://streeteasy.com/for-rent/nyc"

    def __init__(self, browser: Browser) -> None:
        super().__init__(browser)

    async def search(self, params: SearchParams) -> list[RawListing]:
        if not settings.scraper_enabled:
            return []

        results: list[RawListing] = []
        for page_num in range(1, params.max_pages + 1):
            url = self._build_url(params, page_num)
            logger.info("StreetEasy scraping page %d: %s", page_num, url)
            try:
                listings = await self._scrape_page(url)
                if not listings:
                    break
                results.extend(listings)
            except Exception:
                logger.exception("StreetEasy error on page %d", page_num)
                break

        logger.info("StreetEasy found %d listings", len(results))
        return results

    def _build_url(self, params: SearchParams, page: int) -> str:
        parts = [self.BASE_URL]
        filters: list[str] = []
        if params.min_price:
            filters.append(f"price>={params.min_price}")
        if params.max_price:
            filters.append(f"price<={params.max_price}")
        if params.min_beds > 0:
            filters.append(f"beds>={int(params.min_beds)}")
        if params.neighborhoods:
            hoods = "|".join(params.neighborhoods)
            filters.append(f"area={hoods}")
        if filters:
            parts.append("?filters=" + ",".join(filters))
        if page > 1:
            sep = "&" if "?" in parts[-1] else "?"
            parts[-1] += f"{sep}page={page}"
        return "".join(parts)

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
            logger.warning("StreetEasy: no __NEXT_DATA__ found")
            return []

        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            logger.warning("StreetEasy: failed to parse __NEXT_DATA__")
            return []

        listings_raw: list = []
        # Navigate the Next.js page props structure
        try:
            props = data["props"]["pageProps"]
            listings_raw = (
                props.get("listings", [])
                or props.get("searchResults", {}).get("listings", [])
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
                logger.debug("StreetEasy: skipped malformed listing", exc_info=True)

        return results

    def _parse_listing(self, item: dict) -> RawListing | None:
        address = item.get("address") or item.get("building", {}).get("address")
        if not address:
            return None

        price_raw = item.get("price") or item.get("priceFormatted", "0")
        price = int(re.sub(r"[^\d]", "", str(price_raw))) if price_raw else 0
        price_cents = price * 100 if price < 100_000 else price

        images_raw = item.get("photos", []) or item.get("images", [])
        images = [
            img.get("url") or img if isinstance(img, str) else ""
            for img in images_raw
        ]
        images = [i for i in images if i]

        lat = item.get("latitude") or item.get("geocodedPoint", {}).get("lat")
        lng = item.get("longitude") or item.get("geocodedPoint", {}).get("lng")

        avail_raw = item.get("availableFrom") or item.get("noFeeAvailableFrom")
        avail_date: date | None = None
        if avail_raw:
            try:
                avail_date = date.fromisoformat(str(avail_raw)[:10])
            except ValueError:
                pass

        listing_id = str(item.get("id", ""))
        source_url = f"https://streeteasy.com/rental/{listing_id}" if listing_id else item.get("url", "")

        return self._build_raw_listing(
            platform="streeteasy",
            source_url=source_url,
            source_id=listing_id or None,
            address=address,
            unit=item.get("unit") or item.get("unitNumber"),
            price=price_cents,
            beds=float(item.get("beds", 0) or 0),
            baths=float(item.get("baths", 0) or 0),
            sqft=item.get("sqft") or item.get("size"),
            amenities=item.get("amenities", []) or [],
            description=item.get("description", ""),
            available_date=avail_date,
            images=images,
            neighborhood=item.get("area") or item.get("neighborhood"),
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
            raw_json=item,
        )
