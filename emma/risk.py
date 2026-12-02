"""Calculs de risque. Aucun ordre n'est jamais envoyé."""
import math
from decimal import Decimal, ROUND_FLOOR
from pydantic import BaseModel, ConfigDict, Field, model_validator


class TradeInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")
    equity: float = Field(gt=0)
    risk_pct: float = Field(gt=0, le=2)
    entry: float = Field(gt=0)
    stop: float = Field(gt=0)
    target: float = Field(gt=0)
    contract_size: float = Field(gt=0, description="unités par lot, à vérifier chez le courtier")
    quote_to_account: float = Field(gt=0, description="1 unité de devise cotée en devise du compte")
    lot_step: float = Field(default=0.01, gt=0)
    min_lot: float = Field(default=0.01, gt=0)
    daily_loss: float = Field(default=0, ge=0)
    daily_loss_limit_pct: float = Field(default=3, gt=0, le=10)

    @model_validator(mode="after")
    def coherent(self):
        long = self.stop < self.entry < self.target
        short = self.target < self.entry < self.stop
        if not (long or short):
            raise ValueError("stop et objectif doivent encadrer l'entrée")
        return self


def position_size(t: TradeInput) -> dict:
    limit = t.equity * t.daily_loss_limit_pct / 100
    remaining = limit - t.daily_loss
    if remaining <= 0:
        return {"allowed": False, "lots": 0.0, "reason": "limite de perte journalière atteinte"}
    budget = min(t.equity * t.risk_pct / 100, remaining)
    loss_per_lot = abs(t.entry - t.stop) * t.contract_size * t.quote_to_account
    step = Decimal(str(t.lot_step))
    raw = Decimal(str(budget / loss_per_lot))
    lots = float((raw / step).to_integral_value(rounding=ROUND_FLOOR) * step)
    if lots < t.min_lot or not math.isfinite(lots):
        return {"allowed": False, "lots": 0.0, "reason": "lot minimal au-dessus du risque autorisé"}
    return {
        "allowed": True,
        "lots": lots,
        "risk_amount": round(lots * loss_per_lot, 2),
        "risk_reward": round(abs(t.target - t.entry) / abs(t.entry - t.stop), 2),
        "note": "hors spread, commission et slippage",
    }
