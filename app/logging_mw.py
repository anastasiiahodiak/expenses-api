import time

from fastapi import Request

from app.db import connect


async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    key = getattr(request.state, "api_key", None)
    client_ip = request.headers.get("x-real-ip") or (request.client.host if request.client else None)
    with connect() as conn:
        conn.execute(
            "INSERT INTO request_log (api_key_id, key_name, method, path, status, duration_ms, client_ip) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (key["id"] if key else None, key["name"] if key else None, request.method,
             request.url.path, response.status_code,
             round((time.perf_counter() - start) * 1000, 2), client_ip),
        )
    return response
