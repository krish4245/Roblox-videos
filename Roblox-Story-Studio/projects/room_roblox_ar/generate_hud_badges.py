"""Generate sleek Roblox AR glassmorphic HUD status badges with crisp typography (PIL 13)."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PROJ_DIR = Path(__file__).resolve().parent
OUT_DIR = PROJ_DIR / "hud_badges"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_MONO = r"C:\Windows\Fonts\consolab.ttf"


def make_badge(
    filename: str,
    title: str,
    sub: str,
    accent: tuple[int, int, int],
    w: int = 440,
    h: int = 92,
) -> None:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Dark translucent glass card
    d.rounded_rectangle((2, 2, w - 3, h - 3), radius=18, fill=(10, 14, 24, 215), outline=(*accent, 235), width=3)
    # Left glowing accent stud-cube icon
    d.rounded_rectangle((16, 18, 66, 68), radius=10, fill=(*accent, 255), outline=(255, 255, 255, 210), width=2)
    d.ellipse((30, 29, 52, 47), fill=(255, 255, 255, 95))

    f_sub = ImageFont.truetype(FONT_MONO, 19)
    f_title = ImageFont.truetype(FONT_BOLD, 28)
    d.text((84, 15), sub, font=f_sub, fill=(*accent, 255))
    d.text((84, 41), title, font=f_title, fill=(246, 250, 255, 255))
    img.save(OUT_DIR / filename)


def make_pill(filename: str, text: str, accent: tuple[int, int, int], w: int = 560, h: int = 74) -> None:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, w - 3, h - 3), radius=34, fill=(8, 12, 22, 215), outline=(*accent, 245), width=3)
    f_main = ImageFont.truetype(FONT_BOLD, 27)
    bbox = d.textbbox((0, 0), text, font=f_main)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((w - tw) * 0.5, (h - th) * 0.5 - 3), text, font=f_main, fill=(248, 252, 255, 255))
    img.save(OUT_DIR / filename)


def main() -> None:
    CYAN = (32, 225, 255)
    GOLD = (255, 198, 45)
    MINT = (70, 255, 155)
    MAGENTA = (255, 75, 210)

    make_badge("badge_sofa.png", "ROBLOX SOFA", "ASSET LOCKED // +01", CYAN)
    make_badge("badge_coffee_table.png", "COFFEE TABLE", "ASSET LOCKED // +02", CYAN)
    make_badge("badge_diwan.png", "STORAGE DIWAN", "ASSET LOCKED // +03", CYAN)
    make_badge("badge_armchair.png", "ARMCHAIR + BAG", "ASSET LOCKED // +04", CYAN)
    make_badge("badge_curtains.png", "BALCONY & SKY", "ASSET LOCKED // +05", CYAN)
    make_badge("badge_room_shell.png", "REALITY OVERRIDE", "FULL ROOM // +06", GOLD, w=470)
    make_badge("badge_chair.png", "GAMER SETUP", "100% BLOXIFIED!", MINT, w=450)
    make_pill("pill_intro.png", "POINT AT OBJECTS TO BLOXIFY", CYAN, w=540)
    make_pill("pill_override.png", "WORLD OVERRIDE // 100%", MAGENTA, w=470)
    make_pill("pill_done.png", "ROOM CONVERTED: 100% ROBLOX", MINT, w=520)
    print("Generated all crisp AR HUD badges.")


if __name__ == "__main__":
    main()
