"""Viral Roblox-style popping 1-3 word ASS captions + persistent top title."""

from __future__ import annotations

import re
from pathlib import Path

from core.shot_engine.models import ShotList


_STRESS_WORDS = {
    "MILLION",
    "HEARTBEATS",
    "HEARTBEAT",
    "DIE",
    "DEAD",
    "ZERO",
    "SAVED",
    "HALF",
    "DANGEROUS",
    "TWICE",
    "WEAK",
    "BEGGED",
    "DISCOVERED",
    "HIDDEN",
    "LAW",
    "NEVER",
    "ONLY",
    "COIN",
    "VOICE",
    "LOOPHOLE",
    "EVERY",
    "MONSTER",
    "VANISH",
    "DISAPPEARED",
    "NOAH",
    "QUESTION",
    "TRUE",
    "FALSE",
    "SHADOWS",
    "GLITCHED",
    "FREE",
    "FOREVER",
    "SHADOW",
    "SHADOWS",
    "DETACH",
    "DETACHED",
    "TWENTY",
    "FOUR",
    "HOURS",
    "GREEDY",
    "REFUSED",
    "RECONNECT",
    "CHOICE",
    "ANYMORE",
    "TRANSPARENT",
    "DISAPPEARED",
    "BLACK",
    "SUNLIGHT",
    "BODY",
    "EXCEPT",
    "ALEX",
    "TOFFEE",
    "MAGICAL",
    "LUCKIEST",
    "ONE",
    "HOUR",
    "SIXTY",
    "MINUTES",
    "LOTTERY",
    "CRUSH",
    "INVINCIBLE",
    "POOL",
    "TRAFFIC",
    "CASINO",
    "TWO",
    "BILLBOARD",
    "CRUSHES",
    "TERRIFYING",
    "TRANSFERS",
    "LUCK",
    "LUCKY",
}


def _format_ass_time(seconds: float) -> str:
    sec = max(0.0, seconds)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _chunk_words(text: str, words_per_chunk: int = 2) -> list[str]:
    words = text.split()
    if not words:
        return []
    return [" ".join(words[i : i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)]


def _highlight_chunk(chunk: str, is_twist: bool = False) -> str:
    tokens = chunk.split()
    styled: list[str] = []
    for tok in tokens:
        clean = re.sub(r"[^A-Z0-9]", "", tok.upper())
        if clean in _STRESS_WORDS:
            color = "&H003838FF&" if clean in ("DIE", "ZERO", "DEAD", "WEAK") else "&H0026D9FF&"
            styled.append(r"{\c" + color + r"}" + tok.upper() + r"{\c&H00FFFFFF&}")
        elif is_twist and len(tokens) == 1:
            styled.append(r"{\c&H0026D9FF&}" + tok.upper() + r"{\c&H00FFFFFF&}")
        else:
            styled.append(tok.upper())
    # Pop-in scale 82% -> 100% over 75ms (3 frames at 30fps, matching town-story-engine)
    return r"{\fscx82\fscy82\t(0,75,\fscx100\fscy100)}" + " ".join(styled)


def generate_ass_captions(
    shot_list: ShotList,
    out_ass_path: Path,
    width: int = 1080,
    height: int = 1920,
    show_top_title: bool = True,
) -> Path:
    """Write popping 1-3 word Roblox-style ASS subtitles + top hook title."""
    scale = width / 1080.0
    font_size = max(24, int(round(68 * scale)))
    title_size = max(18, int(round(46 * scale)))
    outline = max(2, int(round(5 * scale)))
    shadow = max(1, int(round(3 * scale)))
    margin_v = max(85, int(round(290 * scale)))
    title_margin_v = max(70, int(round(210 * scale)))
    margin_lr = max(24, int(round(68 * scale)))

    header = f"""[Script Info]
Title: {shot_list.story_title}
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,{font_size},&H00FFFFFF,&H0000FFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},2,{margin_lr},{margin_lr},{margin_v},1
Style: TopTitle,Segoe UI Semibold,{title_size},&H00FFFFFF,&H0000FFFF,&H00000000,&H70000000,-1,0,0,0,100,100,-1,0,1,{max(2, outline - 1)},{shadow},8,{margin_lr},{margin_lr},{title_margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    if show_top_title and shot_list.total_duration_sec > 0:
        clean_title = shot_list.story_title.replace("{", "(").replace("}", ")")
        events.append(
            f"Dialogue: 1,0:00:00.00,{_format_ass_time(shot_list.total_duration_sec)},TopTitle,,0,0,0,,{clean_title}"
        )

    for shot in shot_list.shots:
        chunks = _chunk_words(shot.narration_text, words_per_chunk=2)
        if not chunks:
            continue
        chunk_dur = shot.duration_sec / len(chunks)
        is_twist = shot.beat in ("RULE", "LOOPHOLE", "SAVE")
        for idx, chunk in enumerate(chunks):
            t0 = shot.start_time_sec + idx * chunk_dur
            t1 = shot.start_time_sec + (idx + 1) * chunk_dur
            safe_chunk = chunk.replace("{", "(").replace("}", ")")
            events.append(
                f"Dialogue: 0,{_format_ass_time(t0)},{_format_ass_time(t1)},Default,,0,0,0,,{_highlight_chunk(safe_chunk, is_twist=is_twist)}"
            )

    out_ass_path.parent.mkdir(parents=True, exist_ok=True)
    out_ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_ass_path
