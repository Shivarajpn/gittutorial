"""Small in-memory limiter. Use a shared store such as Redis with several workers."""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

WINDOW_SECONDS = 300
MAX_REQUESTS = 20
_hits: dict[str, deque[float]] = defaultdict(deque)


async def limit_auth(request: Request) -> None:
    now = time.monotonic()
    for key in [k for k, v in _hits.items() if v and now - v[-1] > WINDOW_SECONDS]:
        del _hits[key]
    hits = _hits[request.client.host if request.client else "unknown"]
    while hits and now - hits[0] > WINDOW_SECONDS:
        hits.popleft()
    if len(hits) >= MAX_REQUESTS:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "too_many_requests")
    hits.append(now)
