"""Generate scene-synced orchestral fantasy score (bgm_master.wav) and multi-layer Foley SFX (sfx_master.wav) for THE CHOSEN SWORDSMAN."""

from __future__ import annotations

import json
import math
import random
import struct
import wave
from pathlib import Path
from typing import Any

SR = 44100
PROJ_DIR = Path(__file__).resolve().parent
AUDIO_DIR = PROJ_DIR / "audio"


def _clamp16(x: float) -> int:
    v = int(max(-0.98, min(0.98, x)) * 32767.0)
    return v


def _write_wav(path: Path, buf: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Soft limiter tanh for warmth and zero digital clipping
    pcm = struct.pack(f"<{len(buf)}h", *(_clamp16(math.tanh(s)) for s in buf))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm)


def _add_pad_chord(
    buf: list[float],
    start_s: float,
    dur_s: float,
    freqs: tuple[float, ...],
    amp: float = 0.14,
    shimmer: float = 0.0,
) -> None:
    """Warm orchestral string & horn swell with slow attack/release."""
    i0 = max(0, int(start_s * SR))
    i1 = min(len(buf), int((start_s + dur_s) * SR))
    n = i1 - i0
    if n <= 0:
        return
    atk = max(1, int(min(1.4, dur_s * 0.28) * SR))
    rel = max(1, int(min(1.6, dur_s * 0.32) * SR))
    for k in range(n):
        t = k / SR
        env = 1.0
        if k < atk:
            env = math.sin((k / atk) * (math.pi * 0.5))
        elif k > n - rel:
            env = math.sin(((n - k) / rel) * (math.pi * 0.5))
        s = 0.0
        for idx, f in enumerate(freqs):
            # Subtle detuned ensemble warmth + 2nd & 3rd warm harmonics
            vib = 1.0 + 0.0022 * math.sin(2.0 * math.pi * (4.2 + idx * 0.3) * t)
            ph = 2.0 * math.pi * f * vib * t
            s += (0.62 * math.sin(ph) + 0.26 * math.sin(2.0 * ph) + 0.12 * math.sin(3.0 * ph))
            if shimmer > 0.0:
                s += shimmer * 0.18 * math.sin(4.0 * ph)
        buf[i0 + k] += (s / max(1, len(freqs))) * amp * env


def _add_drum_hit(buf: list[float], t_s: float, f0: float = 95.0, f1: float = 40.0, dur_s: float = 0.55, amp: float = 0.32) -> None:
    i0 = max(0, int(t_s * SR))
    i1 = min(len(buf), int((t_s + dur_s) * SR))
    n = i1 - i0
    if n <= 0:
        return
    phase = 0.0
    for k in range(n):
        u = k / n
        freq = f1 + (f0 - f1) * math.exp(-7.5 * u)
        phase += 2.0 * math.pi * freq / SR
        atk = min(1.0, k / (0.008 * SR))
        env = atk * math.exp(-4.8 * u)
        buf[i0 + k] += math.sin(phase) * env * amp


def _add_harp_note(buf: list[float], t_s: float, freq: float, dur_s: float = 1.8, amp: float = 0.12) -> None:
    i0 = max(0, int(t_s * SR))
    i1 = min(len(buf), int((t_s + dur_s) * SR))
    n = i1 - i0
    if n <= 0:
        return
    for k in range(n):
        t = k / SR
        u = k / n
        env = min(1.0, k / (0.012 * SR)) * math.exp(-3.4 * u)
        s = 0.72 * math.sin(2.0 * math.pi * freq * t) + 0.28 * math.sin(4.0 * math.pi * freq * t)
        buf[i0 + k] += s * env * amp


def _add_noise_band(
    buf: list[float],
    start_s: float,
    dur_s: float,
    amp: float = 0.08,
    smooth_alpha: float = 0.08,
    seed: int = 7,
    swell: bool = True,
) -> None:
    """Filtered wind / water / crackle / dust bed."""
    rng = random.Random(seed)
    i0 = max(0, int(start_s * SR))
    i1 = min(len(buf), int((start_s + dur_s) * SR))
    n = i1 - i0
    if n <= 0:
        return
    lp = 0.0
    atk = max(1, int(min(0.8, dur_s * 0.2) * SR))
    rel = max(1, int(min(1.0, dur_s * 0.2) * SR))
    for k in range(n):
        white = rng.uniform(-1.0, 1.0)
        lp = lp + smooth_alpha * (white - lp)
        env = 1.0
        if k < atk:
            env = k / atk
        elif k > n - rel:
            env = (n - k) / rel
        if swell:
            env *= 0.65 + 0.35 * math.sin(2.0 * math.pi * (k / SR) * 0.22)
        buf[i0 + k] += lp * amp * env


def _add_stone_crack_and_burst(buf: list[float], t_s: float) -> None:
    """Massive rock fracture crack followed by booming golden-blue energy eruption."""
    rng = random.Random(42)
    # Sharp fracture crackle transients
    for offset in (0.0, 0.14, 0.31):
        i0 = max(0, int((t_s + offset) * SR))
        n = min(len(buf) - i0, int(0.18 * SR))
        for k in range(n):
            env = math.exp(-22.0 * (k / SR))
            buf[i0 + k] += rng.uniform(-1.0, 1.0) * 0.55 * env
        _add_drum_hit(buf, t_s + offset, 120.0, 32.0, 0.45, 0.38)
    # Sub-bass eruption + celestial chord shimmer
    _add_drum_hit(buf, t_s + 0.48, 82.0, 26.0, 2.2, 0.65)
    _add_noise_band(buf, t_s + 0.45, 2.8, amp=0.22, smooth_alpha=0.14, seed=99, swell=False)
    _add_pad_chord(buf, t_s + 0.48, 4.2, (130.81, 196.0, 261.63, 392.0, 523.25), amp=0.24, shimmer=0.8)


def _add_armor_snap(buf: list[float], t_s: float, pitch_scale: float = 1.0) -> None:
    """Crisp stone-and-gold armor lock impact + metallic ring."""
    _add_drum_hit(buf, t_s, 145.0 * pitch_scale, 46.0, 0.28, 0.34)
    _add_harp_note(buf, t_s, 440.0 * pitch_scale, 0.45, 0.12)
    _add_harp_note(buf, t_s, 880.0 * pitch_scale, 0.35, 0.07)


def _add_fire_crackles(buf: list[float], start_s: float, dur_s: float, seed: int = 11) -> None:
    rng = random.Random(seed)
    t = start_s + 0.15
    while t < start_s + dur_s - 0.15:
        i0 = int(t * SR)
        n = min(len(buf) - i0, int(0.025 * SR))
        amp = rng.uniform(0.04, 0.11)
        for k in range(n):
            buf[i0 + k] += rng.uniform(-1.0, 1.0) * amp * math.exp(-140.0 * (k / SR))
        t += rng.uniform(0.06, 0.28)


def build_orchestra_and_foley(timeline: dict[str, Any]) -> dict[str, str]:
    total = float(timeline["total_duration_sec"])
    n_samples = int(math.ceil(total * SR))
    bgm = [0.0] * n_samples
    sfx = [0.0] * n_samples

    scenes = {sc["scene"]: sc for sc in timeline["scenes"]}
    beats_by_id = {b["id"]: b for sc in timeline["scenes"] for b in sc["beats"]}

    # ── SCENE 1: Prehistoric Sunrise Wonder (0:00 - ~0:30)
    s1 = scenes[1]
    t, d = s1["start_sec"], s1["duration"]
    chords_1 = [
        (130.81, 196.00, 233.08, 311.13),  # Cm7 warm
        (103.83, 155.56, 207.65, 311.13),  # Abmaj
        (116.54, 174.61, 233.08, 293.66),  # Bbmaj
        (98.00, 146.83, 196.00, 293.66),   # Gsus
    ]
    seg = d / 4.0
    for idx, ch in enumerate(chords_1):
        _add_pad_chord(bgm, t + idx * seg, seg + 0.6, ch, amp=0.22)
        _add_drum_hit(bgm, t + idx * seg, 72.0, 38.0, 0.8, 0.18)
    _add_noise_band(sfx, t, d, amp=0.04, smooth_alpha=0.05, seed=101)

    # ── SCENE 2: Village Servant Struggle (0:30 - 1:00)
    s2 = scenes[2]
    t, d = s2["start_sec"], s2["duration"]
    for idx in range(6):
        ch = (110.0, 164.81, 220.0) if idx % 2 == 0 else (98.0, 146.83, 196.0)
        _add_pad_chord(bgm, t + idx * (d / 6.0), (d / 6.0) + 0.4, ch, amp=0.18)
    for step in range(int(d / 1.5)):
        _add_drum_hit(bgm, t + step * 1.5, 68.0, 36.0, 0.55, 0.16)
    _add_fire_crackles(sfx, t, d, seed=202)
    _add_drum_hit(sfx, beats_by_id["s2_02"]["start_sec"] - 0.4, 90.0, 42.0, 0.35, 0.22)  # Heavy basket thud

    # ── SCENE 3: Night Campfire & Legend of Chosen Sword (1:00 - 1:40)
    s3 = scenes[3]
    t, d = s3["start_sec"], s3["duration"]
    _add_fire_crackles(sfx, t, d, seed=303)
    _add_pad_chord(bgm, t, d * 0.45, (110.0, 130.81, 164.81, 220.0), amp=0.17)
    # Mystical harp arpeggio during flashback lines s3_03 - s3_04
    fb_t = beats_by_id["s3_03"]["start_sec"]
    for idx, freq in enumerate((261.63, 311.13, 392.0, 523.25, 622.25, 783.99, 523.25, 392.0)):
        _add_harp_note(bgm, fb_t + idx * 0.42, freq, 2.0, 0.15)
    # Darius stands up fiercely s3_05
    _add_pad_chord(bgm, beats_by_id["s3_05"]["start_sec"] - 0.3, s3["end_sec"] - beats_by_id["s3_05"]["start_sec"] + 0.3,
                   (98.0, 146.83, 196.0, 293.66), amp=0.22)
    _add_drum_hit(bgm, beats_by_id["s3_05"]["start_sec"] - 0.2, 105.0, 34.0, 0.9, 0.35)

    # ── SCENE 4: Mount Veyron Journey (1:40 - 2:20)
    s4 = scenes[4]
    t, d = s4["start_sec"], s4["duration"]
    # Driving heroic adventure rhythm for first 75%, quieting for summit discovery
    adv_dur = d * 0.76
    beat_step = 0.75
    k = 0.0
    while k < adv_dur:
        _add_drum_hit(bgm, t + k, 88.0, 40.0, 0.4, 0.20 if (int(k / beat_step) % 2 == 0) else 0.12)
        k += beat_step
    _add_pad_chord(bgm, t, adv_dur * 0.5, (130.81, 196.0, 261.63, 311.13), amp=0.20)
    _add_pad_chord(bgm, t + adv_dur * 0.5, adv_dur * 0.5, (146.83, 220.0, 293.66, 349.23), amp=0.21)
    # Quieter sacred summit chord
    _add_pad_chord(bgm, t + adv_dur, d - adv_dur + 0.5, (130.81, 196.0, 329.63, 392.0), amp=0.14, shimmer=0.5)
    # River crossing SFX (first half) + falling rocks + wind
    _add_noise_band(sfx, t + 5.0, 9.0, amp=0.10, smooth_alpha=0.16, seed=404)
    _add_noise_band(sfx, t + 14.0, d - 14.0, amp=0.07, smooth_alpha=0.04, seed=405)
    for rk in (16.5, 17.2, 20.4, 21.1):
        _add_drum_hit(sfx, t + rk, 115.0, 48.0, 0.25, 0.18)

    # ── SCENE 5: Darius Fails & Kicks Stone (2:20 - 2:55)
    s5 = scenes[5]
    t, d = s5["start_sec"], s5["duration"]
    _add_pad_chord(bgm, t, d * 0.65, (110.0, 164.81, 207.65, 261.63), amp=0.20)
    _add_noise_band(sfx, t, d, amp=0.06, smooth_alpha=0.04, seed=505)
    # Darius kicks rock right before s5_04
    kick_t = beats_by_id["s5_04"]["start_sec"] - 0.55
    _add_drum_hit(sfx, kick_t, 130.0, 32.0, 0.65, 0.48)
    _add_pad_chord(bgm, beats_by_id["s5_05"]["start_sec"], s5["end_sec"] - beats_by_id["s5_05"]["start_sec"],
                   (82.41, 123.47, 164.81), amp=0.14)

    # ── SCENE 6: The Sword Chooses Alex & MASSIVE BURST (2:55 - 3:30)
    s6 = scenes[6]
    t, d = s6["start_sec"], s6["duration"]
    # Wind intensifies
    _add_noise_band(sfx, t, d, amp=0.11, smooth_alpha=0.055, seed=606)
    # Soft sword reaction chimes at s6_02
    _add_harp_note(sfx, beats_by_id["s6_02"]["start_sec"] - 0.5, 587.33, 2.2, 0.16)
    _add_harp_note(sfx, beats_by_id["s6_02"]["start_sec"] - 0.2, 880.0, 2.2, 0.12)
    # Mountain tremble at s6_03
    _add_drum_hit(sfx, beats_by_id["s6_03"]["start_sec"] - 0.5, 65.0, 25.0, 1.8, 0.42)
    # Rising tension chord
    _add_pad_chord(bgm, t, d * 0.68, (116.54, 174.61, 233.08, 349.23), amp=0.20, shimmer=0.4)
    # Sword cracks & erupts ~3.2s after s6_06 starts
    erupt_t = beats_by_id["s6_06"]["end_sec"] + 2.8
    _add_stone_crack_and_burst(sfx, erupt_t)
    _add_pad_chord(bgm, erupt_t + 0.3, s6["end_sec"] - erupt_t, (130.81, 196.0, 261.63, 392.0, 523.25), amp=0.28, shimmer=1.0)

    # ── SCENE 7: 7-Stage Armor Transformation (3:30 - 3:55)
    s7 = scenes[7]
    t, d = s7["start_sec"], s7["duration"]
    # Soaring heroic brass/choir victory theme
    _add_pad_chord(bgm, t, d * 0.5, (146.83, 220.0, 293.66, 440.0), amp=0.26, shimmer=0.8)
    _add_pad_chord(bgm, t + d * 0.5, d * 0.5 + 0.5, (164.81, 246.94, 329.63, 493.88), amp=0.28, shimmer=0.9)
    # 7 crisp armor attachment snaps spaced across first 13.5 seconds!
    for idx in range(7):
        snap_t = t + 1.2 + idx * 1.85
        _add_armor_snap(sfx, snap_t, pitch_scale=0.88 + idx * 0.06)
    # Firm hero landing thud right before narration
    _add_drum_hit(sfx, t + 14.2, 95.0, 30.0, 0.75, 0.46)

    # ── SCENE 8: The Cliffhanger (3:55 - 4:08)
    s8 = scenes[8]
    t, d = s8["start_sec"], s8["duration"]
    # Golden sky blast at +1.4s
    _add_drum_hit(sfx, t + 1.4, 90.0, 24.0, 2.0, 0.58)
    _add_pad_chord(sfx, t + 1.4, 3.0, (196.0, 293.66, 587.33), amp=0.18, shimmer=0.9)
    # Deep unresolved cliffhanger brass + final timpani boom on title card
    card_t = beats_by_id["s8_01"]["end_sec"] + 3.0
    _add_drum_hit(bgm, card_t, 76.0, 24.0, 3.0, 0.60)
    _add_pad_chord(bgm, card_t, max(1.0, s8["end_sec"] - card_t), (87.31, 130.81, 174.61, 261.63), amp=0.24)

    bgm_path = AUDIO_DIR / "bgm_master.wav"
    sfx_path = AUDIO_DIR / "sfx_master.wav"
    _write_wav(bgm_path, bgm)
    _write_wav(sfx_path, sfx)
    return {"bgm_master": str(bgm_path), "sfx_master": str(sfx_path)}


if __name__ == "__main__":
    tl = json.loads((PROJ_DIR / "timeline.json").read_text(encoding="utf-8"))
    res = build_orchestra_and_foley(tl)
    print(json.dumps(res, indent=2))
