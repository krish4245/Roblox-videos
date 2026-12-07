"""Generates 100% legal royalty-free procedural music loops and SFX WAVs in assets/."""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path


SAMPLE_RATE = 44100


def _write_wav(path: Path, samples: list[float]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        clipped = [max(-0.95, min(0.95, s)) for s in samples]
        pcm = struct.pack(f"<{len(clipped)}h", *(int(s * 32767) for s in clipped))
        wf.writeframes(pcm)
    return path


def _synth_music_loop(freqs: tuple[float, ...], tempo_hz: float, duration_sec: float = 8.0, minor: bool = False) -> list[float]:
    total = int(SAMPLE_RATE * duration_sec)
    out = [0.0] * total
    for i in range(total):
        t = i / SAMPLE_RATE
        step = int(t * tempo_hz) % len(freqs)
        base_f = freqs[step]
        third = base_f * (1.189 if minor else 1.2599)
        fifth = base_f * 1.498
        beat_pos = (t * tempo_hz) % 1.0
        env = math.exp(-beat_pos * 3.2)
        pad = 0.28 * math.sin(2 * math.pi * base_f * t) + 0.16 * math.sin(2 * math.pi * fifth * t)
        arp = env * 0.24 * math.sin(2 * math.pi * third * 2.0 * t)
        bass = 0.25 * math.sin(2 * math.pi * (base_f * 0.5) * t)
        out[i] = (pad + arp + bass) * 0.55
    return out


def _synth_sfx(kind: str) -> list[float]:
    if kind in ("impact_boom", "heavy_lock", "stamp_slam"):
        dur = 0.55
        n = int(SAMPLE_RATE * dur)
        return [
            math.exp(-7.0 * (i / SAMPLE_RATE)) * math.sin(2 * math.pi * (130 - 80 * (i / n)) * (i / SAMPLE_RATE)) * 0.85
            for i in range(n)
        ]
    if kind in ("lightbulb_ding", "soft_chime", "sparkle_chime", "power_up_chime", "outro_chime"):
        dur = 0.55
        n = int(SAMPLE_RATE * dur)
        return [
            math.exp(-5.0 * (i / SAMPLE_RATE))
            * (0.5 * math.sin(2 * math.pi * 880 * (i / SAMPLE_RATE)) + 0.35 * math.sin(2 * math.pi * 1320 * (i / SAMPLE_RATE)))
            for i in range(n)
        ]
    if kind in ("victory_fanfare", "crowd_cheer"):
        dur = 0.90
        n = int(SAMPLE_RATE * dur)
        notes = (523.25, 659.25, 783.99, 1046.5)
        out = []
        for i in range(n):
            t = i / SAMPLE_RATE
            f = notes[min(3, int((i / n) * 4))]
            out.append(0.55 * math.exp(-2.0 * (t % 0.25)) * math.sin(2 * math.pi * f * t))
        return out
    if kind in ("funny_boing", "comedy_pop"):
        dur = 0.40
        n = int(SAMPLE_RATE * dur)
        return [
            0.7 * math.exp(-4.5 * (i / SAMPLE_RATE)) * math.sin(2 * math.pi * (240 + 380 * (i / n)) * (i / SAMPLE_RATE))
            for i in range(n)
        ]
    if kind in ("alarm_beep", "tick_tock", "heartbeat"):
        dur = 0.45
        n = int(SAMPLE_RATE * dur)
        return [
            (0.65 * math.sin(2 * math.pi * 920 * (i / SAMPLE_RATE)) if ((i / SAMPLE_RATE) % 0.22) < 0.10 else 0.0)
            for i in range(n)
        ]
    # whoosh / footsteps / suspense_riser / default transition
    dur = 0.40
    n = int(SAMPLE_RATE * dur)
    return [
        0.5 * math.sin(math.pi * (i / n)) * math.sin(2 * math.pi * (180 + 420 * (i / n)) * (i / SAMPLE_RATE))
        for i in range(n)
    ]


def ensure_audio_library(music_dir: Path, sfx_dir: Path) -> dict[str, list[str]]:
    """Ensure legal procedural royalty-free music stems and SFX exist in assets/."""
    music_specs = {
        "suspense": ((220.0, 207.65, 196.0, 220.0), 2.0, True),
        "playful": ((261.63, 329.63, 392.0, 329.63), 3.0, False),
        "quirky": ((293.66, 349.23, 392.0, 329.63), 3.2, False),
        "warm": ((261.63, 293.66, 349.23, 392.0), 1.5, False),
        "tense": ((196.0, 207.65, 233.08, 196.0), 3.5, True),
        "sad": ((220.0, 196.0, 174.61, 164.81), 1.2, True),
        "dark_mystery": ((146.83, 155.56, 174.61, 146.83), 1.8, True),
        "thinking": ((246.94, 293.66, 329.63, 293.66), 2.5, False),
        "clever": ((293.66, 369.99, 440.0, 587.33), 3.5, False),
        "upbeat": ((329.63, 392.0, 440.0, 523.25), 4.0, False),
        "climax": ((261.63, 311.13, 392.0, 523.25), 4.0, True),
        "triumphant": ((261.63, 329.63, 392.0, 523.25), 3.0, False),
        "ambience_town": ((110.0, 110.0, 116.54, 110.0), 0.5, False),
    }
    sfx_names = (
        "impact_boom",
        "whoosh",
        "tick_tock",
        "funny_boing",
        "comedy_pop",
        "crowd_murmur",
        "soft_chime",
        "alarm_beep",
        "footsteps_fast",
        "stamp_slam",
        "heavy_lock",
        "heartbeat",
        "suspense_riser",
        "creak_door",
        "gasp_sting",
        "footsteps_heavy",
        "page_flip",
        "lightbulb_ding",
        "sparkle_chime",
        "power_up_chime",
        "crowd_gasp",
        "victory_fanfare",
        "crowd_cheer",
        "outro_chime",
    )

    created_music: list[str] = []
    for name, (freqs, tempo, minor) in music_specs.items():
        path = music_dir / f"{name}.wav"
        if not path.is_file():
            _write_wav(path, _synth_music_loop(freqs, tempo, duration_sec=8.0, minor=minor))
        created_music.append(str(path))

    created_sfx: list[str] = []
    for name in sfx_names:
        path = sfx_dir / f"{name}.wav"
        if not path.is_file():
            _write_wav(path, _synth_sfx(name))
        created_sfx.append(str(path))

    return {"music": created_music, "sfx": created_sfx}
