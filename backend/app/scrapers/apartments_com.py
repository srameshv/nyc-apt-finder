import logging
import re
from datetime import date

from bs4 import BeautifulSoup
from playwright.async_api import Browser

from app.config import settings
from app.scrapers.base import BaseScraper, RawListing, SearchParams

logger = logging.getLogger(__name__)

_PRICE_RE = re.compile(r"\$?([\d,]+)")


class ApartmentsComScraper(BaseScraper):
    BASE_URL = "https://www.apartments.com/new-york-ny/"

    def __init__(self, browser: Browser) -> None:
        super().__init__(browser)

    async def search(self, params: SearchParams) -> list[RawListing]:
        if not settings.scraper_enabled:
            return []

        results: list[RawListing] = []
        for page_num in range(1, params.max_pages + 1):
            url = self._build_url(params, page_num)
            logger.info("Apartments.com scraping page %d", page_num)
            try:
                listings = await self._scrape_page(url)
                if not listings:
                    break
                results.extend(listings)
            except Exception:
                logger.exception("Apartments.com error on page %d", page_num)
                break

        logger.info("Apartments.com found %d listings", len(results))
        return results

    def _build_url(self, params: SearchParams, page: int) -> str:
        filters: list[str] = []
        if params.max_price:
            filters.append(f"max-price-{params.max_price}")
        if params.min_beds > 0:
            filters.append(f"min-{int(params.min_beds)}-bedrooms")
        base = self.BASE_URL
        if filters:
            base += "-".join(filters) + "/"
        if page > 1:
            base += f"{page}/"
        return base

    async def _scrape_page(self, url: str) -> list[RawListing]:
        page, ctx = await self._get_page(url)
        try:
            html = await page.content()
            soup = BeautifulSoup(html, "lxml")
            items = soup.select("article.placard") or soup.select("[data-listingid]")
            return [r for item in items for r in [self._parse_item(item)] if r]
        finally:
            await ctx.close()

    def _parse_item(self, item) -> RawListing | None:
        title_tag = item.select_one(".property-title") or item.select_one(".js-placardTitle")
        if not title_tag:
            return None
        address = title_tag.get_text(strip=True)

        link_tag = item.select_one("a[href]")
        source_url = link_tag["href"] if link_tag else ""
        if source_url and not source_url.startswith("http"):
            source_url = "https://www.apartments.com" + source_url

        price_tag = item.select_one(".property-pricing") or item.select_one(".price-range")
        price_text = price_tag.get_text(strip=True) if price_tag else "0"
        price_match = _PRICE_RE.search(price_text)
        price_cents = int(price_match.group(1).replace(",", "")) * 100 if price_match else 0

        beds_tag = item.select_one(".property-beds") or item.select_one("[data-beds]")
        beds_text = beds_tag.get_text(strip=True) if beds_tag else "0"
        beds_match = re.search(r"(\d+)", beds_text)
        beds = float(beds_match.group(1)) if beds_match else 0.0

        listing_id = item.get("data-listingid", "")
        hood_tag = item.select_one(".property-neighborhood") or item.select_one(".neighborhood")
        neighborhood = hood_tag.get_text(strip=True) if hood_tag else None

        img_tag = item.select_one("img[src]")
        images = [img_tag["src"]] if img_tag else []

        return self._build_raw_listing(
            platform="apartments_com",
            source_url=source_url,
            source_id=str(listing_id) or None,
            address=address,
            unit=None,
            price=price_cents,
            beds=beds,
            baths=0.0,
            sqft=None,
            amenities=[],
            description="",
            available_date=None,
            images=images,
            neighborhood=neighborhood,
            latitude=None,
            longitude=None,
            raw_json={},
        )
