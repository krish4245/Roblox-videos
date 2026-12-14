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
    "DVD",
    "BRAINWASHES",
    "BRAINWASHED",
    "SYMBOLS",
    "EVERYTHING",
    "EYES",
    "INTACT",
    "HAMMER",
    "SMASHES",
    "PIECES",
    "NORMAL",
    "SAVED",
    "FAKE",
    "BLACK",
    "INVISIBLE",
    "SUPERPOWER",
    "MIDNIGHT",
    "SCHOOL",
    "EXAM",
    "PIZZA",
    "BREAKING",
    "NEWS",
    "ROBBED",
    "BANKS",
    "FLOATING",
    "MONEY",
    "KNOCKED",
    "WINDOW",
    "FIVE",
    "WORDS",
    "KNOW",
    "CONTINUED",
    "LIBRARY",
    "THREE",
    "FLOORS",
    "FOURTH",
    "FLOOR",
    "FOUR",
    "COUNT",
    "EVERY",
    "STEP",
    "STEPS",
    "32",
    "FOLLOWING",
    "2",
    "3",
    "217",
    "29",
    "30",
    "31",
    "LIGHTS",
    "DISAPPEARING",
    "SCREAMED",
    "EXIT",
    "POLICE",
    "STILL",
    "INSIDE",
    "COUNTING",
    "FOOTSTEPS",
    "SOMEONE",
    "SOMETHING",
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
            color = "&H003838FF&" if clean in ("DIE", "ZERO", "DEAD", "WEAK", "FOLLOWING", "FOUR", "DISAPPEARING", "COUNTING", "FOOTSTEPS", "SOMEONE", "SOMETHING", "EXIT") else "&H0026D9FF&"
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
    words_per_chunk: int = 2,
    center_reference_style: bool = False,
) -> Path:
    """Write popping 1-3 word Roblox-style ASS subtitles + top hook title."""
    scale = width / 1080.0
    font_size = max(24, int(round((76 if center_reference_style else 68) * scale)))
    title_size = max(18, int(round(46 * scale)))
    outline = max(2, int(round((7 if center_reference_style else 5) * scale)))
    shadow = max(1, int(round((4 if center_reference_style else 3) * scale)))
    margin_v = max(85, int(round((540 if center_reference_style else 290) * scale)))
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
        chunks = _chunk_words(shot.narration_text, words_per_chunk=words_per_chunk)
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


def generate_subscribe_badge(out_png_path: Path, video_width: int = 1080) -> Path:
    """Render a crisp YouTube-style rounded Subscribe pill CTA badge with Pillow."""
    from PIL import Image, ImageDraw, ImageFont

    scale = max(0.4, video_width / 1080.0)
    w = max(260, int(round(780 * scale)))
    h = max(46, int(round(108 * scale)))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer dark translucent pill + bright border
    pad = max(2, int(round(4 * scale)))
    rad = h // 2
    draw.rounded_rectangle((pad, pad, w - pad, h - pad), radius=rad, fill=(14, 16, 24, 224), outline=(255, 255, 255, 95), width=max(1, int(round(3 * scale))))

    # Left YouTube red SUBSCRIBE pill button
    red_w = int(round(w * 0.41))
    in_pad = pad + max(4, int(round(8 * scale)))
    draw.rounded_rectangle((in_pad, in_pad, red_w, h - in_pad), radius=(h - 2 * in_pad) // 2, fill=(235, 28, 36, 255))

    def _font(sz: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        for fp in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arial.ttf"):
            try:
                return ImageFont.truetype(fp, sz)
            except OSError:
                continue
        return ImageFont.load_default()

    f_btn = _font(max(13, int(round(34 * scale))))
    f_sub = _font(max(11, int(round(27 * scale))))

    # Play triangle + SUBSCRIBE
    btn_txt = "SUBSCRIBE"
    bb = draw.textbbox((0, 0), btn_txt, font=f_btn)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tri_r = max(5, int(round(11 * scale)))
    total_btn_w = tri_r * 2 + int(round(12 * scale)) + tw
    bx0 = in_pad + max(6, (red_w - in_pad - total_btn_w) // 2)
    cy = h // 2
    draw.polygon([(bx0, cy - tri_r), (bx0, cy + tri_r), (bx0 + int(tri_r * 1.6), cy)], fill=(255, 255, 255, 255))
    draw.text((bx0 + int(tri_r * 2.1), cy - th // 2 - int(round(4 * scale))), btn_txt, font=f_btn, fill=(255, 255, 255, 255))

    # Right CTA text
    cta_txt = "MORE STORIES DAILY!"
    cb = draw.textbbox((0, 0), cta_txt, font=f_sub)
    cw, ch = cb[2] - cb[0], cb[3] - cb[1]
    rx = red_w + max(8, (w - in_pad - red_w - cw) // 2)
    draw.text((rx, cy - ch // 2 - int(round(3 * scale))), cta_txt, font=f_sub, fill=(255, 224, 90, 255))

    out_png_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png_path, format="PNG")
    return out_png_path
