"""BrinimateVoice — microservicio de voz (TTS) para Brinimate.

Envuelve las voces neurales gratuitas de Edge (via `edge-tts`) detrás de una
API pequeña con protecciones de abuso, pensada para correr en el VPS de
Brinimate dentro de Docker. El render de video sigue siendo 100% cliente; este
servicio solo sintetiza voz y devuelve tiempos por palabra para lip-sync y
subtítulos.

Endpoints:
    GET  /health   → estado
    GET  /voices   → whitelist curada de voces
    POST /tts      → {text, voice, rate?, pitch?, volume?} → audio + words[]
                     {text, voice, segments: [{text, rate?, pitch?, volume?}]} → {segments: [audio + words[]]}
                     (the editor "acts" each sentence of a line with its own prosody: one request, one rate-limit hit)
"""
from __future__ import annotations

import asyncio
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import config, security, tts
from .voices import DEFAULT_VOICE, VOICE_IDS, VOICES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("brinimatevoice")

app = FastAPI(title=config.SERVICE_NAME, version=config.VERSION, docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

_semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY)


MAX_SEGMENTS = 8


class TtsSegment(BaseModel):
    text: str
    rate: str | None = None
    pitch: str | None = None
    volume: str | None = None


class TtsRequest(BaseModel):
    text: str
    voice: str = DEFAULT_VOICE
    rate: str | None = None
    pitch: str | None = None
    volume: str | None = None
    segments: list[TtsSegment] | None = None


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": message})


@app.get("/health")
async def health() -> dict:
    return {"ok": True, "service": config.SERVICE_NAME, "version": config.VERSION}


@app.get("/voices")
async def voices() -> list[dict]:
    return VOICES


@app.post("/tts")
async def synthesize(req: TtsRequest, request: Request):
    ip = security.client_ip(request.scope.get("client"), {k.lower(): v for k, v in request.headers.items()})

    rate_error = security.check_rate_limit(ip)
    if rate_error:
        return _error(429, rate_error)

    segments = [sg for sg in (req.segments or []) if sg.text.strip()]
    if len(segments) > MAX_SEGMENTS:
        return _error(400, f"Máximo {MAX_SEGMENTS} frases por petición.")
    # Segments are checked as a whole: same character cap and content filter as a single text.
    text_error = security.validate_text(" ".join(sg.text.strip() for sg in segments) if segments else req.text)
    if text_error:
        return _error(400, text_error)

    if req.voice not in VOICE_IDS:
        return _error(400, "Voz no disponible. Consulta GET /voices.")

    async def run():
        if not segments:
            return await tts.synthesize(
                req.text.strip(), req.voice,
                tts.sanitize_rate(req.rate), tts.sanitize_pitch(req.pitch), tts.sanitize_volume(req.volume),
            )
        parts = []
        for sg in segments:
            parts.append(await tts.synthesize(
                sg.text.strip(), req.voice,
                tts.sanitize_rate(sg.rate), tts.sanitize_pitch(sg.pitch), tts.sanitize_volume(sg.volume),
            ))
        return {"segments": parts}

    async with _semaphore:
        try:
            result = await asyncio.wait_for(run(), timeout=config.SYNTH_TIMEOUT_S)
        except asyncio.TimeoutError:
            return _error(504, "La síntesis tardó demasiado. Intenta con un texto más corto.")
        except Exception:
            log.exception("synthesis failed (voice=%s, chars=%d)", req.voice, len(req.text))
            return _error(502, "No se pudo generar la voz. Intenta de nuevo en unos segundos.")

    return result
