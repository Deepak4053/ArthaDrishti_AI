"""Private local app, deliberately absent from inference_api.main and Render."""
import asyncio
import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .providers import MarketProvider, provider


class Query(BaseModel):
    symbol: str = Field(pattern=r"^[A-Z0-9][A-Z0-9&-]{0,19}$")
    months: Literal[1, 3] = 1


def create_app(feed: MarketProvider):
    if os.getenv("RENDER") or os.getenv("RENDER_SERVICE_ID"):
        raise RuntimeError("Personal research must run locally")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    root = Path(__file__).resolve().parent
    busy = asyncio.Lock()

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        origin = request.headers.get("origin")
        if (not request.client or request.client.host != "127.0.0.1"
                or request.headers.get("host") != "127.0.0.1:8765"
                or origin not in (None, "http://127.0.0.1:8765")
                or request.headers.get("sec-fetch-site") not in (None, "none", "same-origin")
                or (request.method == "POST" and request.headers.get("x-research") != "local")):
            return JSONResponse({"detail": "Local access only"}, status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        return response

    @app.get("/")
    async def home():
        return FileResponse(root / "index.html")

    @app.get("/desk.js")
    async def script():
        return FileResponse(root / "desk.js", media_type="text/javascript")

    @app.post("/snapshot")
    async def snapshot(query: Query):
        if busy.locked():
            return JSONResponse({"detail": "One lookup is already running."}, status_code=429)
        async with busy:
            quote, history = await asyncio.gather(
                feed.quote(query.symbol), feed.history(query.symbol, query.months),
                return_exceptions=True)
        if isinstance(quote, BaseException) and isinstance(history, BaseException):
            return JSONResponse({"detail": "No verified data. Check the EQ symbol and network."},
                                status_code=503)
        return {"provider": feed.label, "symbol": query.symbol,
                "quote": None if isinstance(quote, BaseException) else quote,
                "history": [] if isinstance(history, BaseException) else history}

    app.mount("/assets", StaticFiles(directory=root.parent / "frontend"))
    return app


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(create_app(provider(os.getenv("RESEARCH_PROVIDER", "nse"))),
                host="127.0.0.1", port=8765, proxy_headers=False, access_log=False)
