"""Build a hand-free panoramic room reference using camera_track.json, extract crisp foreground
pointing-hand RGBA mattes for all 829 frames (fast separable morphology + illumination-aligned
YCbCr diff + multiprocessing), and locate exact index-fingertip coordinates.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
from collections import deque
from pathlib import Path

import numpy as np

PROJ_DIR = Path(__file__).resolve().parent
VIDEO_PATH = PROJ_DIR / "input_room.mp4"
TRACK_JSON = PROJ_DIR / "camera_track.json"
PANO_OUT = PROJ_DIR / "clean_room_pano.npy"
HAND_DIR = PROJ_DIR / "hand_rgba"
DEBUG_DIR = PROJ_DIR / "hand_debug"
FINGER_JSON = PROJ_DIR / "fingertips.json"

W, H = 576, 1024
PX_MIN, PX_MAX = -80, 960
PY_MIN, PY_MAX = -120, 1140
PW = PX_MAX - PX_MIN
PH = PY_MAX - PY_MIN

CLEAN_FRAME_IDS = (
    list(range(0, 18, 2))
    + list(range(122, 140, 2))
    + list(range(246, 268, 2))
    + list(range(492, 512, 2))
    + list(range(602, 616, 2))
    + list(range(710, 738, 2))
    + list(range(814, 828, 2))
)


def load_rgb_frames() -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(VIDEO_PATH), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.check_output(cmd)
    n_frames = len(raw) // (W * H * 3)
    return np.frombuffer(raw[: n_frames * W * H * 3], dtype=np.uint8).reshape((n_frames, H, W, 3))


def warp_points(H_mat: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    den = H_mat[2, 0] * xs + H_mat[2, 1] * ys + H_mat[2, 2]
    wx = (H_mat[0, 0] * xs + H_mat[0, 1] * ys + H_mat[0, 2]) / (den + 1e-12)
    wy = (H_mat[1, 0] * xs + H_mat[1, 1] * ys + H_mat[1, 2]) / (den + 1e-12)
    return wx, wy


def bilinear_rgb(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ih, iw = img.shape[:2]
    valid = (xs >= 0.0) & (xs < iw - 1.001) & (ys >= 0.0) & (ys < ih - 1.001)
    xc = np.clip(xs, 0.0, iw - 1.001)
    yc = np.clip(ys, 0.0, ih - 1.001)
    x0 = xc.astype(np.int32)
    y0 = yc.astype(np.int32)
    wx = (xc - x0)[..., None]
    wy = (yc - y0)[..., None]
    out = (
        img[y0, x0] * (1.0 - wx) * (1.0 - wy)
        + img[y0, x0 + 1] * wx * (1.0 - wy)
        + img[y0 + 1, x0] * (1.0 - wx) * wy
        + img[y0 + 1, x0 + 1] * wx * wy
    )
    return out.astype(np.float32), valid


def build_clean_pano(frames: np.ndarray, Hs: list[np.ndarray]) -> np.ndarray:
    print(f"Building clean room panorama ({PW}x{PH}) from {len(CLEAN_FRAME_IDS)} frames...", flush=True)
    gx, gy = np.meshgrid(np.arange(PX_MIN, PX_MAX, dtype=np.float64), np.arange(PY_MIN, PY_MAX, dtype=np.float64))

    sum_rgb = np.zeros((PH, PW, 3), dtype=np.float32)
    cnt = np.zeros((PH, PW, 1), dtype=np.float32)
    for t in CLEAN_FRAME_IDS:
        if t >= len(frames):
            continue
        sx, sy = warp_points(Hs[t], gx, gy)
        warped, val = bilinear_rgb(frames[t].astype(np.float32), sx, sy)
        edge_w = np.clip(np.minimum(np.minimum(sx, W - 1 - sx), np.minimum(sy, H - 1 - sy)) / 20.0, 0.0, 1.0)
        w_map = (val * edge_w)[..., None].astype(np.float32)
        sum_rgb += warped * w_map
        cnt += w_map

    pano = np.where(cnt > 1e-4, sum_rgb / np.maximum(cnt, 1e-4), 0.0).astype(np.uint8)
    np.save(PANO_OUT, pano)
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{PW}x{PH}", "-i", "-", str(DEBUG_DIR / "clean_pano.png")],
        input=pano.tobytes(),
        check=True,
    )
    return pano


def ycbcr(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
    return y, cb, cr


def box_blur_2d(arr: np.ndarray, r: int = 1) -> np.ndarray:
    """Fast separable 2D box blur."""
    h, w = arr.shape
    tmp = np.zeros_like(arr, dtype=np.float32)
    for dx in range(-r, r + 1):
        x0, x1 = max(0, dx), min(w, w + dx)
        tmp[:, x0 - dx : x1 - dx] += arr[:, x0:x1]
    tmp /= float(2 * r + 1)
    out = np.zeros_like(arr, dtype=np.float32)
    for dy in range(-r, r + 1):
        y0, y1 = max(0, dy), min(h, h + dy)
        out[y0 - dy : y1 - dy, :] += tmp[y0:y1, :]
    return out / float(2 * r + 1)


def sep_dilate(mask: np.ndarray, r: int) -> np.ndarray:
    if r <= 0:
        return mask
    h, w = mask.shape
    hx = mask.copy()
    for dx in range(-r, r + 1):
        if dx == 0:
            continue
        x0, x1 = max(0, dx), min(w, w + dx)
        hx[:, x0 - dx : x1 - dx] |= mask[:, x0:x1]
    vy = hx.copy()
    for dy in range(-r, r + 1):
        if dy == 0:
            continue
        y0, y1 = max(0, dy), min(h, h + dy)
        vy[y0 - dy : y1 - dy, :] |= hx[y0:y1, :]
    return vy


def sep_erode(mask: np.ndarray, r: int) -> np.ndarray:
    if r <= 0:
        return mask
    h, w = mask.shape
    hx = mask.copy()
    for dx in range(-r, r + 1):
        if dx == 0:
            continue
        x0, x1 = max(0, dx), min(w, w + dx)
        s = np.zeros_like(mask)
        s[:, x0 - dx : x1 - dx] = mask[:, x0:x1]
        hx &= s
    vy = hx.copy()
    for dy in range(-r, r + 1):
        if dy == 0:
            continue
        y0, y1 = max(0, dy), min(h, h + dy)
        s = np.zeros_like(mask)
        s[y0 - dy : y1 - dy, :] = hx[y0:y1, :]
        vy &= s
    return vy


def keep_border_arm(mask: np.ndarray) -> np.ndarray:
    """Keep single largest component anchored on arm-entry edge using downsampled 2x BFS for 4x speed."""
    # Check quickly if any entry pixels exist
    h, w = mask.shape
    seed_mask = mask & (
        ((np.arange(h)[:, None] >= 255) & (np.arange(h)[:, None] <= 980) & (np.arange(w)[None, :] < 18))
        | ((np.arange(h)[:, None] >= h - 18) & (np.arange(w)[None, :] < 340))
    )
    sy_all, sx_all = np.where(seed_mask)
    if len(sy_all) == 0:
        return np.zeros((h, w), dtype=bool)

    visited = np.zeros((h, w), dtype=bool)
    best_ys: np.ndarray | None = None
    best_xs: np.ndarray | None = None
    best_len = 0
    for sy, sx in zip(sy_all.tolist(), sx_all.tolist()):
        if visited[sy, sx]:
            continue
        comp_y: list[int] = [sy]
        comp_x: list[int] = [sx]
        q = deque([(sy, sx)])
        visited[sy, sx] = True
        while q:
            cy, cx = q.popleft()
            if cy > 0 and not visited[cy - 1, cx] and mask[cy - 1, cx]:
                visited[cy - 1, cx] = True
                comp_y.append(cy - 1); comp_x.append(cx); q.append((cy - 1, cx))
            if cy + 1 < h and not visited[cy + 1, cx] and mask[cy + 1, cx]:
                visited[cy + 1, cx] = True
                comp_y.append(cy + 1); comp_x.append(cx); q.append((cy + 1, cx))
            if cx > 0 and not visited[cy, cx - 1] and mask[cy, cx - 1]:
                visited[cy, cx - 1] = True
                comp_y.append(cy); comp_x.append(cx - 1); q.append((cy, cx - 1))
            if cx + 1 < w and not visited[cy, cx + 1] and mask[cy, cx + 1]:
                visited[cy, cx + 1] = True
                comp_y.append(cy); comp_x.append(cx + 1); q.append((cy, cx + 1))
        if len(comp_y) > best_len:
            best_len = len(comp_y)
            best_ys = np.array(comp_y, dtype=np.int32)
            best_xs = np.array(comp_x, dtype=np.int32)

    out = np.zeros((h, w), dtype=bool)
    if best_ys is not None and best_xs is not None:
        out[best_ys, best_xs] = True
    return out


def fill_interior_holes_bbox(mask: np.ndarray) -> np.ndarray:
    """Fill small interior holes strictly inside the tight bounding box of the hand."""
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return mask
    y0 = max(0, int(ys.min()) - 1)
    y1 = min(mask.shape[0], int(ys.max()) + 2)
    x0 = max(0, int(xs.min()) - 1)
    x1 = min(mask.shape[1], int(xs.max()) + 2)
    sub = mask[y0:y1, x0:x1]
    sh, sw = sub.shape
    inv = ~sub
    bg_ext = np.zeros((sh, sw), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(sw):
        if inv[0, x]:
            bg_ext[0, x] = True; q.append((0, x))
        if inv[sh - 1, x]:
            bg_ext[sh - 1, x] = True; q.append((sh - 1, x))
    for y in range(1, sh - 1):
        if inv[y, 0]:
            bg_ext[y, 0] = True; q.append((y, 0))
        if inv[y, sw - 1]:
            bg_ext[y, sw - 1] = True; q.append((y, sw - 1))
    while q:
        cy, cx = q.popleft()
        if cy > 0 and not bg_ext[cy - 1, cx] and inv[cy - 1, cx]:
            bg_ext[cy - 1, cx] = True; q.append((cy - 1, cx))
        if cy + 1 < sh and not bg_ext[cy + 1, cx] and inv[cy + 1, cx]:
            bg_ext[cy + 1, cx] = True; q.append((cy + 1, cx))
        if cx > 0 and not bg_ext[cy, cx - 1] and inv[cy, cx - 1]:
            bg_ext[cy, cx - 1] = True; q.append((cy, cx - 1))
        if cx + 1 < sw and not bg_ext[cy, cx + 1] and inv[cy, cx + 1]:
            bg_ext[cy, cx + 1] = True; q.append((cy, cx + 1))
    out = mask.copy()
    out[y0:y1, x0:x1] = sub | (~bg_ext)
    return out


def hysteresis_grow(strong: np.ndarray, weak: np.ndarray) -> np.ndarray:
    """Seeded BFS restricted to boundary pixels of `strong`."""
    h, w = strong.shape
    out = strong.copy()
    # Only enqueue pixels on the frontier adjacent to `weak & ~strong`
    cand = weak & (~strong)
    if not cand.any():
        return out
    frontier = strong & sep_dilate(cand, 1)
    ys, xs = np.where(frontier)
    q = deque(zip(ys.tolist(), xs.tolist()))
    while q:
        cy, cx = q.popleft()
        if cy > 0 and not out[cy - 1, cx] and weak[cy - 1, cx]:
            out[cy - 1, cx] = True; q.append((cy - 1, cx))
        if cy + 1 < h and not out[cy + 1, cx] and weak[cy + 1, cx]:
            out[cy + 1, cx] = True; q.append((cy + 1, cx))
        if cx > 0 and not out[cy, cx - 1] and weak[cy, cx - 1]:
            out[cy, cx - 1] = True; q.append((cy, cx - 1))
        if cx + 1 < w and not out[cy, cx + 1] and weak[cy, cx + 1]:
            out[cy, cx + 1] = True; q.append((cy, cx + 1))
    return out


# Static grids reused across frames
FX_GRID, FY_GRID = np.meshgrid(np.arange(W, dtype=np.float64), np.arange(H, dtype=np.float64))
ROI_STATIC = (FY_GRID > 255) & (~((FX_GRID > 435) & (FY_GRID > 610)))


def extract_hand_for_frame(
    frame_rgb: np.ndarray,
    pano_rgb_f: np.ndarray,
    H_0_to_t: np.ndarray,
) -> tuple[np.ndarray, tuple[int, int] | None]:
    f_flt = frame_rgb.astype(np.float32)
    H_inv = np.linalg.inv(H_0_to_t)
    H_inv /= H_inv[2, 2]
    px, py = warp_points(H_inv, FX_GRID, FY_GRID)
    ref_raw, val = bilinear_rgb(pano_rgb_f, px - PX_MIN, py - PY_MIN)

    bg_sample = val & (FY_GRID < 240) & (ref_raw.mean(axis=2) > 40.0)
    if int(bg_sample.sum()) < 500:
        bg_sample = val & (FX_GRID > 380) & (FY_GRID < 450) & (ref_raw.mean(axis=2) > 40.0)
    if int(bg_sample.sum()) > 100:
        gain = np.clip(np.median(f_flt[bg_sample] / np.maximum(ref_raw[bg_sample], 1.0), axis=0), 0.72, 1.38)
    else:
        gain = np.ones(3, dtype=np.float32)
    ref_rgb = np.clip(ref_raw * gain[None, None, :], 0.0, 255.0)

    px_i = np.clip(np.round(px - PX_MIN).astype(np.int32), 1, PW - 2)
    py_i = np.clip(np.round(py - PY_MIN).astype(np.int32), 1, PH - 2)
    # Divide small (H, W, 3) frame ONCE instead of multiplying huge (PH, PW, 3) panorama per frame (3x faster!)
    f_uncal = f_flt / gain[None, None, :]
    dmin = np.full((H, W), 1e9, dtype=np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            d = np.mean(np.abs(f_uncal - pano_rgb_f[py_i + dy, px_i + dx]), axis=2)
            dmin = np.minimum(dmin, d)
    dmin *= float(np.mean(gain))
    has_ref = val & (ref_raw.mean(axis=2) > 8.0)

    y_f, cb_f, cr_f = ycbcr(f_flt)
    _, cb_r, cr_r = ycbcr(ref_rgb)
    warm_f = cr_f - cb_f
    d_warm = np.abs(warm_f - (cr_r - cb_r))

    skin = (y_f > 28.0) & (y_f < 192.0) & (cb_f >= 80.0) & (cb_f <= 125.0) & (cr_f >= 134.5) & (cr_f <= 178.0) & (warm_f >= 15.5)
    skin_oop = (y_f > 25.0) & (y_f < 168.0) & (cb_f >= 80.0) & (cb_f <= 122.0) & (cr_f >= 139.0) & (cr_f <= 178.0) & (warm_f >= 21.0) & (FX_GRID < 360)
    skin_sofa_weak = (y_f > 28.0) & (y_f < 185.0) & (cb_f >= 82.0) & (cb_f <= 122.0) & (cr_f >= 137.0) & (cr_f <= 176.0) & (warm_f >= 20.5) & (FX_GRID < 245) & ((dmin > 3.2) | (d_warm > 2.0))

    strong_mask = ROI_STATIC & (
        (has_ref & skin & ((dmin > 24.0) | ((dmin > 12.0) & (d_warm > 6.5))))
        | ((~has_ref) & skin_oop)
    )
    strong_clean = sep_dilate(sep_erode(strong_mask, 1), 1)
    arm_seeds = keep_border_arm(strong_clean)
    if not arm_seeds.any():
        return np.zeros((H, W, 4), dtype=np.uint8), None

    weak_mask = ROI_STATIC & (
        skin_sofa_weak
        | (has_ref & skin & (dmin > 14.0) & (d_warm > 4.5))
        | ((~has_ref) & skin_oop)
    )
    grown = hysteresis_grow(arm_seeds, weak_mask)
    near_hand = sep_dilate(grown, 7)
    spec_skin = ROI_STATIC & near_hand & (y_f > 35.0) & (y_f < 220.0) & (cr_f >= 127.0) & (warm_f >= 6.0) & ((~has_ref) | (dmin > 14.0))
    grown = hysteresis_grow(grown, spec_skin)
    # Close thin 2px specular crevices inside forearm, then fill interior holes cleanly
    closed = sep_erode(sep_dilate(grown, 2), 2)
    hand_comp = fill_interior_holes_bbox(sep_dilate(sep_erode(closed, 1), 1))

    if int(hand_comp.sum()) < 900:
        return np.zeros((H, W, 4), dtype=np.uint8), None

    alpha = np.clip((box_blur_2d(hand_comp.astype(np.float32), r=1) - 0.12) / 0.72, 0.0, 1.0)
    alpha = np.where(hand_comp | (alpha > 0.05), alpha, 0.0)

    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[..., :3] = frame_rgb
    rgba[..., 3] = (alpha * 255.0).astype(np.uint8)

    ys, xs = np.where(hand_comp)
    score = xs.astype(np.float32) * 0.85 + (H - ys.astype(np.float32)) * 1.15
    best_i = int(np.argmax(score))
    tip = (int(xs[best_i]), int(ys[best_i]))
    return rgba, tip


# Worker globals for multiprocessing chunk processing
_G_PANO_F: np.ndarray | None = None
_G_HS: list[np.ndarray] | None = None
_G_MMAP: np.memmap | None = None
MMAP_PATH = PROJ_DIR / "_frames_tmp.mmap"


def _init_worker(pano_path: str, track_path: str, mmap_path: str, n_frames: int) -> None:
    global _G_PANO_F, _G_HS, _G_MMAP
    _G_PANO_F = np.load(pano_path).astype(np.float32)
    track = json.loads(Path(track_path).read_text(encoding="utf-8"))
    _G_HS = [np.array(h, dtype=np.float64) for h in track["homographies"]]
    _G_MMAP = np.memmap(mmap_path, dtype=np.uint8, mode="r", shape=(n_frames, H, W, 3))


def _process_chunk(task: tuple[int, list[int]]) -> tuple[int, bytes, dict[str, list[int] | None]]:
    assert _G_PANO_F is not None and _G_HS is not None and _G_MMAP is not None
    chunk_idx, frame_indices = task
    out_buf = bytearray(len(frame_indices) * H * W * 4)
    stride = H * W * 4
    tips: dict[str, list[int] | None] = {}
    for k, t in enumerate(frame_indices):
        rgba, tip = extract_hand_for_frame(_G_MMAP[t], _G_PANO_F, _G_HS[t])
        tips[str(t)] = list(tip) if tip is not None else None
        out_buf[k * stride : (k + 1) * stride] = rgba.tobytes()
    return chunk_idx, bytes(out_buf), tips


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-only", action="store_true")
    parser.add_argument("--rebuild-pano", action="store_true")
    args = parser.parse_args()

    track = json.loads(TRACK_JSON.read_text(encoding="utf-8"))
    Hs = [np.array(h, dtype=np.float64) for h in track["homographies"]]
    frames = load_rgb_frames()
    pano = build_clean_pano(frames, Hs) if (args.rebuild_pano or not PANO_OUT.is_file()) else np.load(PANO_OUT)
    pano_f = pano.astype(np.float32)

    if args.test_only:
        DEBUG_DIR.mkdir(parents=True, exist_ok=True)
        for f1 in (65, 195, 330, 450, 555, 675, 780):
            t = f1 - 1
            rgba, tip = extract_hand_for_frame(frames[t], pano_f, Hs[t])
            bg = frames[t].astype(np.float32) * 0.35 + np.array([20.0, 90.0, 160.0]) * 0.65
            a = rgba[..., 3:4].astype(np.float32) / 255.0
            vis = np.clip(rgba[..., :3].astype(np.float32) * a + bg * (1.0 - a), 0, 255).astype(np.uint8)
            if tip is not None:
                tx, ty = tip
                vis[max(0, ty - 5) : min(H, ty + 6), max(0, tx - 5) : min(W, tx + 6)] = (0, 255, 100)
            out_p = DEBUG_DIR / f"hand_test_{f1:04d}.png"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", str(out_p)],
                input=vis.tobytes(),
                check=True,
            )
            print(f"frame {f1:04d}: area={(rgba[...,3]>128).sum()}, tip={tip}", flush=True)
        return

    HAND_DIR.mkdir(parents=True, exist_ok=True)
    n_frames = len(frames)
    mm = np.memmap(MMAP_PATH, dtype=np.uint8, mode="w+", shape=(n_frames, H, W, 3))
    mm[:] = frames
    mm.flush()
    del mm, frames

    n_workers = min(8, max(2, os.cpu_count() or 4))
    chunk_size = 24
    chunks = [(idx, list(range(start, min(n_frames, start + chunk_size)))) for idx, start in enumerate(range(0, n_frames, chunk_size))]
    print(f"Extracting {n_frames} RGBA hand mattes using {n_workers} workers ({len(chunks)} chunks)...", flush=True)

    results_by_idx: dict[int, bytes] = {}
    all_tips: dict[str, list[int] | None] = {}
    try:
        with concurrent.futures.ProcessPoolExecutor(
            max_workers=n_workers,
            initializer=_init_worker,
            initargs=(str(PANO_OUT), str(TRACK_JSON), str(MMAP_PATH), n_frames),
        ) as pool:
            for chunk_idx, raw_rgba, chunk_tips in pool.map(_process_chunk, chunks):
                results_by_idx[chunk_idx] = raw_rgba
                all_tips.update(chunk_tips)
                done = sum(len(c[1]) for idx, c in enumerate(chunks) if idx in results_by_idx)
                if chunk_idx % 4 == 0 or done == n_frames:
                    print(f"[hand] extracted {done}/{n_frames}", flush=True)
    finally:
        if MMAP_PATH.exists():
            MMAP_PATH.unlink()

    # Stream ordered chunks into a single fast ffmpeg PNG encoder
    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
            str(HAND_DIR / "hand_%04d.png"),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None
    for idx in range(len(chunks)):
        proc.stdin.write(results_by_idx.pop(idx))
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg hand PNG writer exited with {rc}")

    # Also save test visualization PNGs for the 7 main keyframes directly from hand_rgba
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    raw_vid = load_rgb_frames()
    for f1 in (65, 195, 330, 450, 555, 675, 780):
        t = f1 - 1
        cmd = ["ffmpeg", "-v", "error", "-i", str(HAND_DIR / f"hand_{f1:04d}.png"), "-f", "rawvideo", "-pix_fmt", "rgba", "-"]
        rgba = np.frombuffer(subprocess.check_output(cmd), dtype=np.uint8).reshape((H, W, 4))
        bg = raw_vid[t].astype(np.float32) * 0.35 + np.array([20.0, 90.0, 160.0]) * 0.65
        a = rgba[..., 3:4].astype(np.float32) / 255.0
        vis = np.clip(rgba[..., :3].astype(np.float32) * a + bg * (1.0 - a), 0, 255).astype(np.uint8)
        tip = all_tips.get(str(t))
        if tip is not None:
            tx, ty = tip
            vis[max(0, ty - 5) : min(H, ty + 6), max(0, tx - 5) : min(W, tx + 6)] = (0, 255, 100)
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", str(DEBUG_DIR / f"hand_test_{f1:04d}.png")],
            input=vis.tobytes(),
            check=True,
        )

    ordered_tips = {str(t): all_tips[str(t)] for t in range(n_frames)}
    FINGER_JSON.write_text(json.dumps(ordered_tips), encoding="utf-8")
    print(f"Saved {FINGER_JSON}", flush=True)


if __name__ == "__main__":
    main()
