"""Generates high-resolution 4x4 cartoon Roblox face texture atlases for Blender UV swapping."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from PIL import Image, ImageDraw


# 4x4 Grid Layout (col, row) where row 0 is TOP of image.
# In Blender UV space (V=0 bottom, V=1 top), cell (col, row) maps to:
# offset_x = col * 0.25, offset_y = (3 - row) * 0.25
FACE_CELL_MAP: dict[str, tuple[int, int]] = {
    "smiling": (0, 0),
    "happy": (1, 0),
    "talk_mid": (2, 0),
    "talk_wide": (3, 0),
    "surprised": (0, 1),
    "scared": (1, 1),
    "angry": (2, 1),
    "suspicious": (3, 1),
    "sad": (0, 2),
    "crying": (1, 2),
    "confused": (2, 2),
    "blink": (3, 2),
    "happy_talk": (0, 3),
    "angry_talk": (1, 3),
    "scared_talk": (2, 3),
    "sad_talk": (3, 3),
}


def _to_rgb255(color: Sequence[float]) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(round(float(color[0]) * 255)))),
        max(0, min(255, int(round(float(color[1]) * 255)))),
        max(0, min(255, int(round(float(color[2]) * 255)))),
    )


def _draw_face_cell(
    draw: ImageDraw.ImageDraw,
    ox: int,
    oy: int,
    cell: int,
    skin_rgb: tuple[int, int, int],
    eye_rgb: tuple[int, int, int],
    hair_rgb: tuple[int, int, int],
    freckles: bool,
    state: str,
) -> None:
    """Draw a crisp cartoon Roblox-style face inside cell (ox, oy, cell)."""
    # Fill background with character skin tone
    draw.rectangle([ox, oy, ox + cell, oy + cell], fill=skin_rgb)

    s = cell / 256.0
    lx = ox + int(84 * s)
    rx = ox + int(172 * s)
    ey = oy + int(112 * s)

    # Soft cheek blush
    blush_col = (
        min(255, skin_rgb[0] + 15),
        max(0, skin_rgb[1] - 28),
        max(0, skin_rgb[2] - 28),
    )
    draw.ellipse([ox + int(42 * s), oy + int(136 * s), ox + int(78 * s), oy + int(156 * s)], fill=blush_col)
    draw.ellipse([ox + int(178 * s), oy + int(136 * s), ox + int(214 * s), oy + int(156 * s)], fill=blush_col)

    # Freckles
    if freckles:
        f_col = (145, 78, 52)
        for side_x in (ox + int(56 * s), ox + int(184 * s)):
            for dx, dy in ((0, 0), (10, 4), (4, 10)):
                px = side_x + int(dx * s)
                py = oy + int(138 * s) + int(dy * s)
                draw.ellipse([px, py, px + int(5 * s), py + int(5 * s)], fill=f_col)

    # Eyes
    if state == "blink":
        for cx in (lx, rx):
            draw.arc(
                [cx - int(22 * s), ey - int(8 * s), cx + int(22 * s), ey + int(14 * s)],
                start=15,
                end=165,
                fill=(28, 24, 24),
                width=max(4, int(6 * s)),
            )
    else:
        ew = int(23 * s)
        eh = int(28 * s)
        if state in ("surprised", "scared", "scared_talk"):
            ew = int(27 * s)
            eh = int(33 * s)
        elif state == "suspicious":
            eh = int(17 * s)

        for cx in (lx, rx):
            # Black outline + white sclera
            draw.ellipse([cx - ew - 3, ey - eh - 3, cx + ew + 3, ey + eh + 3], fill=(22, 22, 26))
            draw.ellipse([cx - ew, ey - eh, cx + ew, ey + eh], fill=(252, 252, 255))
            # Colored iris
            ir = int(14 * s)
            py_off = int(2 * s)
            draw.ellipse([cx - ir, ey - ir + py_off, cx + ir, ey + ir + py_off], fill=eye_rgb)
            # Dark pupil
            pr = int(7 * s)
            draw.ellipse([cx - pr, ey - pr + py_off, cx + pr, ey + pr + py_off], fill=(16, 18, 24))
            # Glossy white Roblox eye catchlight
            draw.ellipse([cx - int(9 * s), ey - int(11 * s), cx - int(1 * s), ey - int(3 * s)], fill=(255, 255, 255))
            draw.ellipse([cx + int(4 * s), ey + int(4 * s), cx + int(9 * s), ey + int(9 * s)], fill=(255, 255, 255))

        if state == "suspicious":
            for cx in (lx, rx):
                draw.rectangle([cx - ew - 4, ey - eh - 5, cx + ew + 4, ey - int(3 * s)], fill=skin_rgb)

    # Tears for crying
    if state in ("crying", "sad_talk"):
        tear_col = (95, 195, 255)
        for cx in (lx, rx):
            draw.rounded_rectangle(
                [cx - int(8 * s), ey + int(22 * s), cx + int(8 * s), ey + int(56 * s)],
                radius=int(6 * s),
                fill=tear_col,
            )

    # Eyebrows
    bw = max(4, int(7 * s))
    by = ey - int(42 * s)
    if state in ("angry", "angry_talk"):
        draw.line([lx - int(22 * s), by - int(6 * s), lx + int(20 * s), by + int(10 * s)], fill=hair_rgb, width=bw)
        draw.line([rx - int(20 * s), by + int(10 * s), rx + int(22 * s), by - int(6 * s)], fill=hair_rgb, width=bw)
    elif state in ("sad", "crying", "sad_talk", "scared", "scared_talk"):
        draw.line([lx - int(22 * s), by + int(10 * s), lx + int(18 * s), by - int(6 * s)], fill=hair_rgb, width=bw)
        draw.line([rx - int(18 * s), by - int(6 * s), rx + int(22 * s), by + int(10 * s)], fill=hair_rgb, width=bw)
    elif state == "confused":
        draw.line([lx - int(20 * s), by - int(10 * s), lx + int(18 * s), by - int(10 * s)], fill=hair_rgb, width=bw)
        draw.line([rx - int(18 * s), by + int(4 * s), rx + int(20 * s), by - int(4 * s)], fill=hair_rgb, width=bw)
    elif state in ("suspicious",):
        draw.line([lx - int(22 * s), by + int(6 * s), lx + int(20 * s), by + int(6 * s)], fill=hair_rgb, width=bw)
        draw.line([rx - int(20 * s), by - int(6 * s), rx + int(22 * s), by + int(4 * s)], fill=hair_rgb, width=bw)
    else:
        draw.arc([lx - int(22 * s), by - int(8 * s), lx + int(22 * s), by + int(14 * s)], 195, 345, fill=hair_rgb, width=bw)
        draw.arc([rx - int(22 * s), by - int(8 * s), rx + int(22 * s), by + int(14 * s)], 195, 345, fill=hair_rgb, width=bw)

    # Expressive Mouth
    mx = ox + int(128 * s)
    my = oy + int(182 * s)
    mw = max(4, int(6 * s))
    if state in ("smiling", "blink"):
        draw.arc([mx - int(32 * s), my - int(22 * s), mx + int(32 * s), my + int(18 * s)], 15, 165, fill=(24, 20, 20), width=mw)
    elif state in ("happy", "happy_talk"):
        draw.chord([mx - int(38 * s), my - int(18 * s), mx + int(38 * s), my + int(30 * s)], 0, 180, fill=(175, 42, 56), outline=(24, 20, 20), width=4)
        draw.chord([mx - int(30 * s), my - int(16 * s), mx + int(30 * s), my + int(4 * s)], 0, 180, fill=(255, 255, 255))
    elif state in ("talk_mid", "sad_talk"):
        draw.rounded_rectangle([mx - int(24 * s), my - int(10 * s), mx + int(24 * s), my + int(14 * s)], radius=int(10 * s), fill=(155, 36, 48), outline=(24, 20, 20), width=4)
        draw.rectangle([mx - int(16 * s), my - int(7 * s), mx + int(16 * s), my], fill=(255, 255, 255))
    elif state in ("talk_wide", "surprised", "scared", "scared_talk"):
        rw = int(22 * s) if state == "surprised" else int(28 * s)
        rh = int(24 * s) if state in ("talk_wide", "scared_talk") else int(19 * s)
        draw.ellipse([mx - rw, my - rh, mx + rw, my + rh], fill=(140, 28, 42), outline=(24, 20, 20), width=4)
        draw.ellipse([mx - int(14 * s), my + int(4 * s), mx + int(14 * s), my + rh - 3], fill=(235, 105, 118))
    elif state in ("angry", "angry_talk"):
        h = int(16 * s) if state == "angry_talk" else int(10 * s)
        draw.rounded_rectangle([mx - int(28 * s), my - h, mx + int(28 * s), my + h], radius=int(6 * s), fill=(255, 255, 255), outline=(24, 20, 20), width=4)
        draw.line([mx - int(26 * s), my, mx + int(26 * s), my], fill=(24, 20, 20), width=3)
    elif state in ("sad", "crying"):
        draw.arc([mx - int(28 * s), my - int(4 * s), mx + int(28 * s), my + int(28 * s)], 195, 345, fill=(24, 20, 20), width=mw)
    elif state == "confused":
        draw.line([mx - int(22 * s), my + int(4 * s), mx + int(22 * s), my - int(4 * s)], fill=(24, 20, 20), width=mw)
    elif state == "suspicious":
        draw.arc([mx - int(22 * s), my - int(10 * s), mx + int(28 * s), my + int(12 * s)], 5, 130, fill=(24, 20, 20), width=mw)


def ensure_character_face_sheet(
    textures_dir: Path,
    character_id: str,
    skin_tone: Sequence[float],
    eye_color: Sequence[float],
    hair_color: Sequence[float],
    freckles: bool,
    force: bool = False,
) -> Path:
    """Create or return the 1024x1024 4x4 cartoon face spritesheet PNG for a character."""
    faces_dir = textures_dir / "faces"
    faces_dir.mkdir(parents=True, exist_ok=True)
    out_path = faces_dir / f"{character_id}_faces.png"
    if out_path.is_file() and not force:
        return out_path

    # Render at 2048x2048 then downsample to 1024x1024 for crisp anti-aliased cartoon edges (4GB VRAM safe)
    cell = 512
    atlas = Image.new("RGB", (cell * 4, cell * 4))
    draw = ImageDraw.Draw(atlas)

    skin_rgb = _to_rgb255(skin_tone)
    eye_rgb = _to_rgb255(eye_color)
    hair_rgb = _to_rgb255(hair_color)

    for state, (col, row) in FACE_CELL_MAP.items():
        _draw_face_cell(
            draw=draw,
            ox=col * cell,
            oy=row * cell,
            cell=cell,
            skin_rgb=skin_rgb,
            eye_rgb=eye_rgb,
            hair_rgb=hair_rgb,
            freckles=freckles,
            state=state,
        )

    final_atlas = atlas.resize((1024, 1024), Image.Resampling.LANCZOS)
    final_atlas.save(out_path, format="PNG")
    return out_path
