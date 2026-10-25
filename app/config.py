"""BrinimateVoice configuration — everything overridable via environment."""
import os


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


SERVICE_NAME = "BrinimateVoice"
VERSION = "0.2.0"

PORT = _int("PORT", 5510)

# CORS: comma-separated origins. In production set to https://brinimate.com
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://localhost:5180,http://localhost:5199,http://localhost:4321,https://brinimate.com,https://www.brinimate.com",
    ).split(",")
    if o.strip()
]

# Abuse limits
MAX_TEXT_CHARS = _int("MAX_TEXT_CHARS", 400)
RATE_PER_MIN = _int("RATE_PER_MIN", 10)
RATE_PER_DAY = _int("RATE_PER_DAY", 150)
MAX_CONCURRENCY = _int("MAX_CONCURRENCY", 3)
SYNTH_TIMEOUT_S = _int("SYNTH_TIMEOUT_S", 30)

# Set to "1" ONLY when behind a reverse proxy you control (nginx/Cloudflare),
# otherwise clients could spoof X-Forwarded-For to bypass the rate limit.
TRUST_PROXY = os.environ.get("TRUST_PROXY", "0") == "1"
