"""edge-tts synthesis with word boundaries.

Uses the reference `edge-tts` library (free Microsoft neural voices, no API
key). The stream yields audio chunks AND WordBoundary events — the word events
give per-word timestamps, which the Brinimate editor turns into lip-sync
keyframes and auto-subtitles.
"""
from __future__ import annotations

import base64
import re

import edge_tts

_RATE_RE = re.compile(r"^[+-]\d{1,2}%$")
_PITCH_RE = re.compile(r"^[+-]\d{1,3}Hz$")
_VOLUME_RE = re.compile(r"^[+-]\d{1,2}%$")

# 100-nanosecond units (edge-tts offsets) → milliseconds
_HNS_PER_MS = 10_000


def sanitize_rate(rate: str | None) -> str:
    """Clamp rate to a safe ±40% window; anything else falls back to +0%."""
    if rate and _RATE_RE.match(rate) and abs(int(rate[:-1])) <= 40:
        return rate
    return "+0%"


def sanitize_pitch(pitch: str | None) -> str:
    """Clamp pitch to ±100Hz; anything else falls back to +0Hz."""
    if pitch and _PITCH_RE.match(pitch) and abs(int(pitch[:-2])) <= 100:
        return pitch
    return "+0Hz"


def sanitize_volume(volume: str | None) -> str:
    """Clamp volume to ±50%; anything else falls back to +0%."""
    if volume and _VOLUME_RE.match(volume) and abs(int(volume[:-1])) <= 50:
        return volume
    return "+0%"


async def synthesize(text: str, voice: str, rate: str, pitch: str, volume: str = "+0%") -> dict:
    """Synthesize `text` and return audio (base64 mp3) + word timings.

    Returns: {audioBase64, mime, words: [{text, startMs, durationMs}], durationMs}
    """
    # edge-tts >= 7 defaults to SentenceBoundary; we need per-word timestamps.
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, volume=volume, boundary="WordBoundary")

    audio = bytearray()
    words: list[dict] = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            words.append({
                "text": chunk["text"],
                "startMs": round(chunk["offset"] / _HNS_PER_MS),
                "durationMs": round(chunk["duration"] / _HNS_PER_MS),
            })

    if not audio:
        raise RuntimeError("edge-tts no devolvió audio")

    # The client measures the real duration when it loads the mp3; this is a
    # serviceable estimate (last word end + a short tail).
    duration_ms = (words[-1]["startMs"] + words[-1]["durationMs"] + 300) if words else 0

    return {
        "audioBase64": base64.b64encode(bytes(audio)).decode("ascii"),
        "mime": "audio/mpeg",
        "words": words,
        "durationMs": duration_ms,
    }
