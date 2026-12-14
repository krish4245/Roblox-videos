"""Synthesize Alex's ~90s explainer narration, compute frame-accurate speech envelopes, and build BGM + micro-foley SFX."""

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

from core.config_loader import load_longform_config

PROJ_DIR = Path(__file__).resolve().parent
AUDIO_DIR = PROJ_DIR / "audio"
LINES_DIR = AUDIO_DIR / "lines"

SR = 44100
FPS = 30
VOICE = "en-US-AndrewNeural"
EDGE_RATE = "+5%"
EDGE_PITCH = "+2Hz"

SCENES: list[dict[str, Any]] = [
    {
        "scene_id": "scene_01_hook",
        "title": "01 · LIVE TITLE HOOK",
        "lead_pad_sec": 0.45,
        "tail_pad_sec": 0.55,
        "gesture": "point_up_title",
        "expression": "happy",
        "sfx": [{"offset_sec": 0.15, "kind": "whoosh"}, {"offset_sec": 2.4, "kind": "pop"}, {"offset_sec": 5.0, "kind": "chime"}],
        "text": (
            "Look at this video's title right now. "
            "The moment someone views or likes it, a background script catches the change "
            "and rewrites the title automatically."
        ),
    },
    {
        "scene_id": "scene_02_api_oauth",
        "title": "02 · YOUTUBE DATA API v3 & OAUTH 2.0",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 0.50,
        "gesture": "point_diagram",
        "expression": "smiling",
        "sfx": [{"offset_sec": 0.1, "kind": "whoosh"}, {"offset_sec": 3.0, "kind": "tick"}, {"offset_sec": 6.2, "kind": "chime"}],
        "text": (
            "There's no hack here. Everything runs through the official YouTube Data API v3 over HTTPS, "
            "authenticated with an OAuth 2.0 offline refresh token so a cloud worker can edit metadata autonomously."
        ),
    },
    {
        "scene_id": "scene_03_read_modify_write",
        "title": "03 · READ-MODIFY-WRITE LOOP",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 0.55,
        "gesture": "explain_sweep",
        "expression": "smiling",
        "sfx": [{"offset_sec": 0.1, "kind": "whoosh"}, {"offset_sec": 3.4, "kind": "tick"}, {"offset_sec": 8.0, "kind": "pop"}, {"offset_sec": 13.0, "kind": "chime"}],
        "text": (
            "Every few seconds, the worker fires a videos.list GET request to read live statistics—viewCount and likeCount. "
            "Whenever either number moves, it executes a Read-Modify-Write: preserving categoryId, description, and tags, "
            "formatting the new title under 100 characters, and sending a videos.update PUT request."
        ),
    },
    {
        "scene_id": "scene_04_quota_math",
        "title": "04 · QUOTA MATH (1 VS 50 UNITS)",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 0.50,
        "gesture": "point_emphasis",
        "expression": "surprised",
        "sfx": [{"offset_sec": 0.1, "kind": "whoosh"}, {"offset_sec": 3.6, "kind": "tick"}, {"offset_sec": 7.4, "kind": "tick"}, {"offset_sec": 11.0, "kind": "pop"}],
        "text": (
            "Now here's the catch: Google caps every project at 10,000 quota units per day. "
            "Reading videos.list costs just 1 unit, while updating with videos.update costs 50. "
            "That gives a hard ceiling of 196 title updates per day until midnight Pacific Time."
        ),
    },
    {
        "scene_id": "scene_05_caching_backoff",
        "title": "05 · ANTI-BOT VERIFICATION & BACKOFF",
        "lead_pad_sec": 0.35,
        "tail_pad_sec": 0.50,
        "gesture": "point_diagram",
        "expression": "confused",
        "sfx": [{"offset_sec": 0.1, "kind": "whoosh"}, {"offset_sec": 4.2, "kind": "tick"}, {"offset_sec": 8.5, "kind": "chime"}],
        "text": (
            "So why doesn't one click flip the title in one millisecond? "
            "YouTube routes clicks through anti-bot view verification and distributed edge CDN caching. "
            "Smart scripts add change-detection, adaptive polling, and exponential backoff so zero quota is wasted."
        ),
    },
    {
        "scene_id": "scene_06_outro",
        "title": "06 · AUTOPILOT SUMMARY",
        "lead_pad_sec": 0.30,
        "tail_pad_sec": 0.85,
        "gesture": "outro_nod",
        "expression": "happy",
        "sfx": [{"offset_sec": 0.1, "kind": "whoosh"}, {"offset_sec": 2.8, "kind": "chime"}],
        "text": (
            "One view, one like, one Read-Modify-Write loop running on autopilot. "
            "Now you know how live-updating YouTube titles actually work."
        ),
    },
]


async def _synth_edge_mp3(text: str, out_mp3: Path) -> None:
    comm = edge_tts.Communicate(text=text, voice=VOICE, rate=EDGE_RATE, pitch=EDGE_PITCH)
    await comm.save(str(out_mp3))


def _mp3_to_wav_trim(ffmpeg_exe: str, mp3_path: Path, wav_path: Path) -> float:
    proc = subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(mp3_path),
            "-af",
            "silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB",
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


def _compute_mouth_envelope(samples: list[float], total_frames: int, fps: int) -> list[float]:
    spf = max(1, int(round(SR / fps)))
    env: list[float] = []
    peak = max((abs(s) for s in samples), default=0.01)
    norm = max(0.05, peak * 0.72)
    for f in range(total_frames):
        i0 = f * spf
        i1 = min(len(samples), i0 + spf)
        if i1 <= i0:
            env.append(0.0)
            continue
        rms = math.sqrt(sum(s * s for s in samples[i0:i1]) / (i1 - i0))
        val = min(1.0, max(0.0, (rms / norm - 0.08) * 1.25))
        env.append(round(val, 3))
    return env


def _add_whoosh(buf: list[float], t_s: float, dur_s: float = 0.28, amp: float = 0.14) -> None:
    i0 = max(0, int(t_s * SR))
    n = int(dur_s * SR)
    rng = random.Random(int(t_s * 1000))
    lp = 0.0
    for k in range(n):
        if i0 + k >= len(buf):
            break
        u = k / max(1, n - 1)
        env = math.sin(u * math.pi) ** 1.4
        alpha = 0.06 + 0.35 * math.sin(u * math.pi)
        lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
        buf[i0 + k] += lp * env * amp


def _add_tone(buf: list[float], t_s: float, f0: float, f1: float, dur_s: float, amp: float) -> None:
    i0 = max(0, int(t_s * SR))
    n = int(dur_s * SR)
    phase = 0.0
    for k in range(n):
        if i0 + k >= len(buf):
            break
        u = k / max(1, n - 1)
        f = f0 + (f1 - f0) * u
        phase += 2.0 * math.pi * f / SR
        env = math.exp(-u * 6.5) * min(1.0, k / max(1, int(0.005 * SR)))
        buf[i0 + k] += (math.sin(phase) + 0.25 * math.sin(phase * 2.0)) * env * amp


def _build_bgm(total_sec: float) -> list[float]:
    n = int(math.ceil(total_sec * SR))
    buf = [0.0] * n
    # Clean modern ambient tech pulse (Am -> F -> C -> G progression)
    chords = [
        (220.0, 261.63, 329.63),
        (174.61, 220.0, 261.63),
        (130.81, 196.00, 261.63),
        (196.00, 246.94, 293.66),
    ]
    bar_sec = 4.0
    for idx in range(int(math.ceil(total_sec / bar_sec))):
        t_start = idx * bar_sec
        chord = chords[idx % len(chords)]
        i0 = int(t_start * SR)
        i1 = min(n, int((t_start + bar_sec + 0.4) * SR))
        span = i1 - i0
        for k in range(span):
            t = k / SR
            env = min(1.0, t / 0.5) * min(1.0, (span - k) / (0.6 * SR))
            pad = sum(math.sin(2.0 * math.pi * f * t) for f in chord) * 0.028
            # Subtle 120 BPM muted pulse
            pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * 2.0 * t)
            sub = math.sin(2.0 * math.pi * (chord[0] * 0.5) * t) * (0.022 + 0.016 * pulse)
            buf[i0 + k] += (pad + sub) * env
    return buf


def _fmt_ass_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _write_ass_subtitles(scenes_meta: list[dict[str, Any]], out_ass: Path) -> None:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: RightSub,Inter,36,&H00F4F6FA,&H000000FF,&H00090B10,&H9905070B,1,0,0,0,100,100,0,0,1,2.2,0,3,520,76,44,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines: list[str] = [header]
    for sc in scenes_meta:
        words = sc["text"].split()
        t_start = sc["start_sec"] + sc["lead_pad_sec"]
        speech_dur = max(0.5, sc["speech_dur_sec"])
        # Group into crisp 7-9 word phrases on bottom-right so Alex on bottom-left is never covered
        chunk_size = 8
        chunks = [" ".join(words[i : i + chunk_size]) for i in range(0, len(words), chunk_size)]
        total_chars = sum(len(c) for c in chunks) or 1
        cur = t_start
        for c in chunks:
            d = speech_dur * (len(c) / total_chars)
            lines.append(f"Dialogue: 0,{_fmt_ass_time(cur)},{_fmt_ass_time(cur + d)},RightSub,,0,0,0,,{c}\n")
            cur += d
    out_ass.write_text("".join(lines), encoding="utf-8")


async def build_all_audio() -> dict[str, Any]:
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
        if not mp3_p.is_file():
            await _synth_edge_mp3(sc["text"], mp3_p)
        speech_dur = _mp3_to_wav_trim(ffmpeg_exe, mp3_p, wav_p)
        lead = float(sc["lead_pad_sec"])
        tail = float(sc["tail_pad_sec"])
        # Snap scene duration cleanly to integer frames at 30fps
        raw_dur = lead + speech_dur + tail
        frames = max(30, int(round(raw_dur * FPS)))
        scene_dur = frames / float(FPS)

        samples = _read_wav_samples(wav_p)
        lead_samples = [0.0] * int(round(lead * SR))
        scene_samples = lead_samples + samples
        target_len = int(round(scene_dur * SR))
        if len(scene_samples) < target_len:
            scene_samples.extend([0.0] * (target_len - len(scene_samples)))
        else:
            scene_samples = scene_samples[:target_len]

        voice_master.extend(scene_samples)
        mouth_env = _compute_mouth_envelope(scene_samples, frames, FPS)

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
                "gesture": sc["gesture"],
                "expression": sc["expression"],
                "text": sc["text"],
                "mouth_envelope": mouth_env,
            }
        )
        t_cursor += scene_dur

    total_sec = len(voice_master) / float(SR)
    _write_wav(AUDIO_DIR / "voice_master.wav", voice_master)
    _write_wav(AUDIO_DIR / "bgm_master.wav", _build_bgm(total_sec))

    sfx_buf = [0.0] * len(voice_master)
    for t_ev, kind in sfx_events:
        if kind == "whoosh":
            _add_whoosh(sfx_buf, t_ev, dur_s=0.26, amp=0.14)
        elif kind == "tick":
            _add_tone(sfx_buf, t_ev, 1250.0, 920.0, 0.06, 0.16)
        elif kind == "pop":
            _add_tone(sfx_buf, t_ev, 420.0, 780.0, 0.09, 0.19)
        elif kind == "chime":
            _add_tone(sfx_buf, t_ev, 660.0, 660.0, 0.24, 0.13)
            _add_tone(sfx_buf, t_ev + 0.06, 990.0, 990.0, 0.28, 0.11)
    _write_wav(AUDIO_DIR / "sfx_master.wav", sfx_buf)

    _write_ass_subtitles(scenes_meta, PROJ_DIR / "subtitles.ass")

    timeline = {
        "fps": FPS,
        "total_duration_sec": round(total_sec, 4),
        "total_frames": sum(s["frames"] for s in scenes_meta),
        "word_count": sum(len(s["text"].split()) for s in scenes_meta),
        "scenes": scenes_meta,
    }
    (PROJ_DIR / "timeline.json").write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    return timeline


if __name__ == "__main__":
    tl = asyncio.run(build_all_audio())
    print(json.dumps({k: v for k, v in tl.items() if k != "scenes"}, indent=2))
    for s in tl["scenes"]:
        print(f"  {s['scene_id']}: {s['start_sec']:.2f}s -> {s['start_sec'] + s['duration_sec']:.2f}s ({s['frames']}f, {s['duration_sec']:.2f}s)")
