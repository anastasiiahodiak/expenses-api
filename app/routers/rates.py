from fastapi import APIRouter, HTTPException, Query, status

from app.nbu import get_rates

router = APIRouter(tags=["rates"])


@router.get("/rates")
def rates(currencies: str = Query(default="USD,EUR,PLN", description="Коди валют через кому")):
    """Офіційні курси НБУ (гривень за 1 одиницю валюти)."""
    data = get_rates()
    wanted = [c.strip().upper() for c in currencies.split(",") if c.strip()]
    unknown = [c for c in wanted if c not in data["rates"]]
    if unknown:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown currency: {', '.join(unknown)}")
    return {
        "source": "НБУ",
        "date": data["date"],
        "stale": data["stale"],
        "rates": {c: round(data["rates"][c], 4) for c in wanted},
    }
