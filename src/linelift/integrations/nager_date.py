from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class Holiday:
    date: str
    local_name: str
    name: str
    country_code: str


class NagerDateClient:
    """Async Nager.Date public holiday client with timeout, TTL cache, and loading hook."""

    BASE_URL = "https://date.nager.at/api/v3"

    def __init__(
        self,
        timeout: float = 8.0,
        cache_ttl: int = 3600,
        on_loading: Callable[[bool], None] | None = None,
    ) -> None:
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self.on_loading = on_loading
        self._cache: dict[tuple[int, str], tuple[float, list[Holiday]]] = {}

    def _notify_loading(self, is_loading: bool) -> None:
        if self.on_loading is not None:
            self.on_loading(is_loading)

    async def get_public_holidays(
        self,
        year: int,
        country_code: str = "PH",
        force_refresh: bool = False,
    ) -> list[Holiday]:
        key = (year, country_code.upper())
        now = time.monotonic()

        if not force_refresh and key in self._cache:
            cached_at, holidays = self._cache[key]
            if now - cached_at < self.cache_ttl:
                return holidays

        self._notify_loading(True)
        url = f"{self.BASE_URL}/PublicHolidays/{year}/{key[1]}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                raw_items: list[dict[str, Any]] = response.json()

            holidays = [
                Holiday(
                    date=item["date"],
                    local_name=item.get("localName", ""),
                    name=item.get("name", ""),
                    country_code=item.get("countryCode", key[1]),
                )
                for item in raw_items
            ]
            self._cache[key] = (now, holidays)
            return holidays
        finally:
            self._notify_loading(False)

    async def is_holiday(self, iso_date: str, country_code: str = "PH") -> Holiday | None:
        year = int(iso_date.split("-")[0])
        holidays = await self.get_public_holidays(year=year, country_code=country_code)
        for holiday in holidays:
            if holiday.date == iso_date:
                return holiday
        return None
