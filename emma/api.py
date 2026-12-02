"""API FastAPI. Authentification désactivable explicitement pour le prototype."""
import logging
import os

import requests
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import documents, nuance, web
from .audit import Audit
from .guard import Guard
from .memory import Memory
from .risk import TradeInput, position_size
from .trading import AnalysisInput, analyze

log = logging.getLogger("emma")


class MemoryKey(BaseModel):
    category: str
    key: str


class MemoryItem(MemoryKey):
    value: str


def error(status, message):
    return JSONResponse({"error": message}, status)


def create_app(token=None, db=None, rate=60, auth_fail_rate=10):
    token = token or os.environ.get("EMMA_API_TOKEN", "")
    auth_disabled = os.environ.get("EMMA_AUTH_DISABLED", "").lower() in {"1", "true", "yes"}
    if not auth_disabled and len(token) < 24:
        raise RuntimeError("EMMA_API_TOKEN requis (24 caractères minimum)")
    path = db or os.environ.get("EMMA_DB", "emma.db")
    memory, audit = Memory(path), Audit(path)
    app = FastAPI(title="FASTLIFE AI", docs_url=None, redoc_url=None, openapi_url=None)
    if not auth_disabled:
        app.add_middleware(Guard, token=token, audit=audit, rate=rate, auth_fail_rate=auth_fail_rate)

    # Les messages ne renvoient jamais la valeur reçue.
    app.add_exception_handler(RequestValidationError,
                              lambda r, e: error(422, [x["msg"] for x in e.errors()]))
    app.add_exception_handler(ValueError, lambda r, e: error(422, str(e)))
    for kind in (RuntimeError, requests.RequestException):
        app.add_exception_handler(kind, lambda r, e: error(503, "service Nuance indisponible ou non configuré"))

    web.mount(app)

    @app.get("/health")
    def health():
        return {"status": "ok", "live_trading": False}

    @app.post("/risk")
    def risk(trade: TradeInput):
        return position_size(trade)

    @app.post("/analyze")
    def analysis(data: AnalysisInput):
        return analyze(data)

    @app.get("/memory")
    def memory_list():
        return {"items": memory.all()}

    @app.put("/memory")
    def memory_set(item: MemoryItem):
        memory.set(item.category, item.key, item.value)
        return {"saved": True}

    @app.delete("/memory")
    def memory_delete(item: MemoryKey):
        return {"deleted": memory.delete(item.category, item.key)}

    @app.post("/documents/{name}")
    async def document(name: str, request: Request):
        data = await request.body()
        try:
            return {"text": documents.extract(name, data)}
        except ValueError:
            raise
        except Exception:
            log.exception("document illisible")
            return error(400, "document illisible")

    @app.get("/audit")
    def audit_log():
        return {"entries": audit.last()}

    @app.post("/nuance/token")
    def nuance_token():
        return nuance.mint_token("owner")

    return app
