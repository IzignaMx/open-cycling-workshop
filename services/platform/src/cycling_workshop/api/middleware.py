from __future__ import annotations

import json
import logging
import time
import uuid
from contextvars import ContextVar

from cycling_workshop.inventory.http import inventory_path
from cycling_workshop.inventory.logging import install_inventory_access_filter
from cycling_workshop.quotes.http import quote_path
from cycling_workshop.quotes.logging import install_quote_access_filter
from fastapi import FastAPI, Request

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
_NO_SERVER_TIMING_PREFIXES = ("/api/v1/auth/",)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = request_id_var.get()
        if request_id:
            payload["request_id"] = request_id
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(level: str = "INFO") -> None:
    install_inventory_access_filter()
    install_quote_access_filter()
    root = logging.getLogger()
    root.setLevel(level)
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)


def install_request_context(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_context(request: Request, call_next):  # type: ignore[no-untyped-def]
        # Do not copy arbitrary user-controlled text into identity audit history.
        sensitive = (
            inventory_path(request.url.path)
            or quote_path(request.scope["path"])
            or request.url.path.startswith(
                ("/api/v1/auth/", "/api/v1/admin/", "/api/v2/admin/", "/api/v1/locations")
            )
        )
        request_id = (
            None if sensitive else request.headers.get("X-Request-ID")
        ) or f"req-{uuid.uuid4().hex}"
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["X-Request-ID"] = request_id
        # The duration is reported at 0.01 ms resolution. On authentication routes it would let
        # a caller remove network jitter when comparing the causes of a failed login (SEC-004).
        if not request.url.path.startswith(_NO_SERVER_TIMING_PREFIXES):
            response.headers["Server-Timing"] = (
                f"app;dur={(time.perf_counter() - started) * 1000:.2f}"
            )
        return response
