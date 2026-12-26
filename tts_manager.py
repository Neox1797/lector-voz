"""Gestor híbrido de voces: Piper TTS (100% offline) + Edge TTS (online ultra natural)."""

import asyncio
import io
import os
import urllib.request
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import edge_tts

try:
    from piper_tts import PiperVoice, SynthesisConfig
except ImportError:  # pragma: no cover - opcional en entornos ligeros (ej. serverless)
    PiperVoice = None  # type: ignore[assignment]
    SynthesisConfig = None  # type: ignore[assignment]

# En Vercel el sistema de archivos del proyecto es de solo lectura; solo /tmp es escribible
VOICES_DIR = (
    Path("/tmp/lector-voz-voices")
    if os.environ.get("VERCEL")
    else Path(__file__).parent / "voices"
)
VOICES_DIR.mkdir(parents=True, exist_ok=True)

HF_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"

# Voces neuronales online (Edge TTS): muy expresivas, sin descarga previa
EDGE_VOICE_CATALOG: List[dict] = [
    {
        "id": "es-MX-JorgeNeural",
        "name": "Jorge (Español México · Natural)",
        "language": "es",
        "lang_label": "Español (MX)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
    {
        "id": "es-MX-DaliaNeural",
        "name": "Dalia (Español México · Natural)",
        "language": "es",
        "lang_label": "Español (MX)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
    {
        "id": "es-ES-AlvaroNeural",
        "name": "Álvaro (Español España · Natural)",
        "language": "es",
        "lang_label": "Español (ES)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
    {
        "id": "es-ES-ElviraNeural",
        "name": "Elvira (Español España · Natural)",
        "language": "es",
        "lang_label": "Español (ES)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
    {
        "id": "es-AR-TomasNeural",
        "name": "Tomás (Español Argentina · Natural)",
        "language": "es",
        "lang_label": "Español (AR)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
    {
        "id": "en-US-AndrewNeural",
        "name": "Andrew (English US · Natural)",
        "language": "en",
        "lang_label": "English (US)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
    {
        "id": "en-US-JennyNeural",
        "name": "Jenny (English US · Natural)",
        "language": "en",
        "lang_label": "English (US)",
        "quality": "🌐 Online · Ultra natural",
        "engine": "edge",
    },
]

# Voces Piper descargables (100% offline)
PIPER_VOICE_CATALOG: List[dict] = [
    {
        "id": "es_MX-ald-medium",
        "name": "Ald (Español México)",
        "language": "es",
        "lang_label": "Español (MX)",
        "quality": "💾 Offline · ~63 MB",
        "engine": "piper",
        "hf_path": "es/es_MX/ald/medium/es_MX-ald-medium",
    },
    {
        "id": "es_MX-claude-high",
        "name": "Claude (Español México)",
        "language": "es",
        "lang_label": "Español (MX)",
        "quality": "💾 Offline · Alta · ~63 MB",
        "engine": "piper",
        "hf_path": "es/es_MX/claude/high/es_MX-claude-high",
    },
    {
        "id": "es_ES-davefx-medium",
        "name": "DaveFX (Español España)",
        "language": "es",
        "lang_label": "Español (ES)",
        "quality": "💾 Offline · ~63 MB",
        "engine": "piper",
        "hf_path": "es/es_ES/davefx/medium/es_ES-davefx-medium",
    },
    {
        "id": "es_ES-sharvard-medium",
        "name": "Sharvard (Español España)",
        "language": "es",
        "lang_label": "Español (ES)",
        "quality": "💾 Offline · ~63 MB",
        "engine": "piper",
        "hf_path": "es/es_ES/sharvard/medium/es_ES-sharvard-medium",
    },
    {
        "id": "es_AR-daniela-high",
        "name": "Daniela (Español Argentina)",
        "language": "es",
        "lang_label": "Español (AR)",
        "quality": "💾 Offline · Alta · ~63 MB",
        "engine": "piper",
        "hf_path": "es/es_AR/daniela/high/es_AR-daniela-high",
    },
    {
        "id": "en_US-amy-medium",
        "name": "Amy (English US)",
        "language": "en",
        "lang_label": "English (US)",
        "quality": "💾 Offline · ~63 MB",
        "engine": "piper",
        "hf_path": "en/en_US/amy/medium/en_US-amy-medium",
    },
    {
        "id": "en_US-ryan-high",
        "name": "Ryan (English US)",
        "language": "en",
        "lang_label": "English (US)",
        "quality": "💾 Offline · Alta · ~114 MB",
        "engine": "piper",
        "hf_path": "en/en_US/ryan/high/en_US-ryan-high",
    },
    {
        "id": "en_GB-alba-medium",
        "name": "Alba (English UK)",
        "language": "en",
        "lang_label": "English (UK)",
        "quality": "💾 Offline · ~63 MB",
        "engine": "piper",
        "hf_path": "en/en_GB/alba/medium/en_GB-alba-medium",
    },
]

VOICE_CATALOG: List[dict] = EDGE_VOICE_CATALOG + PIPER_VOICE_CATALOG
_VOICE_MAP: Dict[str, dict] = {v["id"]: v for v in VOICE_CATALOG}
_LOADED_PIPER_VOICES: Dict[str, Any] = {}


def _voice_files(voice_id: str) -> tuple[Path, Path]:
    return (
        VOICES_DIR / f"{voice_id}.onnx",
        VOICES_DIR / f"{voice_id}.onnx.json",
    )


def is_voice_downloaded(voice_id: str) -> bool:
    meta = _VOICE_MAP.get(voice_id)
    if not meta:
        return False
    if meta["engine"] == "edge":
        return True
    onnx_path, json_path = _voice_files(voice_id)
    return onnx_path.exists() and onnx_path.stat().st_size > 1000 and json_path.exists()


def list_voices() -> List[dict]:
    """Devuelve el catálogo completo indicando disponibilidad."""
    return [
        {**v, "downloaded": is_voice_downloaded(v["id"])}
        for v in VOICE_CATALOG
    ]


def download_voice(voice_id: str) -> dict:
    """Descarga los archivos .onnx y .onnx.json de una voz Piper."""
    if voice_id not in _VOICE_MAP:
        raise ValueError(f"Voz desconocida: {voice_id}")
    meta = _VOICE_MAP[voice_id]
    if meta["engine"] == "edge":
        return {"id": voice_id, "downloaded": True, "status": "online_ready"}

    if is_voice_downloaded(voice_id):
        return {"id": voice_id, "downloaded": True, "status": "already_downloaded"}

    hf_path = meta["hf_path"]
    onnx_path, json_path = _voice_files(voice_id)

    for ext, dest in ((".onnx", onnx_path), (".onnx.json", json_path)):
        url = f"{HF_BASE}/{hf_path}{ext}?download=true"
        tmp_dest = dest.with_suffix(dest.suffix + ".tmp")
        req = urllib.request.Request(url, headers={"User-Agent": "LectorVoz/1.0"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp_dest, "wb") as out:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                out.write(chunk)
        os.replace(tmp_dest, dest)

    return {"id": voice_id, "downloaded": True, "status": "downloaded"}


def _get_piper_voice(voice_id: str) -> Any:
    if PiperVoice is None or SynthesisConfig is None:
        raise RuntimeError(
            "Piper TTS no está disponible en este entorno. Selecciona una voz online (Edge TTS)."
        )
    if not is_voice_downloaded(voice_id):
        raise FileNotFoundError(
            f"La voz '{voice_id}' no está descargada. Descárgala primero desde el gestor de voces."
        )
    if voice_id not in _LOADED_PIPER_VOICES:
        onnx_path, _ = _voice_files(voice_id)
        _LOADED_PIPER_VOICES[voice_id] = PiperVoice.load(str(onnx_path))
    return _LOADED_PIPER_VOICES[voice_id]


def _synthesize_piper_wav(text: str, voice_id: str, speed: float) -> bytes:
    voice = _get_piper_voice(voice_id)
    clamped_speed = max(0.5, min(2.5, speed))
    syn_config = SynthesisConfig(length_scale=1.0 / clamped_speed)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        voice.synthesize_wav(text, wav_file, syn_config=syn_config)
    return buf.getvalue()


async def _synthesize_edge_mp3(text: str, voice_id: str, speed: float) -> bytes:
    clamped_speed = max(0.5, min(2.5, speed))
    rate_pct = round((clamped_speed - 1.0) * 100)
    rate_str = f"{rate_pct:+d}%"
    communicate = edge_tts.Communicate(text, voice_id, rate=rate_str)
    buf = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            buf.write(chunk["data"])
    data = buf.getvalue()
    if not data:
        raise RuntimeError("Edge TTS no devolvió audio (verifica tu conexión a internet).")
    return data


async def synthesize_audio_async(
    text: str, voice_id: str, speed: float = 1.0
) -> Tuple[bytes, str]:
    """Genera audio con Piper (WAV offline) o Edge TTS (MP3 online)."""
    meta = _VOICE_MAP.get(voice_id)
    if not meta:
        raise ValueError(f"Voz desconocida: {voice_id}")

    if meta["engine"] == "edge":
        mp3_bytes = await _synthesize_edge_mp3(text, voice_id, speed)
        return mp3_bytes, "audio/mpeg"

    wav_bytes = await asyncio.to_thread(_synthesize_piper_wav, text, voice_id, speed)
    return wav_bytes, "audio/wav"


def _synthesize_piper_chunks_wav(
    texts: List[str], voice_id: str, speed: float
) -> bytes:
    voice = _get_piper_voice(voice_id)
    clamped_speed = max(0.5, min(2.5, speed))
    syn_config = SynthesisConfig(length_scale=1.0 / clamped_speed)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_file:
        wav_file.setframerate(voice.config.sample_rate)
        wav_file.setsampwidth(2)
        wav_file.setnchannels(1)
        for text in texts:
            if not text.strip():
                continue
            voice.synthesize_wav(
                text, wav_file, syn_config=syn_config, set_wav_format=False
            )
    return buf.getvalue()


async def synthesize_chunks_async(
    texts: List[str], voice_id: str, speed: float = 1.0
) -> Tuple[bytes, str, str]:
    """Sintetiza múltiples fragmentos para descarga: devuelve (bytes, media_type, ext)."""
    meta = _VOICE_MAP.get(voice_id)
    if not meta:
        raise ValueError(f"Voz desconocida: {voice_id}")

    if meta["engine"] == "edge":
        combined = " ".join(t.strip() for t in texts if t.strip())
        mp3_bytes = await _synthesize_edge_mp3(combined, voice_id, speed)
        return mp3_bytes, "audio/mpeg", "mp3"

    wav_bytes = await asyncio.to_thread(
        _synthesize_piper_chunks_wav, texts, voice_id, speed
    )
    return wav_bytes, "audio/wav", "wav"
