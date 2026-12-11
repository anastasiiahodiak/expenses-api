import sqlite3
from datetime import date

from fastapi import APIRouter, Depends, Query

from app.db import get_db
from app.nbu import rate_for

router = APIRouter(prefix="/stats", tags=["stats"])


def period_filter(date_from: date | None, date_to: date | None) -> tuple[str, list]:
    conditions, params = [], []
    if date_from:
        conditions.append("e.spent_on >= ?")
        params.append(date_from.isoformat())
    if date_to:
        conditions.append("e.spent_on <= ?")
        params.append(date_to.isoformat())
    return (" WHERE " + " AND ".join(conditions) if conditions else ""), params


@router.get("/summary")
def summary(
    currency: str = Query(default="UAH", description="Валюта підсумку, напр. USD"),
    date_from: date | None = None,
    date_to: date | None = None,
    db: sqlite3.Connection = Depends(get_db),
):
    """Сума витрат за категоріями, перерахована в обрану валюту за курсом НБУ."""
    rate = rate_for(currency)
    where, params = period_filter(date_from, date_to)
    rows = db.execute(
        "SELECT c.name AS category, SUM(e.amount) AS total_uah, COUNT(*) AS count "
        "FROM expenses e JOIN categories c ON c.id = e.category_id" + where +
        " GROUP BY c.id ORDER BY total_uah DESC",
        params,
    ).fetchall()
    total_uah = sum(r["total_uah"] for r in rows)
    return {
        "currency": currency.upper(),
        "rate": round(rate, 4),
        "total_uah": round(total_uah, 2),
        "total": round(total_uah / rate, 2),
        "by_category": [
            {"category": r["category"], "count": r["count"],
             "total_uah": round(r["total_uah"], 2), "total": round(r["total_uah"] / rate, 2)}
            for r in rows
        ],
    }


@router.get("/monthly")
def monthly(
    currency: str = Query(default="UAH", description="Валюта підсумку, напр. EUR"),
    db: sqlite3.Connection = Depends(get_db),
):
    """Витрати по місяцях в обраній валюті."""
    rate = rate_for(currency)
    rows = db.execute(
        "SELECT substr(spent_on, 1, 7) AS month, SUM(amount) AS total_uah, COUNT(*) AS count "
        "FROM expenses GROUP BY month ORDER BY month DESC"
    ).fetchall()
    return {
        "currency": currency.upper(),
        "rate": round(rate, 4),
        "months": [
            {"month": r["month"], "count": r["count"],
             "total_uah": round(r["total_uah"], 2), "total": round(r["total_uah"] / rate, 2)}
            for r in rows
        ],
    }
