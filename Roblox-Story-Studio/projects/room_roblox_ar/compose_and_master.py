"""Compose the complete creative 1080x1920 vertical Roblox AR video:
1. Smoothly upscales input room & hand mattes (576x1024 -> 1080x1920)
2. Composites 1:1 perspective-matched Blender 3D Roblox room RGBA
3. Renders per-beat Cyan/Gold Roblox SelectionBox wireframe cages, fingertip laser beams,
   target reticles, blocky pixelation mosaics, RGB glitch splits, radial reality-takeover
   shockwave (frame 672), floating stud particles, and glassmorphic HUD badges
4. Keeps real POV foreground hand cleanly on top with fingertip glow spill
5. Mixes frame-exact SFX (lock beeps, whooshes, pops, static glitch, impact boom, victory chime)
   + BGM mastered to Shorts loudness (~-14 LUFS) -> final 1080x1920 MP4.
"""

from __future__ import annotations

import concurrent.futures
import json
import math
import os
import subprocess
from pathlib import Path

import numpy as np

PROJ_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PROJ_DIR.parents[1] / "assets"
SFX_DIR = ASSETS_DIR / "sound_effects"
MUSIC_DIR = ASSETS_DIR / "music"

TARGETS_JSON = PROJ_DIR / "targets_2d.json"
FINGER_JSON = PROJ_DIR / "fingertips.json"
HAND_DIR = PROJ_DIR / "hand_rgba"
RB_DIR = PROJ_DIR / "blender_rgba"
FRAMES_DIR = PROJ_DIR / "all_frames"
BADGES_DIR = PROJ_DIR / "hud_badges"
OUT_VIDEO_SILENT = PROJ_DIR / "_temp_silent_1080x1920.mp4"
OUT_AUDIO = PROJ_DIR / "_temp_mix_audio.wav"
FINAL_VIDEO = PROJ_DIR / "Room_Roblox_AR_Short_1080x1920.mp4"

W_IN, H_IN = 576, 1024
W, H = 1080, 1920
FPS = 30
N_FRAMES = 829

# Exact AR beats: (key, scan_start, snap, accent_rgb, badge_file, glitch_dur)
BEATS = [
    ("sofa", 44, 65, (32, 225, 255), "badge_sofa.png", 9),
    ("coffee_table", 176, 195, (32, 225, 255), "badge_coffee_table.png", 9),
    ("diwan", 310, 330, (32, 225, 255), "badge_diwan.png", 9),
    ("armchair", 424, 445, (32, 225, 255), "badge_armchair.png", 9),
    ("curtains", 538, 558, (32, 225, 255), "badge_curtains.png", 10),
    ("room_shell", 646, 672, (255, 198, 45), "badge_room_shell.png", 20),
    ("chair", 763, 784, (70, 255, 155), "badge_chair.png", 10),
]

BOX_EDGES = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]


# Precomputed bilinear upsample weights (576x1024 -> 1080x1920)
_UX = np.linspace(0.0, W_IN - 1.001, W, dtype=np.float32)
_UY = np.linspace(0.0, H_IN - 1.001, H, dtype=np.float32)
_X0 = np.floor(_UX).astype(np.int32)
_Y0 = np.floor(_UY).astype(np.int32)
_WX = (_UX - _X0)[None, :, None]
_WY = (_UY - _Y0)[:, None, None]


def upsample_img(img: np.ndarray) -> np.ndarray:
    """Fast vectorized bilinear resize 576x1024 -> 1080x1920 for RGB or RGBA uint8."""
    f = img.astype(np.float32)
    top = f[_Y0][:, _X0] * (1.0 - _WX) + f[_Y0][:, _X0 + 1] * _WX
    bot = f[_Y0 + 1][:, _X0] * (1.0 - _WX) + f[_Y0 + 1][:, _X0 + 1] * _WX
    return top * (1.0 - _WY) + bot * _WY


def load_badge_rgba(path: Path) -> np.ndarray:
    """Decode small RGBA PNG cleanly using ffmpeg once."""
    probe = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
        text=True,
    ).strip()
    bw, bh = map(int, probe.split(","))
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba", "-"])
    return np.frombuffer(raw, dtype=np.uint8).reshape((bh, bw, 4)).copy()


def decode_chunk_rgb(pattern: str, start_fr: int, count: int, w: int, h: int, pix_fmt: str = "rgb24") -> np.ndarray:
    ch = 4 if pix_fmt == "rgba" else 3
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-start_number", str(start_fr), "-i", pattern,
        "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", pix_fmt, "-",
    ])
    return np.frombuffer(raw, dtype=np.uint8).reshape((count, h, w, ch))


def draw_aa_line(canvas: np.ndarray, x0: float, y0: float, x1: float, y1: float, color: tuple[int, int, int], thickness: int = 2, alpha: float = 0.9) -> None:
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1.0 or dist > 6000.0:
        return
    steps = max(2, int(dist * 1.15))
    ts = np.linspace(0.0, 1.0, steps, dtype=np.float32)
    xs = np.round(x0 + (x1 - x0) * ts).astype(np.int32)
    ys = np.round(y0 + (y1 - y0) * ts).astype(np.int32)
    col = np.array(color, dtype=np.float32)
    r = max(0, thickness // 2)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            px = xs + dx
            py = ys + dy
            m = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            if m.any():
                w_a = alpha * (0.55 if (abs(dx) + abs(dy)) > 1 else 1.0)
                canvas[py[m], px[m]] = canvas[py[m], px[m]] * (1.0 - w_a) + col * w_a


def draw_circle(canvas: np.ndarray, cx: float, cy: float, radius: float, color: tuple[int, int, int], thickness: int = 3, alpha: float = 0.85, dash_gap: int = 0) -> None:
    if radius < 3.0 or radius > 2600.0:
        return
    steps = max(24, int(2.0 * math.pi * radius * 1.2))
    angs = np.linspace(0.0, 2.0 * math.pi, steps, endpoint=False, dtype=np.float32)
    if dash_gap > 0:
        keep = ((np.arange(steps) // max(4, steps // 12)) % 2) == 0
        angs = angs[keep]
    xs = np.round(cx + np.cos(angs) * radius).astype(np.int32)
    ys = np.round(cy + np.sin(angs) * radius).astype(np.int32)
    col = np.array(color, dtype=np.float32)
    r = max(0, thickness // 2)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            px = xs + dx
            py = ys + dy
            m = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            if m.any():
                canvas[py[m], px[m]] = canvas[py[m], px[m]] * (1.0 - alpha) + col * alpha


def add_additive_glow(canvas: np.ndarray, cx: float, cy: float, radius: float, color: tuple[int, int, int], strength: float) -> None:
    x0 = max(0, int(cx - radius))
    x1 = min(W, int(cx + radius + 1))
    y0 = max(0, int(cy - radius))
    y1 = min(H, int(cy + radius + 1))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / max(1.0, radius * radius)
    fall = np.clip(1.0 - d2, 0.0, 1.0) ** 2.4 * strength
    canvas[y0:y1, x0:x1] = np.clip(canvas[y0:y1, x0:x1] + fall[..., None] * np.array(color, dtype=np.float32), 0.0, 255.0)


def pixelate_region(canvas: np.ndarray, x0: int, y0: int, x1: int, y1: int, block: int, blend: float = 0.85) -> None:
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    if x1 - x0 < block or y1 - y0 < block or block < 2:
        return
    roi = canvas[y0:y1, x0:x1]
    rh, rw = roi.shape[:2]
    sh, sw = max(1, rh // block), max(1, rw // block)
    # Crisp blocky mosaic via block-center subsampling
    cy_idx = np.clip((np.arange(sh) * block + block // 2), 0, rh - 1)
    cx_idx = np.clip((np.arange(sw) * block + block // 2), 0, rw - 1)
    small = roi[cy_idx][:, cx_idx]
    up = np.repeat(np.repeat(small, block, axis=0), block, axis=1)[:rh, :rw]
    if up.shape[0] < rh or up.shape[1] < rw:
        pad = roi.copy()
        pad[: up.shape[0], : up.shape[1]] = up
        up = pad
    canvas[y0:y1, x0:x1] = roi * (1.0 - blend) + up * blend


def rgb_glitch_region(canvas: np.ndarray, x0: int, y0: int, x1: int, y1: int, shift: int) -> None:
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    if x1 - x0 <= abs(shift) * 2 or y1 - y0 < 10 or shift == 0:
        return
    roi = canvas[y0:y1, x0:x1].copy()
    s = abs(shift)
    # Horizontal RGB separation + scanline tear jitter
    out = roi.copy()
    out[:, s:, 0] = roi[:, :-s, 0]
    out[:, :-s, 2] = roi[:, s:, 2]
    # Add 3 horizontal tear slices
    rh = y1 - y0
    for k in range(3):
        sy = int(rh * (0.2 + 0.3 * k))
        sh = min(14, rh - sy)
        if sh > 0 and s * 2 < out.shape[1]:
            out[sy : sy + sh] = np.roll(out[sy : sy + sh], shift * (1 if k % 2 == 0 else -1), axis=1)
    canvas[y0:y1, x0:x1] = out


def overlay_badge(canvas: np.ndarray, badge: np.ndarray, cx: int, cy: int, alpha_mult: float) -> None:
    if alpha_mult <= 0.01:
        return
    bh, bw = badge.shape[:2]
    x0 = cx - bw // 2
    y0 = cy - bh // 2
    sx0 = max(0, -x0); sy0 = max(0, -y0)
    dx0 = max(0, x0); dy0 = max(0, y0)
    w_clip = min(bw - sx0, W - dx0)
    h_clip = min(bh - sy0, H - dy0)
    if w_clip <= 0 or h_clip <= 0:
        return
    sub = badge[sy0 : sy0 + h_clip, sx0 : sx0 + w_clip]
    a = (sub[..., 3:4].astype(np.float32) / 255.0) * alpha_mult
    canvas[dy0 : dy0 + h_clip, dx0 : dx0 + w_clip] = (
        canvas[dy0 : dy0 + h_clip, dx0 : dx0 + w_clip] * (1.0 - a)
        + sub[..., :3].astype(np.float32) * a
    )


def bbox_from_corners(corners: list[list[float]], pad: int = 24) -> tuple[int, int, int, int]:
    xs = [c[0] for c in corners if c[2] > 0.1]
    ys = [c[1] for c in corners if c[2] > 0.1]
    if not xs:
        return (0, 0, W, H)
    return (
        max(0, int(min(xs)) - pad),
        max(0, int(min(ys)) - pad),
        min(W, int(max(xs)) + pad),
        min(H, int(max(ys)) + pad),
    )


# Worker globals
_G_TARGETS: dict | None = None
_G_TIPS: list[tuple[float, float] | None] | None = None
_G_BADGES: dict[str, np.ndarray] | None = None


def _init_worker(targets_path: str, finger_path: str, badges_dir: str) -> None:
    global _G_TARGETS, _G_TIPS, _G_BADGES
    _G_TARGETS = json.loads(Path(targets_path).read_text(encoding="utf-8"))
    raw_tips = json.loads(Path(finger_path).read_text(encoding="utf-8"))
    # Smooth & scale fingertip coords cleanly from 576x1024 -> 1080x1920
    sx, sy = W / float(W_IN), H / float(H_IN)
    pts: list[tuple[float, float] | None] = []
    for t in range(N_FRAMES):
        v = raw_tips.get(str(t))
        pts.append((v[0] * sx, v[1] * sy) if v is not None else None)
    # 5-tap Gaussian-weighted average where present for rock-solid reticle & beam glide
    weights = (-2, -1, 0, 1, 2)
    k_vals = (0.10, 0.20, 0.40, 0.20, 0.10)
    smooth: list[tuple[float, float] | None] = []
    for t in range(N_FRAMES):
        if pts[t] is None:
            smooth.append(None)
            continue
        acc_x = acc_y = acc_w = 0.0
        for dt, kv in zip(weights, k_vals):
            idx = t + dt
            if 0 <= idx < N_FRAMES and pts[idx] is not None:
                px_v, py_v = pts[idx]
                acc_x += px_v * kv
                acc_y += py_v * kv
                acc_w += kv
        smooth.append((acc_x / acc_w, acc_y / acc_w))
    _G_TIPS = smooth

    _G_BADGES = {}
    for p in Path(badges_dir).glob("*.png"):
        _G_BADGES[p.name] = load_badge_rgba(p)


def _process_chunk(chunk: tuple[int, int, int]) -> tuple[int, bytes]:
    assert _G_TARGETS is not None and _G_TIPS is not None and _G_BADGES is not None
    cidx, t_start, count = chunk
    fr_start = t_start + 1

    bg_batch = decode_chunk_rgb(str(FRAMES_DIR / "frame_%04d.png"), fr_start, count, W_IN, H_IN, "rgb24")
    hand_batch = decode_chunk_rgb(str(HAND_DIR / "hand_%04d.png"), fr_start, count, W_IN, H_IN, "rgba")
    rb_batch = decode_chunk_rgb(str(RB_DIR / "rb_%04d.png"), fr_start, count, W, H, "rgba")

    out_bytes = bytearray(count * H * W * 3)
    stride = H * W * 3

    for k in range(count):
        t = t_start + k
        fr = t + 1
        bg = upsample_img(bg_batch[k])
        hand = upsample_img(hand_batch[k])
        rb = rb_batch[k].astype(np.float32)

        # World Override Radial Shockwave handling (frames 672..691)!
        # During radial shockwave around fingertip, mask Blender Roblox Walls/Floor outside expanding wave
        rb_alpha = rb[..., 3:4] / 255.0
        comp = bg * (1.0 - rb_alpha) + rb[..., :3] * rb_alpha

        tip = _G_TIPS[t]
        tip_fallback = _G_TIPS[min(N_FRAMES - 1, max(0, t))] or (W * 0.45, H * 0.45)
        fx, fy = tip if tip is not None else tip_fallback

        # Check active anticipation / snap / badge for each beat
        for b_idx, (name, scan_s, snap, col, badge_name, g_dur) in enumerate(BEATS):
            tgt = _G_TARGETS[name][t]
            corners = tgt["corners"]
            cx, cy = tgt["center"]
            bx0, by0, bx1, by1 = bbox_from_corners(corners, pad=36)
            # Pair Desk wireframe & pixel burst alongside Chair on the pan-right finale
            desk_tgt = _G_TARGETS["desk"][t] if name == "chair" else None

            # 1) ANTICIPATION LOCK-ON (scan_s <= fr < snap)
            if scan_s <= fr < snap:
                prog = (fr - scan_s) / float(max(1, snap - scan_s))
                # Draw 3D SelectionBox wireframe cage
                for e0, e1 in BOX_EDGES:
                    c0, c1 = corners[e0], corners[e1]
                    if c0[2] > 0.1 and c1[2] > 0.1:
                        draw_aa_line(comp, c0[0], c0[1], c1[0], c1[1], col, thickness=3, alpha=0.55 + 0.35 * prog)
                if desk_tgt is not None:
                    dc = desk_tgt["corners"]
                    for e0, e1 in BOX_EDGES:
                        c0, c1 = dc[e0], dc[e1]
                        if c0[2] > 0.1 and c1[2] > 0.1:
                            draw_aa_line(comp, c0[0], c0[1], c1[0], c1[1], col, thickness=3, alpha=0.45 + 0.30 * prog)
                # Animated horizontal Holographic Scan-Bar inside box
                scan_y = by0 + (by1 - by0) * ((prog * 1.8) % 1.0)
                draw_aa_line(comp, max(0, bx0), scan_y, min(W - 1, bx1), scan_y, (255, 255, 255), thickness=4, alpha=0.80)
                draw_aa_line(comp, max(0, bx0), scan_y - 6, min(W - 1, bx1), scan_y - 6, col, thickness=2, alpha=0.55)

                # Fingertip Laser Tether Beam + traveling spark orb
                if tip is not None:
                    draw_aa_line(comp, fx, fy, cx, cy, (255, 255, 255), thickness=2, alpha=0.65)
                    draw_aa_line(comp, fx, fy, cx, cy, col, thickness=5, alpha=0.45)
                    pulse_u = (prog * 2.4) % 1.0
                    add_additive_glow(comp, fx + (cx - fx) * pulse_u, fy + (cy - fy) * pulse_u, 22.0, col, 0.9)
                    # Rotating Reticle on Fingertip
                    r_outer = 54.0 - 18.0 * prog
                    draw_circle(comp, fx, fy, r_outer, col, thickness=3, alpha=0.85, dash_gap=1)
                    draw_circle(comp, fx, fy, 16.0, (255, 255, 255), thickness=2, alpha=0.90)
                    add_additive_glow(comp, fx, fy, 42.0, col, 0.55 + 0.45 * prog)

                # Show HUD badge subtly sliding in on last 6 frames of lock
                if prog > 0.65:
                    b_a = min(1.0, (prog - 0.65) / 0.35) * 0.85
                    overlay_badge(comp, _G_BADGES[badge_name], W // 2, int(175 + (1.0 - b_a) * 18), b_a)

            # 2) STABILIZED AR WAVE + PARTICLE LOCK IMPACT (zero glitch stutter or camera shake)
            elif snap <= fr < snap + g_dur:
                dk = fr - snap
                decay = 1.0 - dk / float(g_dur)

                if name == "room_shell":
                    # Clean concentric gold + cyan reality-override wave expanding smoothly from fingertip
                    tip_672 = _G_TIPS[671] or (740.0, 720.0)
                    rx, ry = tip_672
                    wave_r = 140.0 + dk * 195.0
                    draw_circle(comp, rx, ry, wave_r, (255, 225, 80), thickness=7, alpha=0.88 * decay)
                    draw_circle(comp, rx, ry, max(4.0, wave_r - 24.0), (32, 225, 255), thickness=5, alpha=0.72 * decay)
                else:
                    # Subtle stabilized center glow flash fading smoothly on snap (no pixel tear or frame shake)
                    if dk < 5:
                        add_additive_glow(comp, cx, cy, 120.0, col, 0.24 * (1.0 - dk / 5.0))

                # Radial burst of 14 glowing Roblox square stud particles!
                rng_seed = b_idx * 97 + 13
                p_u = dk / float(g_dur)
                for pi in range(14):
                    ang = ((rng_seed + pi * 27) % 360) * (math.pi / 180.0)
                    spd = 180.0 + ((pi * 53) % 160)
                    px_p = cx + math.cos(ang) * spd * p_u
                    py_p = cy + math.sin(ang) * spd * p_u + 95.0 * (p_u * p_u)
                    sz_p = max(4, int((14 if pi % 3 == 0 else 9) * (1.0 - p_u)))
                    x_a, x_b = max(0, int(px_p - sz_p)), min(W, int(px_p + sz_p))
                    y_a, y_b = max(0, int(py_p - sz_p)), min(H, int(py_p + sz_p))
                    if x_b > x_a and y_b > y_a:
                        p_col = np.array((255, 240, 120) if pi % 2 == 0 else col, dtype=np.float32)
                        pa = 0.85 * (1.0 - p_u)
                        comp[y_a:y_b, x_a:x_b] = comp[y_a:y_b, x_a:x_b] * (1.0 - pa) + p_col * pa

                # Expanding fingertip flash ring
                if tip is not None and dk < 7:
                    draw_circle(comp, fx, fy, 18.0 + dk * 38.0, col, thickness=4, alpha=0.82 * (1.0 - dk / 7.0))
                    add_additive_glow(comp, fx, fy, 60.0, col, 0.72 * (1.0 - dk / 7.0))

            # 3) PERSISTENT HUD LOCK BADGE (snap <= fr < snap + dur)
            badge_dur = 20 if name == "chair" else 40
            if snap <= fr < snap + badge_dur:
                df = fr - snap
                fade = 1.0 if df < (badge_dur - 8) else (badge_dur - df) / 8.0
                overlay_badge(comp, _G_BADGES[badge_name], W // 2, 175, fade)

        # Global intro & finale top pill badges (never collide with beat badges)
        if 4 <= fr <= 42:
            fade = min(1.0, (fr - 4) / 8.0) * (1.0 if fr <= 34 else (42 - fr) / 8.0)
            overlay_badge(comp, _G_BADGES["pill_intro.png"], W // 2, 175, fade)
        elif 805 <= fr <= N_FRAMES:
            fade = min(1.0, (fr - 805) / 6.0)
            overlay_badge(comp, _G_BADGES["pill_done.png"], W // 2, 175, fade)

        # Subtle corner AR viewfinder ticks (sleek minimal tech framing)
        bracket_col = (255, 200, 60) if fr >= 672 else (32, 225, 255)
        for bx, sx_b in ((46, 1), (W - 46, -1)):
            for by, sy_b in ((76, 1), (H - 76, -1)):
                draw_aa_line(comp, bx, by, bx + sx_b * 34, by, bracket_col, thickness=3, alpha=0.55)
                draw_aa_line(comp, bx, by, bx, by + sy_b * 34, bracket_col, thickness=3, alpha=0.55)

        # Composite FOREGROUND REAL POV HAND cleanly ON TOP of entire 3D Roblox AR scene!
        ha = hand[..., 3:4] / 255.0
        comp = comp * (1.0 - ha) + hand[..., :3] * ha

        # Subtle fingertip AR glow spill ON TOP of finger during active lock/snap beats
        if tip is not None:
            for _, scan_s, snap, col, _, _ in BEATS:
                if scan_s <= fr <= snap + 4:
                    strength = 0.45 if fr < snap else 0.75 * (1.0 - (fr - snap) / 5.0)
                    add_additive_glow(comp, fx, fy, 45.0, col, strength)
                    break

        out_bytes[k * stride : (k + 1) * stride] = np.clip(comp, 0.0, 255.0).astype(np.uint8).tobytes()

    return cidx, bytes(out_bytes)


def build_synced_audio() -> None:
    """Mix upbeat BGM + frame-exact AR lock chimes, glitch static, pops, and impact boom (-14 LUFS)."""
    bgm = MUSIC_DIR / "upbeat.wav"
    if not bgm.is_file():
        bgm = MUSIC_DIR / "playful.wav"

    inputs = ["-y", "-i", str(bgm)]
    filter_parts = [f"[0:a]aloop=loop=-1:size=2e9,atrim=0:27.633,asetpts=PTS-STARTPTS,volume=0.22[bgm]"]

    idx = 1
    mix_labels = ["[bgm]"]

    def add_sfx(wav_path: Path, delay_ms: int, vol: float, dur: float | None = None, pitch: float = 1.0) -> None:
        nonlocal idx
        if not wav_path.is_file():
            return
        inputs.extend(["-i", str(wav_path)])
        trim = f"atrim=0:{dur:.3f}," if dur is not None else ""
        aset = f"aresample=44100,asetrate=44100*{pitch:.3f},aresample=44100," if abs(pitch - 1.0) > 0.01 else "aresample=44100,"
        lbl = f"[s{idx}]"
        filter_parts.append(f"[{idx}:a]{trim}{aset}adelay={max(0, delay_ms)}|{max(0, delay_ms)},volume={vol:.2f}{lbl}")
        mix_labels.append(lbl)
        idx += 1

    for b_i, (name, scan_s, snap, _, _, _) in enumerate(BEATS):
        scan_ms = int((scan_s - 1) * 1000.0 / FPS)
        snap_ms = int((snap - 1) * 1000.0 / FPS)
        # Rising pitch scan chime per target!
        add_sfx(SFX_DIR / "soft_chime.wav", scan_ms, vol=0.45, dur=0.30, pitch=0.95 + b_i * 0.06)
        add_sfx(SFX_DIR / "alarm_beep.wav", max(0, snap_ms - 180), vol=0.22, dur=0.14, pitch=1.15 + b_i * 0.05)
        add_sfx(SFX_DIR / "whoosh.wav", max(0, snap_ms - 110), vol=0.55, dur=0.35)
        if name == "room_shell":
            # World Takeover Climax!
            add_sfx(SFX_DIR / "suspense_riser.wav", max(0, scan_ms), vol=0.48, dur=0.90)
            add_sfx(SFX_DIR / "impact_boom.wav", snap_ms, vol=1.15, dur=1.40)
            add_sfx(SFX_DIR / "tv_static.wav", snap_ms, vol=0.38, dur=0.38)
            add_sfx(SFX_DIR / "power_up_chime.wav", snap_ms + 80, vol=0.72, dur=1.20)
        elif name == "chair":
            add_sfx(SFX_DIR / "comedy_pop.wav", snap_ms, vol=0.85, dur=0.40)
            add_sfx(SFX_DIR / "victory_fanfare.wav", snap_ms + 60, vol=0.65, dur=1.80)
        else:
            add_sfx(SFX_DIR / "comedy_pop.wav", snap_ms, vol=0.82, dur=0.38, pitch=0.96 + b_i * 0.04)
            add_sfx(SFX_DIR / "sparkle_chime.wav", snap_ms + 40, vol=0.42, dur=0.55)

    n_mix = len(mix_labels)
    fc = ";".join(filter_parts) + f";{''.join(mix_labels)}amix=inputs={n_mix}:duration=first:normalize=0,afade=t=out:st=26.6:d=1.0,loudnorm=I=-13.0:TP=-1.0:LRA=7.0[outa]"
    cmd = ["ffmpeg", *inputs, "-filter_complex", fc, "-map", "[outa]", "-ar", "48000", "-ac", "2", str(OUT_AUDIO)]
    subprocess.run(cmd, check=True)
    print(f"Mixed synchronized SFX + BGM -> {OUT_AUDIO}", flush=True)


def main() -> None:
    n_workers = min(8, max(2, os.cpu_count() or 4))
    chunk_size = 24
    chunks = [(idx, start, min(chunk_size, N_FRAMES - start)) for idx, start in enumerate(range(0, N_FRAMES, chunk_size))]
    print(f"Compositing {N_FRAMES} frames at {W}x{H} ({len(chunks)} chunks across {n_workers} workers)...", flush=True)

    # Launch streaming H.264 lossless-high encoder in main while workers produce ordered chunks cleanly
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            str(OUT_VIDEO_SILENT),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None

    with concurrent.futures.ProcessPoolExecutor(
        max_workers=n_workers,
        initializer=_init_worker,
        initargs=(str(TARGETS_JSON), str(FINGER_JSON), str(BADGES_DIR)),
    ) as pool:
        for cidx, raw_bytes in pool.map(_process_chunk, chunks):
            proc.stdin.write(raw_bytes)
            if cidx % 5 == 0 or cidx == len(chunks) - 1:
                done = min(N_FRAMES, (cidx + 1) * chunk_size)
                print(f"[compose] encoded {done}/{N_FRAMES} frames", flush=True)

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg encoder failed with exit code {rc}")

    import sys
    if "--silent-only" in sys.argv:
        import shutil
        dst = PROJ_DIR / "Room_Roblox_AR_Visuals_Only_1080x1920.mp4"
        shutil.copy2(OUT_VIDEO_SILENT, dst)
        print(f"SILENT STABILIZED VISUALS -> {dst}", flush=True)
        return

    build_synced_audio()
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(OUT_VIDEO_SILENT), "-i", str(OUT_AUDIO),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(FINAL_VIDEO),
        ],
        check=True,
    )
    print(f"MASTER VIDEO COMPLETE -> {FINAL_VIDEO}", flush=True)


if __name__ == "__main__":
    main()
