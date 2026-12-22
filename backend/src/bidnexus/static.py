"""Same-origin frontend hosting for a serverless ASGI deployment."""

from pathlib import Path

from fastapi import FastAPI
from starlette.datastructures import MutableHeaders
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class BrowserHeaders:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def send_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Referrer-Policy"] = "same-origin"
                headers["Content-Security-Policy"] = (
                    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                    "img-src 'self' data:; connect-src 'self'; font-src 'self'; "
                    "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
                )
                if scope.get("path") in ("/", "/index.html"):
                    headers["Cache-Control"] = "no-cache"
            await send(message)

        await self.app(scope, receive, send_headers)


def mount_frontend(application: FastAPI, directory: Path) -> None:
    """Mount after API routes so their statuses and readiness semantics stay intact."""
    if not (directory / "index.html").is_file():
        raise RuntimeError("Frontend build is missing; run npm run build before deployment")
    application.add_middleware(BrowserHeaders)
    application.mount("/", StaticFiles(directory=directory, html=True), name="frontend")
