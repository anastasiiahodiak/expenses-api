import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, status

RATE_LIMIT = int(os.environ.get("RATE_LIMIT", "60"))
WINDOW = 60

_requests: dict[int, deque] = defaultdict(deque)
_lock = threading.Lock()


def check_rate_limit(key_id: int) -> None:
    now = time.monotonic()
    with _lock:
        timestamps = _requests[key_id]
        while timestamps and now - timestamps[0] >= WINDOW:
            timestamps.popleft()
        if len(timestamps) >= RATE_LIMIT:
            retry_after = int(WINDOW - (now - timestamps[0])) + 1
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"Rate limit exceeded: {RATE_LIMIT} requests per minute",
                headers={"Retry-After": str(retry_after)},
            )
        timestamps.append(now)
