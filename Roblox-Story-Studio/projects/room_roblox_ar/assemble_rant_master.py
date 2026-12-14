"""Assemble the narrated 'In This Town' Roblox Rant version over the AR Roblox Room video.

- Trims & paces Fish Audio ('roblox rant') voice lines cleanly to each pointing beat window
- Mixes 'custom_theme_bgm.wav' (sidechain-ducked under voice) + synced AR SFX -> -14 LUFS master
- Burns popping 2-word Roblox-style ASS captions synced to each line's fitted duration
- Outputs 1080x1920 MP4 cleanly ready for QC.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PROJ_DIR.parents[1] / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
SFX_DIR = ASSETS_DIR / "sound_effects"

VISUAL_SRC = PROJ_DIR / "Room_Roblox_AR_Visuals_Only_1080x1920.mp4"
SCRIPT_JSON = PROJ_DIR / "rant_story_script.json"
RANT_AUDIO_DIR = PROJ_DIR / "rant_audio"
ASS_PATH = PROJ_DIR / "rant_captions.ass"
NAR_WAV = PROJ_DIR / "_temp_rant_narration.wav"
MIX_WAV = PROJ_DIR / "_temp_rant_master_audio.wav"
FINAL_MP4 = PROJ_DIR / "Room_Roblox_AR_Short_1080x1920.mp4"

FPS = 30
TOTAL_DUR = 27.633

# Same beat table from compose_and_master.py so every lock/snap SFX stays frame-exact
BEATS = [
    ("sofa", 44, 65),
    ("coffee_table", 176, 195),
    ("diwan", 310, 330),
    ("armchair", 424, 445),
    ("curtains", 538, 558),
    ("room_shell", 646, 672),
    ("chair", 763, 784),
]

STRESS_WORDS = {
    "TOWN", "POINTING", "POINTED", "ROBLOX", "SOFA", "LOCKED", "PLASTIC", "BRICKS", "FOREVER",
    "ONE", "COFFEE", "TABLE", "WOODEN", "STUDS", "ZERO", "REFUNDS",
    "DIWAN", "BAM", "SIXTY", "BOXY", "CUSHIONS", "SECOND",
    "BACKPACK", "ARMCHAIR", "RUN", "LATE", "SWALLOWED",
    "CURTAINS", "ESCAPE", "HELP", "NIGHT", "MOON", "SQUARE",
    "WALL", "RESET", "NOPE", "SHOCKWAVE", "REWROTE", "WHOLE", "APARTMENT",
    "GAMING", "CHAIR", "LEFT", "SERVER", "PART", "TWO",
}


def ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def highlight_chunk(chunk: str, is_climax: bool = False) -> str:
    styled: list[str] = []
    for tok in chunk.split():
        clean = re.sub(r"[^A-Z0-9]", "", tok.upper())
        if clean in STRESS_WORDS:
            color = "&H003838FF&" if clean in ("NOPE", "LATE", "ZERO", "SWALLOWED") else "&H0026D9FF&"
            styled.append(r"{\c" + color + r"}" + tok.upper() + r"{\c&H00FFFFFF&}")
        elif is_climax:
            styled.append(r"{\c&H0026D9FF&}" + tok.upper() + r"{\c&H00FFFFFF&}")
        else:
            styled.append(tok.upper())
    return r"{\fscx82\fscy82\t(0,75,\fscx100\fscy100)}" + " ".join(styled)


def prepare_lines_and_captions(lines: list[dict]) -> list[dict]:
    placed: list[dict] = []
    for item in lines:
        raw_mp3 = RANT_AUDIO_DIR / f"raw_line_{item['id']:02d}.mp3"
        if not raw_mp3.is_file():
            raise FileNotFoundError(f"Missing synthesized Fish Audio file: {raw_mp3}")

        trim_wav = RANT_AUDIO_DIR / f"trim_line_{item['id']:02d}.wav"
        # Trim leading/trailing silence conservatively so voice hits right on cue
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3),
                "-af", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05,areverse",
                "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(trim_wav),
            ],
            check=True,
        )
        raw_dur = ffprobe_dur(trim_wav)
        avail = item["window_end"] - item["window_start"] - 0.08
        # Slight speed polish (at least 1.04x snappy Shorts energy, faster only if needed to fit clean window)
        tempo = max(1.04, min(1.55, raw_dur / max(0.5, avail))) if raw_dur > avail else 1.04

        tuned_wav = RANT_AUDIO_DIR / f"tuned_line_{item['id']:02d}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(trim_wav),
                "-af", f"atempo={tempo:.4f},acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120",
                "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(tuned_wav),
            ],
            check=True,
        )
        final_dur = ffprobe_dur(tuned_wav)
        t0 = item["window_start"]
        t1 = min(TOTAL_DUR - 0.03, t0 + final_dur)
        w_cnt = len(item["text"].split())
        wps = w_cnt / max(0.1, final_dur)
        print(
            f"Line {item['id']} ({item['target_object']}): raw={raw_dur:.2f}s tempo={tempo:.2f}x -> {t0:.2f}s..{t1:.2f}s ({final_dur:.2f}s, {wps:.1f} wps)",
            flush=True,
        )
        placed.append({**item, "wav": tuned_wav, "t0": t0, "t1": t1, "dur": t1 - t0})
    return placed


def build_narration_track(placed: list[dict]) -> None:
    inputs = ["-y", "-f", "lavfi", "-t", f"{TOTAL_DUR:.3f}", "-i", "anullsrc=r=44100:cl=mono"]
    filters: list[str] = ["[0:a]aresample=44100[base]"]
    labels = ["[base]"]
    for idx, p in enumerate(placed, start=1):
        inputs.extend(["-i", str(p["wav"])])
        delay_ms = max(0, int(round(p["t0"] * 1000.0)))
        lbl = f"[v{idx}]"
        filters.append(f"[{idx}:a]aresample=44100,adelay={delay_ms}|{delay_ms}{lbl}")
        labels.append(lbl)
    fc = ";".join(filters) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0[outv]"
    subprocess.run(
        ["ffmpeg", *inputs, "-filter_complex", fc, "-map", "[outv]", "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(NAR_WAV)],
        check=True,
    )


def build_ass(placed: list[dict]) -> None:
    # Lower-third crisp bold style, cleanly below pointing fingers & top HUD badges
    header = """[Script Info]
Title: In This Town Roblox AR Rant
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,72,&H00FFFFFF,&H0026D9FF,&H00000000,&HB0000000,-1,0,0,0,100,100,0,0,1,6,3,2,72,72,225,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    for p in placed:
        words = p["text"].split()
        chunks = [" ".join(words[i : i + 2]) for i in range(0, len(words), 2)]
        # Weight timing by character length so shorter chunks ("Part two?") don't drag
        weights = [max(3, len(c.replace(" ", ""))) for c in chunks]
        total_w = float(sum(weights))
        cur_t = p["t0"]
        is_climax = p["target_object"] in ("room_shell", "chair")
        for c, w in zip(chunks, weights):
            seg_d = p["dur"] * (w / total_w)
            next_t = cur_t + seg_d
            safe = c.replace("{", "(").replace("}", ")")
            events.append(
                f"Dialogue: 0,{fmt_ass_time(cur_t)},{fmt_ass_time(next_t)},Default,,0,0,0,,{highlight_chunk(safe, is_climax=is_climax and 'PART TWO' in safe.upper())}"
            )
            cur_t = next_t

    ASS_PATH.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    print(f"Wrote {len(events)} synced caption events -> {ASS_PATH.name}", flush=True)


def build_master_audio() -> None:
    bgm = MUSIC_DIR / "custom_theme_bgm.wav"
    if not bgm.is_file():
        raise FileNotFoundError(f"Missing studio custom BGM: {bgm}")

    inputs = ["-y", "-i", str(NAR_WAV), "-i", str(bgm)]
    filter_parts = [
        "[0:a]aresample=44100,aformat=channel_layouts=mono,volume=1.35[nar]",
        # Custom studio BGM background ducked cleanly beneath narration so both shine!
        f"[1:a]aloop=loop=-1:size=2e9,atrim=0:{TOTAL_DUR:.3f},asetpts=PTS-STARTPTS,aresample=44100,aformat=channel_layouts=mono,volume=0.28[bgm_raw]",
        "[bgm_raw][nar]sidechaincompress=threshold=0.05:ratio=2.4:attack=25:release=320[bgm_duck]",
    ]
    idx = 2
    mix_labels = ["[nar]", "[bgm_duck]"]

    def add_sfx(wav_path: Path, delay_ms: int, vol: float, dur: float | None = None, pitch: float = 1.0) -> None:
        nonlocal idx
        if not wav_path.is_file():
            return
        inputs.extend(["-i", str(wav_path)])
        trim = f"atrim=0:{dur:.3f}," if dur is not None else ""
        aset = f"aresample=44100,asetrate=44100*{pitch:.3f},aresample=44100," if abs(pitch - 1.0) > 0.01 else "aresample=44100,"
        lbl = f"[s{idx}]"
        filter_parts.append(f"[{idx}:a]{trim}{aset}aformat=channel_layouts=mono,adelay={max(0, delay_ms)}|{max(0, delay_ms)},volume={vol:.2f}{lbl}")
        mix_labels.append(lbl)
        idx += 1

    for b_i, (name, scan_s, snap) in enumerate(BEATS):
        scan_ms = int((scan_s - 1) * 1000.0 / FPS)
        snap_ms = int((snap - 1) * 1000.0 / FPS)
        add_sfx(SFX_DIR / "soft_chime.wav", scan_ms, vol=0.28, dur=0.28, pitch=0.95 + b_i * 0.06)
        add_sfx(SFX_DIR / "alarm_beep.wav", max(0, snap_ms - 180), vol=0.14, dur=0.13, pitch=1.15 + b_i * 0.05)
        add_sfx(SFX_DIR / "whoosh.wav", max(0, snap_ms - 110), vol=0.35, dur=0.32)
        if name == "room_shell":
            add_sfx(SFX_DIR / "suspense_riser.wav", max(0, scan_ms), vol=0.30, dur=0.85)
            add_sfx(SFX_DIR / "impact_boom.wav", snap_ms, vol=0.72, dur=1.20)
            add_sfx(SFX_DIR / "tv_static.wav", snap_ms, vol=0.22, dur=0.35)
            add_sfx(SFX_DIR / "power_up_chime.wav", snap_ms + 80, vol=0.45, dur=1.10)
        elif name == "chair":
            add_sfx(SFX_DIR / "comedy_pop.wav", snap_ms, vol=0.52, dur=0.36)
            add_sfx(SFX_DIR / "victory_fanfare.wav", snap_ms + 60, vol=0.42, dur=1.50)
        else:
            add_sfx(SFX_DIR / "comedy_pop.wav", snap_ms, vol=0.50, dur=0.35, pitch=0.96 + b_i * 0.04)
            add_sfx(SFX_DIR / "sparkle_chime.wav", snap_ms + 40, vol=0.26, dur=0.50)

    fc = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,afade=t=out:st=26.6:d=1.0,loudnorm=I=-14.0:TP=-1.0:LRA=7.0[outa]"
    subprocess.run(
        ["ffmpeg", *inputs, "-filter_complex", fc, "-map", "[outa]", "-ar", "48000", "-ac", "2", str(MIX_WAV)],
        check=True,
    )
    print(f"Mixed narration + custom_theme_bgm.wav + SFX -> {MIX_WAV.name}", flush=True)


def render_final_video() -> None:
    if not VISUAL_SRC.is_file():
        raise FileNotFoundError(f"Missing AR visual video: {VISUAL_SRC}")
    # Escape colon/backslashes cleanly for ffmpeg ass filter on Windows
    ass_rel = "Roblox-Story-Studio/projects/room_roblox_ar/rant_captions.ass"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(VISUAL_SRC),
            "-i", str(MIX_WAV),
            "-vf", f"ass={ass_rel}",
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(FINAL_MP4),
        ],
        check=True,
    )
    print(f"FINAL NARRATED SHORT COMPLETE -> {FINAL_MP4}", flush=True)


def main() -> None:
    spec = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    placed = prepare_lines_and_captions(spec["lines"])
    build_narration_track(placed)
    build_ass(placed)
    build_master_audio()
    render_final_video()


if __name__ == "__main__":
    main()
