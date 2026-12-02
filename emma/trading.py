"""Structure de marché sur bougies FOURNIES par l'utilisateur. Aucune donnée inventée."""
from datetime import datetime
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class Candle(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    time: AwareDatetime
    open: float = Field(gt=0)
    high: float = Field(gt=0)
    low: float = Field(gt=0)
    close: float = Field(gt=0)

    @model_validator(mode="after")
    def ohlc(self):
        if not (self.low <= min(self.open, self.close) and max(self.open, self.close) <= self.high):
            raise ValueError("OHLC incohérent")
        return self


class AnalysisInput(BaseModel):
    symbol: str = Field(min_length=3, max_length=12)
    timeframe: str = Field(pattern="^(M5|M15|H1|H4)$")
    source: str = Field(min_length=2, max_length=100)
    candles: list[Candle] = Field(min_length=10, max_length=5000, description="bougies CLÔTURÉES")

    @model_validator(mode="after")
    def ordered(self):
        times = [c.time for c in self.candles]
        if any(b <= a for a, b in zip(times, times[1:])):
            raise ValueError("bougies non triées ou dupliquées")
        return self


def swings(c, n=2):
    """Fractales : un swing n'est connu qu'après n bougies à droite."""
    highs, lows = [], []
    for i in range(n, len(c) - n):
        others = c[i - n:i] + c[i + 1:i + n + 1]
        if all(c[i].high > o.high for o in others):
            highs.append(i)
        if all(c[i].low < o.low for o in others):
            lows.append(i)
    return highs, lows


def open_fvgs(c):
    gaps = []
    for i in range(2, len(c)):
        a, z, later = c[i - 2], c[i], c[i + 1:]
        if z.low > a.high and not any(x.low <= a.high for x in later):
            gaps.append({"side": "haussier", "low": a.high, "high": z.low, "time": c[i - 1].time.isoformat()})
        if z.high < a.low and not any(x.high >= a.low for x in later):
            gaps.append({"side": "baissier", "low": z.high, "high": a.low, "time": c[i - 1].time.isoformat()})
    return gaps


def events(c, n=2):
    """Parcours chronologique : cassure en clôture (BOS/CHoCH) ou prise par mèche (sweep)."""
    highs, lows = swings(c, n)
    out, trend, hi, lo = [], None, None, None
    for i, x in enumerate(c):
        j = i - n - 1  # swing confirmé avant cette bougie
        if j in highs:
            hi = c[j].high
        if j in lows:
            lo = c[j].low
        for level, side in ((hi, "haussier"), (lo, "baissier")):
            if level is None:
                continue
            up = side == "haussier"
            broke = x.close > level if up else x.close < level
            wicked = x.high > level if up else x.low < level
            if broke:
                kind = "CHoCH" if trend and trend != side else "BOS"
                trend = side
            elif wicked:
                kind = "sweep"
            else:
                continue
            out.append({"type": kind, "side": side, "level": level, "time": x.time.isoformat()})
            if up:
                hi = None
            else:
                lo = None
    return out, trend


def analyze(d: AnalysisInput) -> dict:
    c = d.candles
    ev, trend = events(c)
    highs, lows = swings(c)
    last = c[-1].close
    buy = sorted({c[i].high for i in highs if not any(x.high > c[i].high for x in c[i + 1:])})
    sell = sorted({c[i].low for i in lows if not any(x.low < c[i].low for x in c[i + 1:])}, reverse=True)
    return {
        "symbol": d.symbol, "timeframe": d.timeframe,
        "data": {"source": d.source, "last_candle_time": c[-1].time.isoformat(),
                 "last_close": last, "verified": False},
        "structure": trend or "indéterminée",
        "events": ev[-8:],
        "liquidity": {"buy_side": [p for p in buy if p > last][:3],
                      "sell_side": [p for p in sell if p < last][:3]},
        "open_fvgs": open_fvgs(c)[-5:],
        "limits": "Données fournies par l'utilisateur, non vérifiées. Pas d'order blocks, "
                  "pas de macro, pas de scénario ni de signal : ce n'est pas un setup.",
    }
