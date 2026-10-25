"""Curated voice whitelist.

Only these ids are accepted by /tts — the client never passes arbitrary voice
names through to the Azure endpoint. English first (target audience), Spanish
second, a couple of extras for meme range.
"""

VOICES = [
    # English — Multilingual: the most natural Edge voices (breathing, livelier intonation).
    # They are the editor's defaults; the classic ones stay for variety.
    {"id": "en-US-AndrewMultilingualNeural", "label": "Andrew (natural)", "lang": "en-US", "gender": "m"},
    {"id": "en-US-BrianMultilingualNeural", "label": "Brian (natural)", "lang": "en-US", "gender": "m"},
    {"id": "en-US-AvaMultilingualNeural", "label": "Ava (natural)", "lang": "en-US", "gender": "f"},
    {"id": "en-US-EmmaMultilingualNeural", "label": "Emma (natural)", "lang": "en-US", "gender": "f"},
    {"id": "en-AU-WilliamMultilingualNeural", "label": "William (natural, AU)", "lang": "en-AU", "gender": "m"},
    # English (US)
    {"id": "en-US-AndrewNeural", "label": "Andrew", "lang": "en-US", "gender": "m"},
    {"id": "en-US-BrianNeural", "label": "Brian", "lang": "en-US", "gender": "m"},
    {"id": "en-US-GuyNeural", "label": "Guy", "lang": "en-US", "gender": "m"},
    {"id": "en-US-ChristopherNeural", "label": "Christopher (deep)", "lang": "en-US", "gender": "m"},
    {"id": "en-US-AvaNeural", "label": "Ava", "lang": "en-US", "gender": "f"},
    {"id": "en-US-JennyNeural", "label": "Jenny", "lang": "en-US", "gender": "f"},
    {"id": "en-US-AriaNeural", "label": "Aria", "lang": "en-US", "gender": "f"},
    {"id": "en-US-AnaNeural", "label": "Ana (kid)", "lang": "en-US", "gender": "f"},
    # English (UK/AU)
    {"id": "en-GB-RyanNeural", "label": "Ryan (UK)", "lang": "en-GB", "gender": "m"},
    {"id": "en-GB-SoniaNeural", "label": "Sonia (UK)", "lang": "en-GB", "gender": "f"},
    {"id": "en-AU-WilliamNeural", "label": "William (AU)", "lang": "en-AU", "gender": "m"},
    # Spanish
    {"id": "es-MX-JorgeNeural", "label": "Jorge (MX)", "lang": "es-MX", "gender": "m"},
    {"id": "es-MX-DaliaNeural", "label": "Dalia (MX)", "lang": "es-MX", "gender": "f"},
    {"id": "es-ES-AlvaroNeural", "label": "Álvaro (ES)", "lang": "es-ES", "gender": "m"},
    {"id": "es-ES-ElviraNeural", "label": "Elvira (ES)", "lang": "es-ES", "gender": "f"},
    {"id": "es-CO-GonzaloNeural", "label": "Gonzalo (CO)", "lang": "es-CO", "gender": "m"},
    {"id": "es-CO-SalomeNeural", "label": "Salomé (CO)", "lang": "es-CO", "gender": "f"},
    # Extras with meme range
    {"id": "en-US-EricNeural", "label": "Eric", "lang": "en-US", "gender": "m"},
    {"id": "en-US-MichelleNeural", "label": "Michelle", "lang": "en-US", "gender": "f"},
]

VOICE_IDS = {v["id"] for v in VOICES}
DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
