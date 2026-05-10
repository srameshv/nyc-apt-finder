import asyncio
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date

import bleach
from playwright.async_api import Browser, BrowserContext, Page

from app.config import settings

logger = logging.getLogger(__name__)


def _safe_proxy_url(url: str | None) -> str:
    if not url:
        return "none"
    return re.sub(r"://[^@]+@", "://***@", url)


def sanitize_description(raw: str | None) -> str:
    """Strip all HTML from scraped listing descriptions before storage."""
    if not raw:
        return ""
    return bleach.clean(raw, tags=[], attributes={}, strip=True).strip()


@dataclass
class SearchParams:
    min_price: int | None = None
    max_price: int | None = None
    min_beds: float = 0
    neighborhoods: list[str] = field(default_factory=list)
    max_pages: int = 5


@dataclass
class RawListing:
    platform: str
    source_url: str
    source_id: str | None
    address: str
    unit: str | None
    price: int
    beds: float
    baths: float
    sqft: int | None
    amenities: list[str]
    description: str          # always sanitized plain text
    available_date: date | None
    images: list[str]
    neighborhood: str | None
    latitude: float | None
    longitude: float | None
    raw_json: dict = field(default_factory=dict)


class BaseScraper(ABC):
    def __init__(self, browser: Browser) -> None:
        self.browser = browser
        proxy_url = settings.proxy_url
        self.proxy: dict | None = None
        if proxy_url:
            self.proxy = {"server": proxy_url}
        logger.info("Scraper %s init proxy=%s", self.__class__.__name__, _safe_proxy_url(proxy_url))

    async def _new_context(self) -> BrowserContext:
        ctx_kwargs: dict = {
            "user_agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "viewport": {"width": 1280, "height": 800},
            "locale": "en-US",
        }
        if self.proxy:
            ctx_kwargs["proxy"] = self.proxy
        return await self.browser.new_context(**ctx_kwargs)

    async def _get_page(self, url: str) -> tuple[Page, BrowserContext]:
        ctx = await self._new_context()
        page = await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        await asyncio.sleep(settings.scraper_delay_seconds)
        return page, ctx

    def _build_raw_listing(self, **kwargs) -> RawListing:
        """Single factory — sanitizes description here so all scrapers are covered."""
        kwargs["description"] = sanitize_description(kwargs.get("description"))
        return RawListing(**kwargs)

    @abstractmethod
    async def search(self, params: SearchParams) -> list[RawListing]:
        ...
