"""Longform documentary narration synthesis (free Edge-TTS default + optional Fish/ElevenLabs + SAPI)."""

from __future__ import annotations

import asyncio
import os
import subprocess
import wave
from pathlib import Path
from typing import Any

import requests

from core.config_loader import LongformConfig
from core.story_engine.architect import LongformProject


def get_wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        frames = wf.getnframes()
        rate = wf.getframerate()
        return round(frames / float(rate), 3) if rate > 0 else 0.0


def _to_mono_wav(ffmpeg_exe: str, src: Path, dst_wav: Path, sample_rate: int = 44100) -> None:
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [ffmpeg_exe, "-y", "-i", str(src), "-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s16le", str(dst_wav)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0 or not dst_wav.is_file():
        raise RuntimeError(f"FFmpeg WAV normalize failed: {proc.stderr[-400:]}")


def _synth_edge_tts(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    async def _run() -> None:
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
        await comm.save(str(out_mp3))

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_run())


def _synth_sapi(text: str, out_wav: Path, voice_name: str, rate: int = 0) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    safe_t = text.replace("'", "''")
    safe_v = voice_name.replace("'", "''")
    safe_p = str(out_wav).replace("'", "''")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"try {{ $s.SelectVoice('{safe_v}') }} catch {{}}; "
        f"$s.Rate = {int(rate)}; $s.SetOutputToWaveFile('{safe_p}'); $s.Speak('{safe_t}'); "
        "$s.SetOutputToNull(); $s.Dispose()"
    )
    proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=60, check=False)
    if proc.returncode != 0 or not out_wav.is_file():
        raise RuntimeError(f"SAPI failed: {proc.stderr or proc.stdout}")


def _synth_fish_audio(text: str, out_mp3: Path, api_key: str, reference_id: str) -> None:
    resp = requests.post(
        "https://api.fish.audio/v1/tts",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"text": text, "reference_id": reference_id, "format": "mp3"},
        timeout=45,
    )
    resp.raise_for_status()
    out_mp3.write_bytes(resp.content)


def synthesize_longform_narration(
    config: LongformConfig,
    project: LongformProject,
    out_dir: Path,
    preferred_provider: str | None = None,
) -> tuple[Path, dict[int, float]]:
    """Synthesize every beat line consistently (reusing cached WAVs) and return master narration WAV + per-beat durations."""
    if not config.ffmpeg_executable:
        raise RuntimeError("FFmpeg is required.")

    lines_dir = out_dir / "beats"
    lines_dir.mkdir(parents=True, exist_ok=True)

    nar_cfg = config.voice.get("narration", {})
    prov_cfg = config.voice.get("providers", {})
    sr = int(nar_cfg.get("target_sample_rate", 44100))

    priority = list(nar_cfg.get("provider_priority", ["edge_tts", "fish_audio", "elevenlabs", "sapi"]))
    if preferred_provider and preferred_provider in priority:
        priority.remove(preferred_provider)
        priority.insert(0, preferred_provider)

    durations: dict[int, float] = {}
    concat_entries: list[str] = []
    locked_provider: str | None = preferred_provider

    for beat in project.beats:
        wav_p = lines_dir / f"beat_{beat.beat_number:03d}.wav"
        if wav_p.is_file() and wav_p.stat().st_size > 1000:
            durations[beat.beat_number] = get_wav_duration(wav_p)
            concat_entries.append(f"file '{wav_p.resolve().as_posix()}'")
            continue

        order = [locked_provider] + [p for p in priority if p != locked_provider] if locked_provider else list(priority)
        tmp_mp3 = wav_p.with_suffix(".raw.mp3")
        tmp_wav = wav_p.with_suffix(".raw.wav")
        ok = False
        for prov in order:
            try:
                if prov == "edge_tts":
                    ec = prov_cfg.get("edge_tts", {})
                    _synth_edge_tts(
                        beat.narration_text,
                        tmp_mp3,
                        ec.get("default_voice", "en-US-AndrewMultilingualNeural"),
                        ec.get("rate", "+4%"),
                        ec.get("pitch", "-2Hz"),
                    )
                    _to_mono_wav(config.ffmpeg_executable, tmp_mp3, wav_p, sr)
                    locked_provider = "edge_tts"
                    ok = True
                    break
                if prov == "fish_audio" and config.fish_api_key:
                    fc = prov_cfg.get("fish_audio", {})
                    _synth_fish_audio(
                        beat.narration_text,
                        tmp_mp3,
                        config.fish_api_key,
                        os.environ.get("FISH_VOICE_ID") or fc.get("default_reference_id", "5355e61fa47849b4bac5a3417837eb58"),
                    )
                    _to_mono_wav(config.ffmpeg_executable, tmp_mp3, wav_p, sr)
                    locked_provider = "fish_audio"
                    ok = True
                    break
                if prov == "sapi":
                    sc = prov_cfg.get("sapi", {})
                    _synth_sapi(beat.narration_text, tmp_wav, sc.get("default_voice", "Microsoft David Desktop"), int(sc.get("rate", 0)))
                    _to_mono_wav(config.ffmpeg_executable, tmp_wav, wav_p, sr)
                    locked_provider = "sapi"
                    ok = True
                    break
            except Exception as exc:
                if any(c in str(exc) for c in ("401", "402", "403", "429")) and prov in priority:
                    priority.remove(prov)
            finally:
                tmp_mp3.unlink(missing_ok=True)
                tmp_wav.unlink(missing_ok=True)

        if not ok:
            raise RuntimeError(f"Failed synthesizing beat {beat.beat_number}")
        durations[beat.beat_number] = get_wav_duration(wav_p)
        concat_entries.append(f"file '{wav_p.resolve().as_posix()}'")

    concat_txt = out_dir / "narration_concat.txt"
    concat_txt.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")
    master_wav = out_dir / f"{project.project_id}_narration.wav"
    proc = subprocess.run(
        [config.ffmpeg_executable, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le", str(master_wav)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if proc.returncode != 0 or not master_wav.is_file():
        raise RuntimeError(f"Narration concat failed: {proc.stderr[-400:]}")
    return master_wav, durations
