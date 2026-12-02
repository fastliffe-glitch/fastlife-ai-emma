"""Jeton de session Nuance Live (docs.nuancelabs.ai). NON testé contre le vrai service."""
import os
import requests

URL = "https://api.nuancelabs.ai/session-tokens"
PROMPT = ("You are Emma, a personal assistant. Speak English. Never invent market data or "
          "signals. You cannot place orders. Capital protection comes first.")


def mint_token(end_user_id: str, post=requests.post) -> dict:
    key = os.environ.get("NUANCE_API_KEY")
    if not key:
        raise RuntimeError("NUANCE_API_KEY absente")
    r = post(URL, headers={"Authorization": f"Bearer {key}"}, timeout=15, json={
        "end_user_id": end_user_id,
        "personality": {"system_prompt": PROMPT, "persona_id": "sam"},
        "interface_setup": {"delegation": {"type": "none"}},
    })
    r.raise_for_status()
    body = r.json()
    return {k: body.get(k) for k in ("token", "expires_at", "warnings")}
