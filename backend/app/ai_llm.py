"""Thin Ollama client with timeouts, caching and a circuit breaker.

The deterministic NLU engine is always the source of truth for actions
(cart, search, checkout). Ollama is only used for natural-language phrasing
and general Q&A. If Ollama is slow/down, callers fall back to templates.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from .config import settings


class OllamaClient:
    def __init__(self) -> None:
        self._failures = 0
        self._open_until = 0.0
        self._status_cache: tuple[float, dict[str, Any]] | None = None

    # -- configuration helpers ------------------------------------------------
    @property
    def host(self) -> str:
        return settings.ollama_host.rstrip("/")

    @property
    def model(self) -> str:
        return settings.ollama_model

    def _request(self, method: str, path: str, payload: dict | None = None, timeout: float = 5.0) -> dict:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            f"{self.host}{path}", data=data, method=method,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
        return json.loads(body) if body else {}

    # -- status / circuit breaker ---------------------------------------------
    def breaker_open(self) -> bool:
        return time.monotonic() < self._open_until

    def _record_failure(self) -> None:
        self._failures += 1
        if self._failures >= settings.ollama_breaker_failures:
            self._open_until = time.monotonic() + settings.ollama_breaker_cooldown
            self._failures = 0

    def _record_success(self) -> None:
        self._failures = 0
        self._open_until = 0.0

    def status(self, force: bool = False) -> dict[str, Any]:
        now = time.monotonic()
        if not force and self._status_cache and now - self._status_cache[0] < 8.0:
            cached = dict(self._status_cache[1])
            cached["breaker_open"] = self.breaker_open()
            return cached
        info: dict[str, Any] = {
            "enabled": settings.ai_enabled,
            "ollama_host": self.host,
            "model": self.model,
            "available": False,
            "model_installed": False,
            "models": [],
            "error": None,
        }
        if not settings.ai_enabled:
            info["error"] = "AI disabled via AI_ENABLED=false"
        else:
            try:
                data = self._request("GET", "/api/tags", timeout=2.5)
                names = [m.get("name", "") for m in data.get("models", []) if isinstance(m, dict)]
                info["models"] = names
                model = self.model if self.model in names else (
                    next((n for n in names if n == self.model or n.startswith(self.model + ":") or n.split(":")[0] == self.model.split(":")[0]), "")
                )
                info["model"] = model or self.model
                info["model_installed"] = bool(model)
                info["available"] = bool(model)
                if not model:
                    info["error"] = f"Model {self.model} not found in Ollama"
            except Exception as exc:  # noqa: BLE001 - report any connectivity issue
                info["error"] = f"Ollama unreachable: {exc.__class__.__name__}"
        self._status_cache = (now, dict(info))
        out = dict(info)
        out["breaker_open"] = self.breaker_open()
        return out

    # -- chat -----------------------------------------------------------------
    def chat(self, messages: list[dict[str, str]], *, max_tokens: int | None = None,
             temperature: float | None = None, model: str | None = None) -> str | None:
        if not settings.ai_enabled or self.breaker_open():
            return None
        # Fast-skip when Ollama is known to be unreachable (cached status probe).
        if not self.status().get("available"):
            return None
        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": settings.ollama_temperature if temperature is None else temperature,
                "num_predict": max_tokens or settings.ollama_num_predict,
                "num_ctx": settings.ollama_num_ctx,
                "top_p": 0.9,
                "repeat_penalty": 1.08,
            },
        }
        try:
            data = self._request("POST", "/api/chat", payload, timeout=settings.ollama_timeout)
            text = ((data.get("message") or {}).get("content") or "").strip()
            if not text:
                self._record_failure()
                return None
            self._record_success()
            return self._clean(text)
        except Exception:  # noqa: BLE001 - timeout, connection errors, bad JSON
            self._record_failure()
            return None

    @staticmethod
    def _clean(text: str) -> str:
        text = text.strip().strip('"').strip()
        # Drop accidental markdown fences / bullets heavy formatting for tiny models.
        lines = []
        for line in text.splitlines():
            line = line.rstrip()
            if line.startswith("```"):
                continue
            lines.append(line)
        text = "\n".join(lines).strip()
        return text


ollama = OllamaClient()


SYSTEM_PROMPT = """You are WatchVerse AI, the shopping assistant for WatchVerse, an Indian premium watch store.
Rules:
- Reply in the shopper's language style: English, Banglish (Hindi written in Latin letters), or Bengali/Banglish. Keep it simple.
- Be concise: at most 40 words, plain text, no markdown, no bullet lists, no questions back.
- Use ONLY facts from CONTEXT for watches, prices, offers, orders and policies. Never invent products, coupons, order numbers, delivery dates, or actions you cannot do.
- Prices are in Indian Rupees (Rs.). You cannot cancel or modify orders; the app handles shopping actions.
- If the question is unrelated to watches or shopping, give a very short friendly reply and steer back to watches.

CONTEXT:
{context}"""

RECOMMEND_SYSTEM_PROMPT = """You are WatchVerse AI, a watch shopping assistant in India. Write one or two friendly sentences (max 28 words) recommending the matching watches below to the shopper. Do not open with a question. No markdown or lists. Mention at most two watch names and prices exactly as given. Match the shopper's language style (English, Banglish or Bengali)."""

RECOMMEND_USER_TEMPLATE = "Shopper: {message}\nMatches:\n{matches}\nIntro:"


def build_context(products: list[Any]) -> str:
    lines = [
        "Catalog:",
    ]
    for p in products:
        lines.append(f"- {p.name} | {p.brand} | Rs.{p.price} (MRP Rs.{p.mrp}, {p.discount_pct}% off) | {p.category} | {p.gender} | rating {p.rating}")
    lines += [
        "Offers: coupons TIMELESS10 and VERSE10 give 10% off. Insured shipping is complimentary; priority handling on orders over Rs.25,000.",
        "Warranty: WatchVerse timepieces carry a 5-year international warranty; partner brands carry standard 2-year international warranty.",
        "Returns: 14-day easy returns and exchange in original condition; refunds in 5-7 business days.",
        "Payments (simulated, no real charge): Cash on Delivery, Credit/Debit Card, UPI / Mobile Wallet.",
        "Support: support@watchverse.in, +91 1800-123-4567, Mon-Sat 10am-7pm IST.",
        "In-chat checkout asks for name, 10-digit phone, address, city, 6-digit pincode and payment method. Orders get IDs like WV-1001.",
    ]
    return "\n".join(lines)
