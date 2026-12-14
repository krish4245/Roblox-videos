"""TTS provider implementations: Fish Audio, ElevenLabs (optional), Edge-TTS (free), Windows SAPI."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path
from typing import Any


def synthesize_with_edge_tts(
    text: str,
    out_audio_path: Path,
    voice: str = "en-US-AndrewMultilingualNeural",
    rate: str = "+32%",
    pitch: str = "+28Hz",
) -> None:
    """Synthesize speech using free Microsoft Edge neural TTS."""
    import edge_tts

    async def _run() -> None:
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
        await communicate.save(str(out_audio_path))

    out_audio_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_run())


def synthesize_with_sapi(
    text: str,
    out_wav_path: Path,
    voice_name: str = "Microsoft David Desktop",
    rate: int = 3,
) -> None:
    """Synthesize speech offline on Windows via System.Speech.Synthesis."""
    out_wav_path.parent.mkdir(parents=True, exist_ok=True)
    safe_text = text.replace("'", "''")
    safe_voice = voice_name.replace("'", "''")
    safe_path = str(out_wav_path).replace("'", "''")
    ps_script = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"try {{ $s.SelectVoice('{safe_voice}') }} catch {{}}; "
        f"$s.Rate = {int(rate)}; "
        f"$s.SetOutputToWaveFile('{safe_path}'); "
        f"$s.Speak('{safe_text}'); "
        "$s.SetOutputToNull(); $s.Dispose()"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0 or not out_wav_path.is_file() or out_wav_path.stat().st_size == 0:
        raise RuntimeError(f"Windows SAPI TTS failed: {proc.stderr or proc.stdout}")


def synthesize_with_elevenlabs(
    text: str,
    out_audio_path: Path,
    api_key: str,
    voice_id: str,
    model_id: str = "eleven_turbo_v2_5",
    stability: float = 0.45,
    similarity_boost: float = 0.75,
) -> None:
    """Optional paid ElevenLabs TTS synthesis using user-supplied environment API key."""
    import requests

    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY is not configured.")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload: dict[str, Any] = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
        },
    }
    response = requests.post(url, headers=headers, json=payload, timeout=45)
    response.raise_for_status()
    out_audio_path.parent.mkdir(parents=True, exist_ok=True)
    out_audio_path.write_bytes(response.content)


def synthesize_with_fish_audio(
    text: str,
    out_audio_path: Path,
    api_key: str,
    reference_id: str = "5355e61fa47849b4bac5a3417837eb58",
    model: str = "",
    audio_format: str = "mp3",
) -> None:
    """Fish Audio TTS synthesis (defaults to the 'roblox rant' voice model)."""
    import requests

    if not api_key:
        raise ValueError("FISH_API_KEY is not configured.")
    url = "https://api.fish.audio/v1/tts"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    if model.strip():
        headers["model"] = model.strip()
    payload: dict[str, Any] = {
        "text": text,
        "reference_id": reference_id,
        "format": audio_format,
    }
    response = requests.post(url, headers=headers, json=payload, timeout=45)
    response.raise_for_status()
    out_audio_path.parent.mkdir(parents=True, exist_ok=True)
    out_audio_path.write_bytes(response.content)
