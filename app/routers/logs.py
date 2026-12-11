import sqlite3

from fastapi import APIRouter, Depends, Query, Request

from app.db import get_db

router = APIRouter(tags=["logs"])


@router.get("/logs")
def my_logs(
    request: Request,
    limit: int = Query(default=20, ge=1, le=200),
    db: sqlite3.Connection = Depends(get_db),
):
    """Останні запити, зроблені поточним ключем."""
    key = request.state.api_key
    rows = db.execute(
        "SELECT method, path, status, duration_ms, client_ip, created_at FROM request_log "
        "WHERE api_key_id = ? ORDER BY id DESC LIMIT ?",
        (key["id"], limit),
    ).fetchall()
    return {"key_name": key["name"], "requests": [dict(r) for r in rows]}
