"""Abuse protection for BrinimateVoice.

Single-instance, in-memory protections sized for the Brinimate VPS:
- Sliding-window rate limit per IP (per-minute and per-day).
- Text length cap.
- Minimal hard-content filter (blocks synthesis, logs only a hash).

If the service ever runs on more than one instance, move the counters to Redis.
"""
from __future__ import annotations

import hashlib
import logging
import re
import time
from collections import defaultdict, deque

from . import config

log = logging.getLogger("brinimatevoice")


# ── Rate limiting ────────────────────────────────────────────────────────────

_minute_hits: dict[str, deque[float]] = defaultdict(deque)
_day_hits: dict[str, deque[float]] = defaultdict(deque)
_MINUTE = 60.0
_DAY = 86400.0


def client_ip(scope_client: tuple | None, headers: dict[str, str]) -> str:
    """Resolve the caller IP. X-Forwarded-For is honored only behind a trusted proxy."""
    if config.TRUST_PROXY:
        fwd = headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return scope_client[0] if scope_client else "unknown"


def check_rate_limit(ip: str) -> str | None:
    """Returns an error message when the caller is over a limit, else None."""
    now = time.monotonic()

    minute = _minute_hits[ip]
    while minute and now - minute[0] > _MINUTE:
        minute.popleft()
    if len(minute) >= config.RATE_PER_MIN:
        return f"Límite de {config.RATE_PER_MIN} peticiones por minuto alcanzado. Espera un momento."

    day = _day_hits[ip]
    while day and now - day[0] > _DAY:
        day.popleft()
    if len(day) >= config.RATE_PER_DAY:
        return f"Límite diario de {config.RATE_PER_DAY} voces alcanzado. Vuelve mañana."

    minute.append(now)
    day.append(now)

    # Opportunistic cleanup so the maps don't grow unbounded across days.
    if len(_day_hits) > 10000:
        for key in [k for k, v in _day_hits.items() if not v or now - v[-1] > _DAY]:
            _day_hits.pop(key, None)
            _minute_hits.pop(key, None)
    return None


# ── Content filter ───────────────────────────────────────────────────────────
# Deliberately minimal: this is a voice for jokes/memes, not a moderation system.
# It only blocks unambiguous severe-abuse patterns. Everything else is the
# creator's responsibility under the Terms of Use.

_BLOCKED_PATTERNS = [
    # Sexual content involving minors (es/en)
    r"\b(?:child|kid|minor|underage|niñ[oa]s?|menor(?:es)?\s+de\s+edad)\b[^.]{0,60}\b(?:sex|sexual|porn|nude|desnud|viol)",
    r"\b(?:sex|sexual|porn|nude|desnud|viol)[^.]{0,60}\b(?:child|kid|minor|underage|niñ[oa]s?|menor(?:es)?\s+de\s+edad)\b",
    # Credible threat template ("voy a matar a <persona> en <lugar>")
    r"\b(?:voy a|i(?:'m| am) going to|i will)\s+(?:matar|kill|shoot|bomb)\b[^.]{0,80}\b(?:school|escuela|colegio|iglesia|church|mosque|mezquita)\b",
]
_BLOCKED_RES = [re.compile(p, re.IGNORECASE) for p in _BLOCKED_PATTERNS]


def check_content(text: str) -> bool:
    """True when the text is allowed. Logs a hash (never the content) on block."""
    for rx in _BLOCKED_RES:
        if rx.search(text):
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
            log.warning("blocked synthesis request (sha256:%s)", digest)
            return False
    return True


def validate_text(text: str) -> str | None:
    """Returns an error message for invalid text, else None."""
    if not text or not text.strip():
        return "Falta el texto."
    if len(text) > config.MAX_TEXT_CHARS:
        return f"El texto supera el máximo de {config.MAX_TEXT_CHARS} caracteres."
    if not check_content(text):
        return "El texto contiene contenido no permitido."
    return None
