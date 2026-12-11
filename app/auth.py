import hashlib
import secrets

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader

from app.db import connect, get_db
from app.ratelimit import check_rate_limit

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def create_api_key(name: str) -> str:
    key = secrets.token_urlsafe(32)
    with connect() as conn:
        conn.execute("INSERT INTO api_keys (name, key_hash) VALUES (?, ?)", (name, hash_key(key)))
    return key


def require_api_key(
    request: Request, key: str | None = Security(api_key_header), db=Depends(get_db)
) -> dict:
    if not key:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing API key (X-API-Key header)")
    row = db.execute(
        "SELECT id, name FROM api_keys WHERE key_hash = ? AND is_active = 1", (hash_key(key),)
    ).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid API key")
    request.state.api_key = dict(row)
    check_rate_limit(row["id"])
    return dict(row)
