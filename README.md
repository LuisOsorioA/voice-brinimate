# BrinimateVoice

Microservicio de voz (TTS) para [Brinimate](https://brinimate.com). Envuelve las
voces neurales gratuitas de Edge (librería `edge-tts`, sin API key) detrás de una
API pequeña con protecciones de abuso. Devuelve el audio **y los tiempos por
palabra** (WordBoundary), que el editor usa para lip-sync automático y subtítulos.

El render de video sigue siendo 100% en el navegador del usuario; este servicio
solo sintetiza voz. Está dimensionado para un VPS modesto (cola de concurrencia,
límites de CPU/RAM en compose).

## API

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Estado del servicio |
| GET | `/voices` | Whitelist curada de voces (id, label, lang, gender) |
| POST | `/tts` | Sintetiza voz |

### POST /tts

```json
{ "text": "Hello world", "voice": "en-US-AndrewNeural", "rate": "+10%", "pitch": "+0Hz" }
```

Respuesta:

```json
{
  "audioBase64": "<mp3 en base64>",
  "mime": "audio/mpeg",
  "durationMs": 1520,
  "words": [
    { "text": "Hello", "startMs": 50, "durationMs": 420 },
    { "text": "world", "startMs": 500, "durationMs": 610 }
  ]
}
```

`rate` acepta `±NN%` (máx ±40%), `pitch` acepta `±NNNHz` (máx ±100Hz) y `volume`
`±NN%` (máx ±50%); valores fuera de rango caen al neutro.

### Varias frases en un pedido (`segments`)

El editor "actúa" cada línea frase por frase, cada una con su prosodia. Para no
gastar el límite por minuto, todas van en un solo pedido (máx. 8 frases; los 400
caracteres y el filtro de contenido se aplican al total):

```json
{ "text": "Wait. No way!", "voice": "en-US-AvaMultilingualNeural",
  "segments": [ { "text": "Wait." }, { "text": "No way!", "rate": "+10%", "pitch": "+15Hz", "volume": "+15%" } ] }
```

Respuesta: `{ "segments": [ { audioBase64, mime, words, durationMs }, … ] }`, un audio
por frase. Un cliente viejo que no manda `segments` recibe la respuesta de siempre.

Las voces **Multilingual** (Andrew, Brian, Ava, Emma, William) son las más naturales
de Edge y las predeterminadas del editor; las clásicas siguen disponibles.

## Seguridad incluida

- Rate limit por IP: 10/min y 150/día (configurable).
- Máximo 400 caracteres por petición.
- Whitelist de voces (no se pasa `voice` arbitrario al endpoint de Microsoft).
- CORS restringido a los orígenes de `ALLOWED_ORIGINS`.
- Filtro mínimo de contenido severo (se registra solo un hash, nunca el texto).
- Cola de concurrencia (3) + timeout de síntesis para proteger el VPS.
- `TRUST_PROXY` para respetar `X-Forwarded-For` solo detrás de un proxy propio.

## Desarrollo local

```bash
cd BrinimateVoice
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 5510 --reload
```

Prueba:

```bash
curl -s localhost:5510/health
curl -s -X POST localhost:5510/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hola mundo, esto es Brinimate","voice":"es-MX-JorgeNeural"}' | head -c 300
```

## Despliegue en VPS (Docker)

```bash
cp .env.example .env   # ajusta ALLOWED_ORIGINS y límites
docker compose up -d --build
```

El puerto queda expuesto **solo en 127.0.0.1**; publícalo con tu reverse proxy
(nginx/Caddy) bajo p. ej. `https://voice.brinimate.com`, con TLS y pasando
`X-Forwarded-For` (y `TRUST_PROXY=1` en `.env`).

## Nota de riesgo

El endpoint que usa `edge-tts` es el de las voces del navegador Edge (no es una
API oficial pública). Para validar el producto es perfecto; si el volumen crece
o Microsoft lo restringe, el plan B documentado es self-host de **Piper** o
**Kokoro** en el mismo VPS, manteniendo esta misma API (el editor no cambia).
