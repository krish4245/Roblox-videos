"""Generate a high-CTR 1920x1080 YouTube thumbnail from the 1080p dance battle render."""

from __future__ import annotations

import math
import random
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont


def _pick_font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/impact.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
        Path("C:/Windows/Fonts/segoeuib.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf"),
    ]
    for font_path in candidates:
        if font_path.exists():
            return ImageFont.truetype(str(font_path), size=size)
    return ImageFont.load_default()


def _draw_3d_text(
    canvas: Image.Image,
    pos: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    outline: tuple[int, int, int, int] = (8, 10, 18, 255),
    stroke_w: int = 8,
    extrude: int = 10,
    angle_deg: float = 0.0,
    glow_color: tuple[int, int, int, int] | None = None,
) -> None:
    """Render thick 3D-extruded + outlined bold text onto an RGBA canvas."""
    pad = 120
    tmp = Image.new("RGBA", (1100, 320), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    cx, cy = tmp.width // 2, tmp.height // 2

    # Hard 3D extrusion stack
    for i in range(extrude, 0, -1):
        d.text(
            (cx + int(i * 0.65), cy + i),
            text,
            font=font,
            fill=outline,
            stroke_width=stroke_w,
            stroke_fill=outline,
            anchor="mm",
        )

    # Main bright face
    d.text(
        (cx, cy),
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_w,
        stroke_fill=outline,
        anchor="mm",
    )

    if abs(angle_deg) > 0.1:
        tmp = tmp.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)

    if glow_color is not None:
        glow = Image.new("RGBA", tmp.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        alpha = tmp.getchannel("A")
        solid = Image.new("RGBA", tmp.size, glow_color)
        solid.putalpha(alpha)
        glow = solid.filter(ImageFilter.GaussianBlur(radius=18))
        canvas.alpha_composite(glow, (pos[0] - glow.width // 2, pos[1] - glow.height // 2))

    canvas.alpha_composite(tmp, (pos[0] - tmp.width // 2, pos[1] - tmp.height // 2))


def build_thumbnail(src_png: Path, out_png: Path) -> None:
    src = Image.open(src_png).convert("RGB")

    # 1.11x zoom anchored toward left edge (x0=8) to crop off far-right spectator hand cleanly
    w, h = src.size
    crop_w = int(w / 1.11)
    crop_h = int(h / 1.11)
    x0 = 8
    y0 = 8
    hero = src.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((1920, 1080), Image.Resampling.LANCZOS)

    # Punch micro-contrast, saturation, and edge crispness
    hero = ImageEnhance.Contrast(hero).enhance(1.18)
    hero = ImageEnhance.Color(hero).enhance(1.28)
    hero = hero.filter(ImageFilter.UnsharpMask(radius=2.0, percent=135, threshold=2))
    base = hero.convert("RGBA")

    # Split-arena dramatic lighting + edge dark vignette
    fx = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dfx = ImageDraw.Draw(fx)

    # Top and bottom framing vignettes for title/hook pop
    for y in range(250):
        a = int(195 * ((1.0 - y / 250.0) ** 1.35))
        dfx.line([(0, y), (1920, y)], fill=(5, 8, 16, a))
    for y in range(240):
        a = int(205 * ((1.0 - y / 240.0) ** 1.25))
        dfx.line([(0, 1079 - y), (1920, 1079 - y)], fill=(6, 8, 16, a))

    # Left Electric Cyan burst / Right Neon Coral-Magenta burst
    for x in range(520):
        a = int(115 * ((1.0 - x / 520.0) ** 1.5))
        dfx.line([(x, 0), (x, 1080)], fill=(0, 215, 255, a))
        dfx.line([(1919 - x, 0), (1919 - x, 1080)], fill=(255, 45, 135, a))

    # Subtle radial action speed lines centered on middle duel clash
    rng = random.Random(77)
    cx, cy = 960, 460
    for i in range(44):
        ang = (i / 44.0) * math.tau + rng.uniform(-0.03, 0.03)
        r_in = rng.uniform(540, 700)
        r_out = 1350
        p1 = (cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in)
        p2 = (cx + math.cos(ang + 0.012) * r_out, cy + math.sin(ang + 0.012) * r_out)
        p3 = (cx + math.cos(ang - 0.012) * r_out, cy + math.sin(ang - 0.012) * r_out)
        col = (120, 245, 255, 42) if math.cos(ang) < 0 else (255, 120, 185, 42)
        dfx.polygon([p1, p2, p3], fill=col)

    base = Image.alpha_composite(base, fx)

    # Diagonal jagged lightning clash down center (keeps clear between dancers)
    bolt_glow = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    db_glow = ImageDraw.Draw(bolt_glow)
    bolt_pts = [
        (1005, 0), (968, 175), (998, 225), (945, 415),
        (982, 470), (930, 680), (968, 740), (918, 1080),
    ]
    db_glow.line(bolt_pts, fill=(255, 200, 40, 215), width=24)
    bolt_glow = bolt_glow.filter(ImageFilter.GaussianBlur(radius=14))
    base = Image.alpha_composite(base, bolt_glow)

    bolt_core = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    db = ImageDraw.Draw(bolt_core)
    db.line(bolt_pts, fill=(255, 230, 90, 255), width=10)
    db.line(bolt_pts, fill=(255, 255, 255, 255), width=4)

    # Flying clash embers along the center divider
    for _ in range(38):
        ex = rng.randint(840, 1080)
        ey = rng.randint(150, 920)
        er = rng.randint(3, 9)
        ecol = rng.choice([
            (255, 220, 80, 220),
            (80, 240, 255, 210),
            (255, 95, 170, 210),
        ])
        db.ellipse([(ex - er, ey - er), (ex + er, ey + er)], fill=ecol)
    base = Image.alpha_composite(base, bolt_core)

    # Center VS shield badge positioned cleanly in center gap (between shoulders)
    ui = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    dui = ImageDraw.Draw(ui)
    vs_cx, vs_cy = 965, 365
    badge_pts = [
        (vs_cx - 102, vs_cy - 68),
        (vs_cx + 114, vs_cy - 78),
        (vs_cx + 96, vs_cy + 72),
        (vs_cx - 118, vs_cy + 80),
    ]
    # Hard 3D shadow behind badge
    shadow_pts = [(px + 8, py + 10) for px, py in badge_pts]
    dui.polygon(shadow_pts, fill=(8, 10, 18, 245))
    dui.polygon(badge_pts, fill=(255, 196, 20, 255), outline=(255, 255, 255, 255), width=7)
    _draw_3d_text(
        ui,
        (vs_cx - 2, vs_cy + 2),
        "VS",
        _pick_font(104),
        fill=(255, 45, 45, 255),
        outline=(255, 255, 255, 255),
        stroke_w=6,
        extrude=6,
        angle_deg=6.0,
    )

    # Top Fighter Labels — clear headroom above Huss's hood & Patrick's rabbit ears
    _draw_3d_text(
        ui,
        (420, 78),
        "HUSS",
        _pick_font(124),
        fill=(75, 242, 255, 255),
        outline=(8, 12, 22, 255),
        stroke_w=9,
        extrude=10,
        angle_deg=3.0,
        glow_color=(0, 210, 255, 175),
    )
    _draw_3d_text(
        ui,
        (1495, 78),
        "PATRICK",
        _pick_font(118),
        fill=(255, 102, 178, 255),
        outline=(14, 8, 18, 255),
        stroke_w=9,
        extrude=10,
        angle_deg=-3.0,
        glow_color=(255, 50, 145, 175),
    )

    # Bottom high-CTR curiosity hook pill + bold extruded text
    hook_box = [(620, 924), (1300, 1046)]
    dui.rounded_rectangle([(628, 934), (1308, 1056)], radius=26, fill=(8, 10, 18, 240))
    dui.rounded_rectangle(hook_box, radius=26, fill=(225, 28, 52, 248), outline=(255, 225, 75, 255), width=6)
    _draw_3d_text(
        ui,
        (960, 984),
        "WHO WINS?!",
        _pick_font(102),
        fill=(255, 232, 65, 255),
        outline=(10, 10, 16, 255),
        stroke_w=8,
        extrude=7,
        angle_deg=0.0,
        glow_color=(255, 195, 20, 140),
    )

    final = Image.alpha_composite(base, ui).convert("RGB")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_png, quality=96)
    print(f"THUMBNAIL_WRITTEN -> {out_png}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    build_thumbnail(
        root / "08_FINAL_RENDER" / "frames_1080p" / "frame_4100.png",
        root / "08_FINAL_RENDER" / "thumbnail_1080p.png",
    )
