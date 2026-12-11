import time

import httpx
from fastapi import HTTPException, status

NBU_URL = "https://bank.gov.ua/NBU_Exchange/exchange?json"
CACHE_TTL = 3600

_cache: dict = {"rates": None, "date": None, "fetched_at": 0.0}


def _download() -> tuple[dict[str, float], str]:
    response = httpx.get(NBU_URL, timeout=10)
    response.raise_for_status()
    data = response.json()
    rates = {item["CurrencyCodeL"]: item["Amount"] / item["Units"] for item in data}
    return rates, data[0]["StartDate"]


def get_rates() -> dict:
    fresh = time.time() - _cache["fetched_at"] < CACHE_TTL
    if _cache["rates"] is None or not fresh:
        try:
            _cache["rates"], _cache["date"] = _download()
            _cache["fetched_at"] = time.time()
        except (httpx.HTTPError, ValueError, KeyError, IndexError, ZeroDivisionError):
            if _cache["rates"] is None:
                raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "NBU API is unavailable")
            return {"date": _cache["date"], "rates": _cache["rates"], "stale": True}
    return {"date": _cache["date"], "rates": _cache["rates"], "stale": False}


def rate_for(currency: str) -> float:
    currency = currency.upper()
    if currency == "UAH":
        return 1.0
    rates = get_rates()["rates"]
    if currency not in rates:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown currency: {currency}")
    return rates[currency]
