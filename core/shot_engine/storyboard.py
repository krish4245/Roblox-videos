"""Generates labeled storyboard contact sheets from shot lists and rendered frames."""

from __future__ import annotations

import math
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.shot_engine.models import Shot, ShotList


_BEAT_COLORS = {
    "RULE": (42, 92, 185),
    "NORMAL_LIFE": (46, 148, 96),
    "PERSONAL_STAKES": (210, 120, 32),
    "PRICE": (178, 48, 52),
    "DARK_SECRET": (74, 48, 126),
    "LOOPHOLE": (26, 148, 168),
    "SAVE": (205, 162, 34),
}


def _draw_placeholder_cell(shot: Shot, cell_w: int, cell_h: int) -> Image.Image:
    color = _BEAT_COLORS.get(shot.beat, (55, 65, 85))
    img = Image.new("RGB", (cell_w, cell_h), (24, 28, 36))
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, cell_w, 42], fill=color)
    font = ImageFont.load_default()
    draw.text((8, 6), f"SHOT {shot.shot_number:02d} | {shot.beat}", fill=(255, 255, 255), font=font)
    draw.text((8, 22), f"{shot.environment} | {shot.camera_angle}", fill=(235, 240, 248), font=font)

    y = 54
    meta_lines = [
        f"Chars: {', '.join(shot.characters)}",
        f"Move: {shot.camera_movement} ({shot.duration_sec:.1f}s)",
        f"Props: {', '.join(shot.props[:3])}",
        "",
    ]
    for line in meta_lines:
        draw.text((8, y), line[:36], fill=(190, 210, 235), font=font)
        y += 16

    for wrapped in textwrap.wrap(shot.visual_description, width=32)[:6]:
        draw.text((8, y), wrapped, fill=(240, 240, 240), font=font)
        y += 15

    y = max(y + 8, cell_h - 90)
    draw.rectangle([4, y - 4, cell_w - 4, cell_h - 4], fill=(16, 18, 24), outline=color)
    for wrapped in textwrap.wrap(f'"{shot.narration_text}"', width=31)[:4]:
        draw.text((8, y), wrapped, fill=(255, 232, 150), font=font)
        y += 15
    return img


def generate_storyboard_contact_sheet(
    shot_list: ShotList,
    output_path: Path,
    rendered_frames_dir: Path | None = None,
    columns: int = 5,
    cell_w: int = 240,
    cell_h: int = 427,
) -> Path:
    """Create a grid contact sheet PNG showing all 60-90 shots in order."""
    shots = shot_list.shots
    if not shots:
        raise ValueError("Cannot build storyboard for empty shot list.")

    cols = max(1, columns)
    rows = math.ceil(len(shots) / cols)
    header_h = 56
    pad = 10
    sheet_w = cols * (cell_w + pad) + pad
    sheet_h = header_h + rows * (cell_h + pad) + pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (14, 16, 22))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text(
        (pad, 14),
        f"STORYBOARD: {shot_list.story_title} | Shots: {shot_list.total_shots} | Duration: {shot_list.total_duration_sec:.1f}s",
        fill=(255, 255, 255),
        font=font,
    )

    for idx, shot in enumerate(shots):
        r = idx // cols
        c = idx % cols
        x = pad + c * (cell_w + pad)
        y = header_h + pad + r * (cell_h + pad)

        frame_file = (
            rendered_frames_dir / f"shot_{shot.shot_number:03d}.png"
            if rendered_frames_dir is not None
            else None
        )
        if frame_file is not None and frame_file.is_file():
            with Image.open(frame_file) as raw_img:
                cell = raw_img.convert("RGB").resize((cell_w, cell_h), Image.Resampling.BILINEAR)
            cell_draw = ImageDraw.Draw(cell)
            badge_col = _BEAT_COLORS.get(shot.beat, (45, 55, 75))
            cell_draw.rectangle([0, 0, cell_w, 28], fill=badge_col)
            cell_draw.text(
                (6, 7),
                f"#{shot.shot_number:02d} {shot.beat} ({shot.duration_sec:.1f}s)",
                fill=(255, 255, 255),
                font=font,
            )
        else:
            cell = _draw_placeholder_cell(shot, cell_w, cell_h)

        sheet.paste(cell, (x, y))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output_path, format="PNG", optimize=True)
    return output_path
