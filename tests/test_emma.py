import asyncio
import json
from datetime import datetime, timedelta, timezone

import pytest

from emma import documents, nuance
from emma.api import create_app
from emma.memory import Memory
from emma.risk import TradeInput, position_size
from emma.trading import AnalysisInput, analyze

TOKEN = "t" * 32
BASE = dict(equity=10000, risk_pct=1, entry=2000, stop=1995, target=2010,
            contract_size=100, quote_to_account=1)


def size(**kw):
    return position_size(TradeInput(**{**BASE, **kw}))


def test_size_nominal():
    r = size()
    assert (r["lots"], r["risk_amount"], r["risk_reward"]) == (0.2, 100.0, 2.0)


def test_size_never_exceeds_budget():
    for stop in (1993, 1996.7, 1999.01):
        assert size(stop=stop)["risk_amount"] <= 100


def test_daily_limit_blocks_and_caps():
    assert size(daily_loss=300)["allowed"] is False
    assert size(daily_loss=250)["risk_amount"] <= 50


def test_min_lot_refused():
    assert size(equity=100)["allowed"] is False


@pytest.mark.parametrize("bad", [{"stop": 2000}, {"stop": 2005}, {"risk_pct": 5}, {"equity": float("inf")}])
def test_bad_input(bad):
    with pytest.raises(ValueError):
        size(**bad)


def candles(rows):
    t = datetime(2026, 1, 5, tzinfo=timezone.utc)
    return [dict(time=(t + timedelta(minutes=5 * i)).isoformat(), open=(h + l) / 2,
                 high=h, low=l, close=cl) for i, (h, l, cl) in enumerate(rows)]


FLAT = [(101, 99, 100), (102, 100, 101), (110, 104, 105), (104, 101, 102), (103, 100, 101),
        (104, 101, 102), (105, 102, 103), (106, 103, 104), (107, 104, 105), (108, 105, 106)]


def run(rows):
    return analyze(AnalysisInput(symbol="XAUUSD", timeframe="M5", source="test", candles=candles(rows)))


def test_bos_vs_sweep():
    assert run(FLAT + [(112, 106, 111)])["events"][-1]["type"] == "BOS"
    assert run(FLAT + [(112, 106, 108)])["events"][-1]["type"] == "sweep"


def test_fvg_detected_then_filled():
    rows = FLAT + [(120, 107, 119), (121, 112, 120)]
    assert any(g["low"] == 108 and g["high"] == 112 for g in run(rows)["open_fvgs"])
    assert not any(g["low"] == 108 for g in run(rows + [(120, 100, 101)])["open_fvgs"])


def test_unordered_candles_rejected():
    c = candles(FLAT)
    c[3], c[4] = c[4], c[3]
    with pytest.raises(ValueError):
        AnalysisInput(symbol="XAUUSD", timeframe="M5", source="x", candles=c)


def test_memory(tmp_path):
    m = Memory(str(tmp_path / "m.db"))
    m.set("preference", "langue", "français")
    m.set("preference", "langue", "anglais")
    assert [i["value"] for i in m.all()] == ["anglais"]
    assert m.delete("preference", "langue") and m.all() == []
    for secret in ("mon mot de passe est x", "nk_abcdef123456", "4111 1111 1111 1111"):
        with pytest.raises(ValueError):
            m.set("decision", "k", secret)


def test_documents():
    assert documents.extract("a.csv", b"a,b\n1,2") == "a,b\n1,2"
    with pytest.raises(ValueError):
        documents.extract("a.exe", b"x")


def test_nuance_mock(monkeypatch):
    monkeypatch.delenv("NUANCE_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        nuance.mint_token("owner")
    monkeypatch.setenv("NUANCE_API_KEY", "k")

    class R:
        def raise_for_status(self): pass
        def json(self): return {"token": "x", "expires_at": "y", "warnings": [], "extra": 1}

    assert "extra" not in nuance.mint_token("owner", post=lambda *a, **k: R())


def call(app, method, path, body=b"", token=TOKEN):
    sent = []

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(m):
        sent.append(m)

    scope = {"type": "http", "method": method, "path": path, "query_string": b"", "root_path": "",
             "headers": [(b"authorization", f"Bearer {token}".encode())]}
    asyncio.run(app(scope, receive, send))
    return sent[0]["status"], json.loads(sent[1]["body"])


def test_api(tmp_path):
    app = create_app(TOKEN, str(tmp_path / "m.db"))
    assert call(app, "GET", "/health")[0] == 200
    assert call(app, "POST", "/risk", token="faux")[0] == 401
    assert call(app, "POST", "/risk", json.dumps(BASE).encode())[1]["lots"] == 0.2
    assert call(app, "POST", "/risk", b"{}")[0] == 422
    assert call(app, "POST", "/documents/a.txt", b"x" * 6_000_000)[0] == 413


def test_weak_token_refused(monkeypatch):
    monkeypatch.delenv("EMMA_API_TOKEN", raising=False)
    with pytest.raises(RuntimeError):
        create_app("court")
