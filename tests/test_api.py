import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from emma.api import create_app
from emma.guard import Window

TOKEN = "t" * 32
AUTH = {"Authorization": f"Bearer {TOKEN}"}
TRADE = dict(equity=10000, risk_pct=1, entry=2000, stop=1995, target=2010,
             contract_size=100, quote_to_account=1)


def client(tmp_path, **kw):
    return TestClient(create_app(TOKEN, str(tmp_path / "t.db"), **kw))


def test_auth(tmp_path):
    c = client(tmp_path)
    assert c.get("/health").json() == {"status": "ok", "live_trading": False}
    assert c.get("/memory").status_code == 401
    assert c.post("/risk", content=b"pas du json").status_code == 401
    assert c.get("/docs").status_code == 401
    assert c.get("/docs", headers=AUTH).status_code == 404


def test_risk_and_validation(tmp_path):
    c = client(tmp_path)
    assert c.post("/risk", json=TRADE, headers=AUTH).json()["lots"] == 0.2
    r = c.post("/risk", json={**TRADE, "equity": "SECRET123"}, headers=AUTH)
    assert r.status_code == 422 and "SECRET123" not in r.text


def test_analyze(tmp_path):
    candles = [dict(time=f"2026-01-05T00:{i:02d}:00Z", open=100, high=101, low=99, close=100)
               for i in range(12)]
    body = dict(symbol="XAUUSD", timeframe="M5", source="test", candles=candles)
    r = client(tmp_path).post("/analyze", json=body, headers=AUTH)
    assert r.status_code == 200 and r.json()["data"]["verified"] is False


def test_memory_cycle(tmp_path):
    c = client(tmp_path)
    item = {"category": "preference", "key": "langue", "value": "français"}
    assert c.put("/memory", json=item, headers=AUTH).status_code == 200
    assert c.get("/memory", headers=AUTH).json()["items"] == [item]
    assert c.put("/memory", json={**item, "value": "mot de passe x"}, headers=AUTH).status_code == 422
    r = c.request("DELETE", "/memory", content=json.dumps(item), headers={**AUTH, "content-type": "application/json"})
    assert r.json() == {"deleted": True}


def test_documents_and_size(tmp_path):
    c = client(tmp_path)
    assert c.post("/documents/a.txt", content=b"salut", headers=AUTH).json() == {"text": "salut"}
    assert c.post("/documents/a.pdf", content=b"casse", headers=AUTH).status_code == 400
    assert c.post("/documents/a.exe", content=b"x", headers=AUTH).status_code == 422
    assert c.post("/documents/a.txt", content=b"x" * 5_000_001, headers=AUTH).status_code == 413
    chunks = (b"x" * 1_000_000 for _ in range(6))  # sans content-length
    assert c.post("/documents/a.txt", content=chunks, headers=AUTH).status_code == 413


def test_rate_limits(tmp_path):
    c = client(tmp_path, rate=3, auth_fail_rate=2)
    assert [c.get("/memory").status_code for _ in range(3)] == [401, 401, 429]
    assert [c.get("/memory", headers=AUTH).status_code for _ in range(4)] == [200, 200, 200, 429]
    assert c.get("/health").status_code == 200


def test_window_expires():
    now = [0.0]
    w = Window(1, 60, clock=lambda: now[0])
    assert w.allow() and not w.allow()
    now[0] = 61
    assert w.allow()


def test_audit(tmp_path):
    c = client(tmp_path)
    c.get("/memory")
    c.post("/documents/releve-perso.txt", content=b"CONTENU", headers=AUTH)
    r = c.get("/audit", headers=AUTH)
    assert [(e["path"], e["status"]) for e in r.json()["entries"]] == [("/documents/{name}", 200), ("/memory", 401)]
    for forbidden in ("releve-perso", "CONTENU", TOKEN):
        assert forbidden not in r.text


def test_nuance_not_configured(tmp_path, monkeypatch):
    monkeypatch.delenv("NUANCE_API_KEY", raising=False)
    assert client(tmp_path).post("/nuance/token", headers=AUTH).status_code == 503


def test_weak_token_refused(monkeypatch):
    monkeypatch.delenv("EMMA_API_TOKEN", raising=False)
    monkeypatch.delenv("EMMA_AUTH_DISABLED", raising=False)
    with pytest.raises(RuntimeError):
        create_app("court")


def test_prototype_mode_without_token(tmp_path, monkeypatch):
    monkeypatch.setenv("EMMA_AUTH_DISABLED", "true")
    monkeypatch.delenv("EMMA_API_TOKEN", raising=False)
    c = TestClient(create_app(db=str(tmp_path / "prototype.db")))
    assert c.get("/memory").status_code == 200
    item = {"category": "preference", "key": "langue", "value": "français"}
    assert c.put("/memory", json=item).status_code == 200
    assert c.get("/memory").json()["items"] == [item]


def test_web_public_but_nothing_else(tmp_path):
    c = client(tmp_path)
    for url in ("/", "/app.js", "/style.css", "/manifest.webmanifest"):
        r = c.get(url)
        assert r.status_code == 200, url
        assert "default-src 'self'" in r.headers["content-security-policy"]
        assert TOKEN not in r.text
    assert c.get("/?name=../api.py").text == c.get("/").text
    assert c.post("/").status_code == 401
    for url in ("/api.py", "/web/app.js", "/memory"):
        assert c.get(url).status_code == 401


def test_security_headers(tmp_path):
    c = client(tmp_path)
    for r in (c.get("/memory"), c.get("/memory", headers=AUTH), c.get("/health")):
        assert r.headers["cache-control"] == "no-store"
        assert "max-age" in r.headers["strict-transport-security"]
    assert c.get("/").headers["cache-control"] == "no-cache"


def test_render_stays_free():
    text = (Path(__file__).parent.parent / "render.yaml").read_text(encoding="utf-8")
    assert text.count("- type:") == 1 and "plan: free " in text
    assert "databases:" not in text and "disk:" not in text
