"""Pass 2 narration, exact WordBoundary caption timings, and sound design (waiter/restaurant analogy)."""

from __future__ import annotations

import asyncio
import json
import math
import random
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import edge_tts

STUDIO_ROOT = Path(__file__).resolve().parents[2]
if str(STUDIO_ROOT) not in sys.path:
    sys.path.insert(0, str(STUDIO_ROOT))

from core.config_loader import load_longform_config  # noqa: E402

PROJ_DIR = Path(__file__).resolve().parent
AUDIO_DIR = PROJ_DIR / "audio_v2"
LINES_DIR = AUDIO_DIR / "lines"

SR = 44100
FPS = 30
VOICE = "en-US-AndrewNeural"
EDGE_RATE = "-5%"
EDGE_PITCH = "+1Hz"
TRANSITION_FRAMES = 14

SCENES: list[dict[str, Any]] = [
    {
        "scene_id": "scene_01_hook",
        "title": "LIVE TITLE",
        "lead_pad_sec": 0.45,
        "tail_pad_sec": 2.15,
        "alex_range": [0, 271],
        "sfx": [
            {"offset_sec": 0.15, "kind": "whoosh"},
            {"offset_sec": 3.40, "kind": "tick"},
            {"offset_sec": 4.20, "kind": "tick"},
            {"offset_sec": 8.93, "kind": "chime"},
        ],
        "text": (
            "Look at this video's title right now. "
            "When you hit play or tap like, a tiny program behind the scenes notices. "
            "Moments later, it rewrites the title for everyone watching."
        ),
    },
    {
        "scene_id": "scene_02_restaurant_api",
        "title": "THE WAITER & VIP PASS",
        "lead_pad_sec": 0.45,
        "tail_pad_sec": 1.05,
        "alex_range": [272, 674],
        "sfx": [
            {"offset_sec": 0.0, "kind": "whoosh"},
            {"offset_sec": 4.8, "kind": "tick"},
            {"offset_sec": 10.6, "kind": "chime"},
            {"offset_sec": 14.0, "kind": "tick"},
        ],
        "text": (
            "Think of YouTube like a busy restaurant. "
            "The kitchen holds your live view and like counts. "
            "A tiny waiter runs between your screen and the kitchen carrying short notes. "
            "We call that waiter an API, and our VIP kitchen pass is OAuth."
        ),
    },
    {
        "scene_id": "scene_03_polling_menu",
        "title": "POLLING & THE MENU",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 1.05,
        "alex_range": [675, 1262],
        "sfx": [
            {"offset_sec": 0.0, "kind": "whoosh"},
            {"offset_sec": 2.9, "kind": "tick"},
            {"offset_sec": 6.4, "kind": "tick"},
            {"offset_sec": 10.8, "kind": "chime"},
        ],
        "text": (
            "Next, we ring the bell every minute to check if anyone new walked in. "
            "Asking repeatedly is called polling. "
            "Only when the counts change does the waiter grab a marker and write the new title on the menu."
        ),
    },
    {
        "scene_id": "scene_04_quota",
        "title": "DAILY QUOTA",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 1.05,
        "alex_range": [1263, 1747],
        "sfx": [
            {"offset_sec": 0.0, "kind": "whoosh"},
            {"offset_sec": 3.0, "kind": "tick"},
            {"offset_sec": 6.8, "kind": "tick"},
            {"offset_sec": 11.4, "kind": "chime"},
        ],
        "text": (
            "Why not ask every second? "
            "YouTube gives us a daily allowance of questions called a quota. "
            "Changing the title costs much more than just asking, "
            "so we only update the menu when the numbers actually change."
        ),
    },
    {
        "scene_id": "scene_05_delay",
        "title": "HONEST DELAY",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 1.05,
        "alex_range": [1748, 2207],
        "sfx": [
            {"offset_sec": 0.0, "kind": "whoosh"},
            {"offset_sec": 4.6, "kind": "tick"},
            {"offset_sec": 8.8, "kind": "chime"},
        ],
        "text": (
            "Because the kitchen double-checks every view to block fake clicks, there is a small pause. "
            "It updates within a minute or so, not the exact second. "
            "Clean, simple, and zero wasted effort."
        ),
    },
    {
        "scene_id": "scene_06_endcard",
        "title": "LIKE TO CHANGE ME",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 1.85,
        "alex_range": [2208, 2456],
        "sfx": [
            {"offset_sec": 0.0, "kind": "whoosh"},
            {"offset_sec": 5.73, "kind": "tick"},
            {"offset_sec": 7.07, "kind": "chime"},
        ],
        "text": (
            "Every view and every like becomes part of the title itself. "
            "So go ahead, tap that like button, and watch me change."
        ),
    },
]


async def _synth_edge_with_words(text: str, out_mp3: Path) -> list[dict[str, Any]]:
    comm = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate=EDGE_RATE,
        pitch=EDGE_PITCH,
        boundary="WordBoundary",
    )
    words: list[dict[str, Any]] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    with out_mp3.open("wb") as audio_file:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio_file.write(chunk["data"])
            elif ctype == "WordBoundary":
                offset_s = float(chunk["offset"]) / 10_000_000.0
                dur_s = float(chunk["duration"]) / 10_000_000.0
                words.append(
                    {
                        "word": str(chunk["text"]),
                        "offset_sec": round(offset_s, 4),
                        "duration_sec": round(max(0.08, dur_s), 4),
                    }
                )
    return words


def _mp3_to_wav_exact(ffmpeg_exe: str, mp3_path: Path, wav_path: Path) -> float:
    proc = subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(mp3_path),
            "-ar",
            str(SR),
            "-ac",
            "1",
            "-sample_fmt",
            "s16",
            str(wav_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or not wav_path.is_file():
        raise RuntimeError(f"FFmpeg decode failed for {mp3_path}: {proc.stderr[-400:]}")
    with wave.open(str(wav_path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


def _read_wav_samples(wav_path: Path) -> list[float]:
    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    count = len(raw) // 2
    ints = struct.unpack(f"<{count}h", raw)
    return [v / 32768.0 for v in ints]


def _write_wav(path: Path, buf: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = struct.pack(f"<{len(buf)}h", *(int(max(-0.98, min(0.98, math.tanh(s))) * 32767.0) for s in buf))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)


def _add_whoosh(buf: list[float], t_s: float, dur_s: float = 0.34, amp: float = 0.16) -> None:
    i0 = max(0, int(t_s * SR))
    n = int(dur_s * SR)
    rng = random.Random(int(t_s * 1000) + 17)
    lp = 0.0
    for k in range(n):
        if i0 + k >= len(buf):
            break
        u = k / max(1, n - 1)
        env = math.sin(u * math.pi) ** 1.35
        alpha = 0.05 + 0.32 * math.sin(u * math.pi)
        lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
        buf[i0 + k] += lp * env * amp


def _add_tick(buf: list[float], t_s: float, amp: float = 0.22) -> None:
    i0 = max(0, int(t_s * SR))
    dur_s = 0.055
    n = int(dur_s * SR)
    phase = 0.0
    for k in range(n):
        if i0 + k >= len(buf):
            break
        u = k / max(1, n - 1)
        f = 1480.0 - 520.0 * u
        phase += 2.0 * math.pi * f / SR
        env = math.exp(-u * 8.5) * min(1.0, k / max(1, int(0.002 * SR)))
        buf[i0 + k] += (math.sin(phase) + 0.3 * math.sin(phase * 2.1)) * env * amp


def _add_chime(buf: list[float], t_s: float, amp: float = 0.14) -> None:
    for delay, freq in ((0.0, 587.33), (0.07, 880.0)):
        i0 = max(0, int((t_s + delay) * SR))
        n = int(0.32 * SR)
        for k in range(n):
            if i0 + k >= len(buf):
                break
            u = k / max(1, n - 1)
            t = k / SR
            env = math.exp(-u * 5.2) * min(1.0, k / max(1, int(0.006 * SR)))
            buf[i0 + k] += math.sin(2.0 * math.pi * freq * t) * env * amp


def _build_ambient_pad(total_sec: float) -> list[float]:
    n = int(math.ceil(total_sec * SR))
    buf = [0.0] * n
    # Minimal Apple/Vercel warm synth pad (Dm9 -> Bbmaj7 -> F -> C)
    chords = [
        (146.83, 220.00, 261.63, 329.63),
        (116.54, 174.61, 220.00, 293.66),
        (174.61, 220.00, 261.63, 349.23),
        (130.81, 196.00, 246.94, 329.63),
    ]
    bar_sec = 4.5
    for idx in range(int(math.ceil(total_sec / bar_sec))):
        t_start = idx * bar_sec
        chord = chords[idx % len(chords)]
        i0 = int(t_start * SR)
        i1 = min(n, int((t_start + bar_sec + 0.6) * SR))
        span = i1 - i0
        for k in range(span):
            t = k / SR
            env = min(1.0, t / 0.7) * min(1.0, (span - k) / (0.8 * SR))
            pad = sum(math.sin(2.0 * math.pi * f * t) for f in chord) * 0.021
            sub = math.sin(2.0 * math.pi * (chord[0] * 0.5) * t) * 0.025
            buf[i0 + k] += (pad + sub) * env
    return buf


async def build_v2_audio() -> dict[str, Any]:
    cfg = load_longform_config()
    ffmpeg_exe = cfg.ffmpeg_executable
    if not ffmpeg_exe:
        raise RuntimeError("FFmpeg not found.")

    LINES_DIR.mkdir(parents=True, exist_ok=True)
    voice_master: list[float] = []
    scenes_meta: list[dict[str, Any]] = []
    sfx_events: list[tuple[float, str]] = []
    t_cursor = 0.0

    for idx, sc in enumerate(SCENES, start=1):
        mp3_p = LINES_DIR / f"{sc['scene_id']}.mp3"
        wav_p = LINES_DIR / f"{sc['scene_id']}.wav"
        words_p = LINES_DIR / f"{sc['scene_id']}_words.json"

        word_timings = await _synth_edge_with_words(sc["text"], mp3_p)
        words_p.write_text(json.dumps(word_timings, indent=2), encoding="utf-8")
        speech_dur = _mp3_to_wav_exact(ffmpeg_exe, mp3_p, wav_p)

        lead = float(sc["lead_pad_sec"])
        tail = float(sc["tail_pad_sec"])
        frames = max(30, int(round((lead + speech_dur + tail) * FPS)))
        scene_dur = frames / float(FPS)

        samples = _read_wav_samples(wav_p)
        scene_samples = ([0.0] * int(round(lead * SR))) + samples
        target_len = int(round(scene_dur * SR))
        if len(scene_samples) < target_len:
            scene_samples.extend([0.0] * (target_len - len(scene_samples)))
        else:
            scene_samples = scene_samples[:target_len]
        voice_master.extend(scene_samples)

        raw_tokens = sc["text"].split()
        global_words = []
        tok_idx = 0
        for w in word_timings:
            ws = t_cursor + lead + float(w["offset_sec"])
            we = ws + float(w["duration_sec"])
            display_word = str(w["word"])
            line_break_after = False
            # Re-attach original sentence punctuation cleanly where tokens align
            if tok_idx < len(raw_tokens):
                cand = raw_tokens[tok_idx]
                clean_w = "".join(ch for ch in display_word.lower() if ch.isalnum())
                clean_c = "".join(ch for ch in cand.lower() if ch.isalnum())
                if clean_w and (clean_w == clean_c or clean_c.startswith(clean_w) or clean_w in clean_c):
                    display_word = cand
                    line_break_after = cand.endswith((".", "?", "!"))
                    tok_idx += 1
            global_words.append(
                {
                    "word": display_word,
                    "startSec": round(ws, 4),
                    "endSec": round(we, 4),
                    "startFrame": int(round(ws * FPS)),
                    "endFrame": max(int(round(ws * FPS)) + 2, int(round(we * FPS))),
                    "breakAfter": line_break_after,
                }
            )

        for ev in sc.get("sfx", []):
            sfx_events.append((t_cursor + float(ev["offset_sec"]), str(ev["kind"])))

        scenes_meta.append(
            {
                "index": idx,
                "scene_id": sc["scene_id"],
                "title": sc["title"],
                "start_sec": round(t_cursor, 4),
                "duration_sec": round(scene_dur, 4),
                "frames": frames,
                "lead_pad_sec": lead,
                "speech_dur_sec": round(speech_dur, 4),
                "alex_range": sc["alex_range"],
                "text": sc["text"],
                "words": global_words,
            }
        )
        t_cursor += scene_dur

    total_sec = len(voice_master) / float(SR)
    _write_wav(AUDIO_DIR / "voice_master.wav", voice_master)
    _write_wav(AUDIO_DIR / "bgm_master.wav", _build_ambient_pad(total_sec))

    sfx_buf = [0.0] * len(voice_master)
    for t_ev, kind in sfx_events:
        if kind == "whoosh":
            _add_whoosh(sfx_buf, t_ev)
        elif kind == "tick":
            _add_tick(sfx_buf, t_ev)
        elif kind == "chime":
            _add_chime(sfx_buf, t_ev)
    _write_wav(AUDIO_DIR / "sfx_master.wav", sfx_buf)

    all_words = [w for s in scenes_meta for w in s["words"]]
    timeline = {
        "fps": FPS,
        "transition_frames": TRANSITION_FRAMES,
        "total_duration_sec": round(total_sec, 4),
        "total_frames": sum(s["frames"] for s in scenes_meta),
        "word_count": sum(len(s["text"].split()) for s in scenes_meta),
        "scenes": scenes_meta,
        "all_words": all_words,
    }
    (PROJ_DIR / "timeline_v2.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    return timeline


if __name__ == "__main__":
    tl = asyncio.run(build_v2_audio())
    print(json.dumps({k: v for k, v in tl.items() if k not in ("scenes", "all_words")}, indent=2))
    for s in tl["scenes"]:
        print(
            f"  {s['scene_id']}: {s['start_sec']:.2f}s -> {s['start_sec'] + s['duration_sec']:.2f}s "
            f"({s['frames']}f, words={len(s['words'])})"
        )
