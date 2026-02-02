from __future__ import annotations

import logging
import os
import re
import time
from typing import Any

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .eneba_parse import Deal, parse_deal
from .notify import notify
from .state import State

WATCH_URL_REGEX = re.compile(r"WATCH_URL\s*=\s*(\S+)", re.IGNORECASE)

app = FastAPI()
logger = logging.getLogger("deal-detector")


def get_env_list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


def get_settings() -> dict[str, Any]:
    return {
        "deal_threshold": float(os.getenv("DEAL_THRESHOLD", "0.15")),
        "keywords": get_env_list("KEYWORDS", "itunes"),
        "cooldown": int(os.getenv("ALERT_COOLDOWN_SECONDS", "21600")),
        "notify_urls": get_env_list("NOTIFY_URLS", ""),
        "user_agent": os.getenv(
            "USER_AGENT",
            "Mozilla/5.0 (compatible; Eneba-Tracker/1.0; +https://www.eneba.com/gb/)",
        ),
        "timeout": int(os.getenv("REQUEST_TIMEOUT_SECONDS", "15")),
        "state_path": os.getenv("STATE_PATH", "/data/state.json"),
    }


state = State(get_settings()["state_path"])
state.load()


class ScanRequest(BaseModel):
    url: str


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/scan")
async def scan(request: ScanRequest) -> dict[str, Any]:
    return scan_url(request.url)


@app.post("/cd-webhook")
async def cd_webhook(payload: dict[str, Any]) -> dict[str, Any]:
    body_text = extract_body(payload)
    watch_url = extract_watch_url(body_text)
    if not watch_url:
        raise HTTPException(status_code=400, detail="WATCH_URL not found in payload body")
    return scan_url(watch_url)


def extract_body(payload: dict[str, Any]) -> str:
    for key in ("body", "message", "content"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    data = payload.get("data")
    if isinstance(data, dict):
        value = data.get("body") or data.get("message")
        if isinstance(value, str):
            return value
    return ""


def extract_watch_url(body: str) -> str | None:
    match = WATCH_URL_REGEX.search(body)
    if not match:
        return None
    return match.group(1).strip()


def fetch_html(url: str, user_agent: str, timeout: int) -> str:
    response = requests.get(
        url,
        headers={"User-Agent": user_agent},
        timeout=timeout,
    )
    response.raise_for_status()
    return response.text


def should_alert(
    url: str,
    deal: Deal,
    threshold: float,
    cooldown: int,
) -> bool:
    if deal.discount < threshold:
        return False

    last_alert = state.get_alert(url)
    if not last_alert:
        return True

    time_since = time.time() - last_alert.timestamp
    price_improved = deal.price_value <= last_alert.price - 0.01
    if time_since < cooldown and not price_improved:
        return False

    return True


def scan_url(url: str) -> dict[str, Any]:
    settings = get_settings()
    html = fetch_html(url, settings["user_agent"], settings["timeout"])

    deal = parse_deal(html, settings["keywords"])
    if not deal:
        return {"url": url, "triggered": False, "reason": "no matching deal"}

    triggered = should_alert(url, deal, settings["deal_threshold"], settings["cooldown"])
    if triggered:
        notify(deal, settings["notify_urls"])
        state.update_alert(url, deal.price_value, deal.discount)
        state.save()

    return {
        "url": url,
        "triggered": triggered,
        "deal": {
            "title": deal.title,
            "face_value": deal.face_value,
            "face_currency": deal.face_currency,
            "price_value": deal.price_value,
            "price_currency": deal.price_currency,
            "discount": deal.discount,
        },
    }


@app.on_event("startup")
async def startup() -> None:
    logging.basicConfig(level=logging.INFO)
