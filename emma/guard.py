"""Garde ASGI : authentification, limite de débit, taille des requêtes, audit."""
import hmac
import json
import time
from collections import deque

from .documents import MAX_BYTES

PUBLIC = {"/health", "/", "/app.js", "/style.css", "/manifest.webmanifest"}


class Window:
    """Fenêtre glissante en mémoire (un seul processus, remise à zéro au redémarrage)."""

    def __init__(self, limit, seconds=60, clock=time.monotonic):
        self.limit, self.seconds, self.clock = limit, seconds, clock
        self.hits = deque()

    def allow(self):
        now = self.clock()
        while self.hits and now - self.hits[0] >= self.seconds:
            self.hits.popleft()
        if len(self.hits) >= self.limit:
            return False
        self.hits.append(now)
        return True


async def reply(send, status, message, extra=()):
    body = json.dumps({"error": message}).encode()
    await send({"type": "http.response.start", "status": status, "headers": [
        (b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), *extra]})
    await send({"type": "http.response.body", "body": body})


def hardened(send):
    """HTTPS imposé au navigateur ; aucune réponse mise en cache par défaut."""
    async def wrapper(message):
        if message["type"] == "http.response.start":
            headers = list(message["headers"])
            if not any(k.lower() == b"cache-control" for k, _ in headers):
                headers.append((b"cache-control", b"no-store"))
            headers.append((b"strict-transport-security", b"max-age=31536000"))
            message = {**message, "headers": headers}
        await send(message)

    return wrapper


class Guard:
    def __init__(self, app, token, audit, rate=60, auth_fail_rate=10):
        self.app, self.audit = app, audit
        self.expected = f"Bearer {token}".encode()
        # Deux compteurs séparés : des essais invalides ne bloquent pas le détenteur du jeton.
        self.good, self.bad = Window(rate), Window(auth_fail_rate)

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            return await self.app(scope, receive, send)
        if scope["type"] != "http":
            return None
        path, method = scope["path"], scope["method"]
        send = hardened(send)
        if path == "/health" or (method == "GET" and path in PUBLIC):
            return await self.app(scope, receive, send)

        async def refuse(status, message, record=True):
            if record:
                self.audit.add(method, path, status)
            extra = [(b"retry-after", b"60")] if status == 429 else []
            await reply(send, status, message, extra)

        headers = dict(scope["headers"])
        if not hmac.compare_digest(headers.get(b"authorization", b""), self.expected):
            if not self.bad.allow():
                return await refuse(429, "trop de tentatives", record=False)
            return await refuse(401, "non autorisé")
        if not self.good.allow():
            return await refuse(429, "trop de requêtes", record=False)

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return None
            body += message.get("body", b"")
            if len(body) > MAX_BYTES:
                return await refuse(413, "requête trop grosse")
            if not message.get("more_body"):
                break

        sent = False

        async def replay():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        status = 500

        async def watch(message):
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, replay, watch)
        finally:
            self.audit.add(method, path, status)
