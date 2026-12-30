import logging

from fastapi import FastAPI

from app.config import settings
from app.routers import auth, speaking

logging.basicConfig(level=logging.INFO)
if settings.demo_mode:
    logging.getLogger(__name__).warning("DEMO MODE: add Azure and Anthropic keys for real scores")

app = FastAPI(title=settings.APP_NAME)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(speaking.router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict[str, str | bool]:
    return {"status": "healthy", "demo_mode": settings.demo_mode}
