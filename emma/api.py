"""API HTTP (Starlette + Pydantic). Toutes les routes sauf /health exigent EMMA_API_TOKEN."""
import hmac
import logging
import os

import requests
from pydantic import BaseModel, ValidationError
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route

from . import documents, nuance
from .memory import Memory
from .risk import TradeInput, position_size
from .trading import AnalysisInput, analyze

log = logging.getLogger("emma.audit")


class MemoryItem(BaseModel):
    category: str
    key: str
    value: str = ""


def create_app(token=None, db=None):
    token = token or os.environ.get("EMMA_API_TOKEN", "")
    if len(token) < 24:
        raise RuntimeError("EMMA_API_TOKEN requis (24 caractères minimum)")
    memory = Memory(db or os.environ.get("EMMA_DB", "emma.db"))

    def secured(fn):
        async def handler(request):
            got = request.headers.get("authorization", "")
            if not hmac.compare_digest(got.encode(), f"Bearer {token}".encode()):
                return JSONResponse({"error": "non autorisé"}, 401)
            try:
                length = int(request.headers.get("content-length", 0))
                if length > documents.MAX_BYTES:
                    return JSONResponse({"error": "requête trop grosse"}, 413)
                body = bytearray()
                async for chunk in request.stream():
                    body += chunk
                    if len(body) > documents.MAX_BYTES:
                        return JSONResponse({"error": "requête trop grosse"}, 413)
                result = fn(request, bytes(body))
            except ValidationError as e:
                return JSONResponse({"error": [x["msg"] for x in e.errors()]}, 422)
            except ValueError as e:
                return JSONResponse({"error": str(e)}, 422)
            except (RuntimeError, requests.RequestException):
                return JSONResponse({"error": "service Nuance indisponible ou non configuré"}, 503)
            except Exception:
                log.exception("erreur")
                return JSONResponse({"error": "traitement impossible"}, 400)
            log.warning("%s %s", request.method, request.url.path)
            return JSONResponse(result)
        return handler

    def mem(request, body):
        if request.method == "GET":
            return {"items": memory.all()}
        item = MemoryItem.model_validate_json(body)
        if request.method == "DELETE":
            return {"deleted": memory.delete(item.category, item.key)}
        memory.set(item.category, item.key, item.value)
        return {"saved": True}

    async def health(request):
        return JSONResponse({"status": "ok", "live_trading": False})

    return Starlette(routes=[
        Route("/health", health),
        Route("/risk", secured(lambda r, b: position_size(TradeInput.model_validate_json(b))), methods=["POST"]),
        Route("/analyze", secured(lambda r, b: analyze(AnalysisInput.model_validate_json(b))), methods=["POST"]),
        Route("/memory", secured(mem), methods=["GET", "PUT", "DELETE"]),
        Route("/documents/{name}", secured(lambda r, b: {"text": documents.extract(r.path_params["name"], b)}), methods=["POST"]),
        Route("/nuance/token", secured(lambda r, b: nuance.mint_token("owner")), methods=["POST"]),
    ])
