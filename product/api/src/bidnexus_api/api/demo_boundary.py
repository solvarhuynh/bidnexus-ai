import asyncio
from urllib.parse import urlsplit

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

DEMO_PREFIX = "/api/v1/demo"
SCENARIO_PATHS = {DEMO_PREFIX + "/recalculate", DEMO_PREFIX + "/opportunities/plan"}
SCENARIO_MAX_BYTES = 16 * 1024
WORKSPACE_PREFIX = DEMO_PREFIX + "/workspace"
WORKSPACE_MAX_BYTES = 256 * 1024


class DemoBoundary:
    def __init__(self, app: ASGIApp, public_origin: str | None = None) -> None:
        self.app = app
        self.public_origin = public_origin

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(DEMO_PREFIX):
            await self.app(scope, receive, send)
            return

        async def send_private(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
            await send(message)

        if scope["method"] != "POST":
            await self.app(scope, receive, send_private)
            return
        headers = Headers(scope=scope)
        site = headers.get("sec-fetch-site")
        origin = headers.get("origin")
        host = headers.get("host", "")
        expected_origin = self.public_origin or f"http://{host}"
        if site in ("same-site", "cross-site") or (origin and origin != expected_origin):
            await JSONResponse({"detail": "ORIGIN_FORBIDDEN"}, 403)(scope, receive, send_private)
            return
        if site or origin:
            try:
                local_host = urlsplit(f"//{host}").hostname in {"localhost", "127.0.0.1", "::1"}
            except ValueError:
                local_host = False
            public_host = (
                self.public_origin is not None
                and host == urlsplit(self.public_origin).netloc
            )
            if not (public_host or (self.public_origin is None and local_host)):
                await JSONResponse({"detail": "LOCAL_ORIGIN_REQUIRED"}, 403)(
                    scope,
                    receive,
                    send_private,
                )
                return
        path = scope["path"].rstrip("/")
        media_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
        workspace_json = path.startswith(WORKSPACE_PREFIX + "/") and (
            "/scenarios" in path or media_type == "application/json"
            or path.endswith(("/verify", "/review", "/requirements"))
        )
        if path not in SCENARIO_PATHS and not workspace_json:
            await self.app(scope, receive, send_private)
            return
        if media_type != "application/json":
            await JSONResponse({"detail": "JSON_REQUIRED"}, 415)(scope, receive, send_private)
            return

        source = receive
        body = bytearray()
        limit = WORKSPACE_MAX_BYTES if workspace_json else SCENARIO_MAX_BYTES
        try:
            async with asyncio.timeout(10):
                while True:
                    message = await source()
                    if message["type"] == "http.disconnect":
                        return
                    part = message.get("body", b"")
                    if len(body) + len(part) > limit:
                        await JSONResponse({"detail": "REQUEST_TOO_LARGE"}, 413)(
                            scope, receive, send_private,
                        )
                        return
                    body.extend(part)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            await JSONResponse({"detail": "REQUEST_TIMEOUT"}, 408)(scope, receive, send_private)
            return

        pending: Message | None = {"type": "http.request", "body": bytes(body), "more_body": False}

        async def receive_body() -> Message:
            nonlocal pending
            if pending is None:
                return await source()
            message, pending = pending, None
            return message

        await self.app(scope, receive_body, send_private)
