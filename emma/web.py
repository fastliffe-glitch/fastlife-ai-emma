"""Fichiers statiques de l'interface : publics, sans aucune donnée personnelle."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

ROOT = Path(__file__).parent / "web"
FILES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
}
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-cache",
}


def _route(name: str, media: str):
    def serve():
        return FileResponse(ROOT / name, media_type=media, headers=HEADERS)

    return serve


def mount(app: FastAPI):
    for url, (name, media) in FILES.items():
        app.add_api_route(url, _route(name, media), methods=["GET"])
