"""Ultra-fast room camera homography tracker using FFT global shift + Pyramid Lucas-Kanade in numpy."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

PROJ_DIR = Path(__file__).resolve().parent
VIDEO_PATH = PROJ_DIR / "input_room.mp4"
TRACK_OUT = PROJ_DIR / "camera_track.json"

W, H = 576, 1024


def load_gray_frames(video_path: Path, w: int, h: int) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error", "-i", str(video_path), "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.check_output(cmd)
    n_frames = len(raw) // (w * h)
    return np.frombuffer(raw[: n_frames * w * h], dtype=np.uint8).reshape((n_frames, h, w)).astype(np.float32)


def detect_corners(img: np.ndarray, mask: np.ndarray, max_pts: int = 64, min_dist: int = 24) -> np.ndarray:
    gy, gx = np.gradient(img)
    ix2, iy2, ixy = gx * gx, gy * gy, gx * gy

    def box5(a: np.ndarray) -> np.ndarray:
        s = np.zeros_like(a)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                s[2:-2, 2:-2] += a[2 + dy : a.shape[0] - 2 + dy, 2 + dx : a.shape[1] - 2 + dx]
        return s

    sxx, syy, sxy = box5(ix2), box5(iy2), box5(ixy)
    det = sxx * syy - sxy * sxy
    tr = sxx + syy
    score = (det - 0.04 * tr * tr) * mask
    thr = np.percentile(score[mask > 0], 96.5)
    ys, xs = np.where(score > thr)
    order = np.argsort(-score[ys, xs])
    pts: list[tuple[float, float]] = []
    for idx in order:
        x, y = float(xs[idx]), float(ys[idx])
        if x < 26 or x > img.shape[1] - 27 or y < 26 or y > img.shape[0] - 27:
            continue
        if all((x - px) ** 2 + (y - py) ** 2 >= min_dist**2 for px, py in pts):
            pts.append((x, y))
            if len(pts) >= max_pts:
                break
    return np.array(pts, dtype=np.float64)


def fft_shift(img1: np.ndarray, img2: np.ndarray) -> tuple[float, float]:
    """Sub-millisecond global translation via phase correlation on static mid-band."""
    p1 = img1[160:600:2, 40:540:2]
    p2 = img2[160:600:2, 40:540:2]
    p1 = p1 - p1.mean()
    p2 = p2 - p2.mean()
    f1 = np.fft.rfft2(p1)
    f2 = np.fft.rfft2(p2)
    cc = f2 * np.conj(f1)
    cc /= np.abs(cc) + 1e-8
    corr = np.fft.irfft2(cc, s=p1.shape)
    by, bx = np.unravel_index(np.argmax(corr), corr.shape)
    ch, cw = p1.shape
    dy = by if by <= ch // 2 else by - ch
    dx = bx if bx <= cw // 2 else bx - cw
    return float(dx * 2.0), float(dy * 2.0)


def bilinear_sample(img: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    h, w = img.shape
    xc = np.clip(xs, 0.0, w - 1.001)
    yc = np.clip(ys, 0.0, h - 1.001)
    x0 = xc.astype(np.int32)
    y0 = yc.astype(np.int32)
    wx = xc - x0
    wy = yc - y0
    return (
        img[y0, x0] * (1 - wx) * (1 - wy)
        + img[y0, x0 + 1] * wx * (1 - wy)
        + img[y0 + 1, x0] * (1 - wx) * wy
        + img[y0 + 1, x0 + 1] * wx * wy
    )


def track_lk(
    img1: np.ndarray,
    gx1: np.ndarray,
    gy1: np.ndarray,
    img2: np.ndarray,
    pts: np.ndarray,
    init_shift: tuple[float, float],
    half_win: int = 8,
    iters: int = 8,
) -> tuple[np.ndarray, np.ndarray]:
    """Iterative inverse-compositional Lucas-Kanade on vectorized patch batch."""
    n = len(pts)
    off = np.arange(-half_win, half_win + 1, dtype=np.float64)
    ox, oy = np.meshgrid(off, off)  # (sw, sw)
    sw = 2 * half_win + 1
    px_grid = pts[:, 0:1, None] + ox[None, :, :]  # (n, sw, sw)
    py_grid = pts[:, 1:2, None] + oy[None, :, :]

    I1 = bilinear_sample(img1, px_grid, py_grid)
    Ix = bilinear_sample(gx1, px_grid, py_grid)
    Iy = bilinear_sample(gy1, px_grid, py_grid)

    Axx = np.sum(Ix * Ix, axis=(1, 2))
    Ayy = np.sum(Iy * Iy, axis=(1, 2))
    Axy = np.sum(Ix * Iy, axis=(1, 2))
    det = Axx * Ayy - Axy * Axy

    disp = np.tile(np.array(init_shift, dtype=np.float64), (n, 1))
    valid = det > 1e3

    for _ in range(iters):
        qx = px_grid + disp[:, 0:1, None]
        qy = py_grid + disp[:, 1:2, None]
        I2 = bilinear_sample(img2, qx, qy)
        It = I2 - I1
        bx = -np.sum(Ix * It, axis=(1, 2))
        by = -np.sum(Iy * It, axis=(1, 2))
        vx = np.where(valid, (Ayy * bx - Axy * by) / (det + 1e-8), 0.0)
        vy = np.where(valid, (Axx * by - Axy * bx) / (det + 1e-8), 0.0)
        disp[:, 0] += np.clip(vx, -4.0, 4.0)
        disp[:, 1] += np.clip(vy, -4.0, 4.0)

    # Photometric consistency check (reject occluded points e.g. hand crossing!)
    qx = px_grid + disp[:, 0:1, None]
    qy = py_grid + disp[:, 1:2, None]
    I2_final = bilinear_sample(img2, qx, qy)
    in_bounds = (
        (pts[:, 0] + disp[:, 0] > half_win + 2)
        & (pts[:, 0] + disp[:, 0] < img2.shape[1] - half_win - 2)
        & (pts[:, 1] + disp[:, 1] > half_win + 2)
        & (pts[:, 1] + disp[:, 1] < img2.shape[0] - half_win - 2)
    )
    mad = np.mean(np.abs(I2_final - I1), axis=(1, 2))
    ok = valid & in_bounds & (mad < 18.0)
    return pts + disp, ok


def dlt_homography(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    def norm_pts(p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        mu = p.mean(axis=0)
        dist = np.sqrt(np.mean(np.sum((p - mu) ** 2, axis=1))) + 1e-8
        s = np.sqrt(2.0) / dist
        T = np.array([[s, 0.0, -s * mu[0]], [0.0, s, -s * mu[1]], [0.0, 0.0, 1.0]])
        ph = (T @ np.column_stack([p, np.ones(len(p))]).T).T
        return ph, T

    p1, T1 = norm_pts(src)
    p2, T2 = norm_pts(dst)
    A = []
    for (x1, y1, _), (x2, y2, _) in zip(p1, p2):
        A.append([-x1, -y1, -1.0, 0.0, 0.0, 0.0, x2 * x1, x2 * y1, x2])
        A.append([0.0, 0.0, 0.0, -x1, -y1, -1.0, y2 * x1, y2 * y1, y2])
    _, _, Vt = np.linalg.svd(np.array(A, dtype=np.float64))
    H = np.linalg.inv(T2) @ Vt[-1].reshape(3, 3) @ T1
    return H / (H[2, 2] + 1e-12)


def ransac_homography(src: np.ndarray, dst: np.ndarray, iters: int = 250, thresh: float = 1.6) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(42)
    n = len(src)
    best_H = np.eye(3)
    best_inliers = np.zeros(n, dtype=bool)
    if n < 8:
        return best_H, best_inliers
    src_h = np.column_stack([src, np.ones(n)])
    for _ in range(iters):
        idx = rng.choice(n, size=4, replace=False)
        Hm = dlt_homography(src[idx], dst[idx])
        proj = (Hm @ src_h.T).T
        err = np.linalg.norm(proj[:, :2] / (proj[:, 2:3] + 1e-12) - dst, axis=1)
        inl = err < thresh
        if int(inl.sum()) > int(best_inliers.sum()):
            best_inliers = inl
            best_H = Hm
    if int(best_inliers.sum()) >= 8:
        best_H = dlt_homography(src[best_inliers], dst[best_inliers])
    return best_H, best_inliers


def main() -> None:
    print("Loading 829 grayscale frames...", flush=True)
    frames = load_gray_frames(VIDEO_PATH, W, H)
    n = len(frames)
    print(f"Loaded {frames.shape}", flush=True)

    static_mask = np.zeros((H, W), dtype=np.float32)
    static_mask[170:620, 28:W - 28] = 1.0
    static_mask[620:910, 285:W - 28] = 1.0

    H_ref_to_t: list[np.ndarray] = [np.eye(3, dtype=np.float64) for _ in range(n)]
    errs: list[float] = [0.0]

    anchor_idx = 0
    anchor_pts = detect_corners(frames[0], static_mask, max_pts=72, min_dist=24)
    gy_a, gx_a = np.gradient(frames[0])
    prev_shift = (0.0, 0.0)

    for t in range(1, n):
        if abs(prev_shift[0]) > 48.0 or abs(prev_shift[1]) > 32.0:
            anchor_idx = t - 1
            anchor_pts = detect_corners(frames[anchor_idx], static_mask, max_pts=72, min_dist=24)
            gy_a, gx_a = np.gradient(frames[anchor_idx])
            prev_shift = (0.0, 0.0)
            print(f"[track] switched anchor -> frame {anchor_idx}", flush=True)

        dx_step, dy_step = fft_shift(frames[t - 1], frames[t])
        init_s = (prev_shift[0] + dx_step, prev_shift[1] + dy_step)

        dst_pts, ok = track_lk(frames[anchor_idx], gx_a, gy_a, frames[t], anchor_pts, init_s, half_win=9, iters=10)
        valid_src = anchor_pts[ok]
        valid_dst = dst_pts[ok]

        Hm, inl = ransac_homography(valid_src, valid_dst, iters=250, thresh=1.5)
        n_inl = int(inl.sum())
        if n_inl >= 8:
            src_h = np.column_stack([valid_src[inl], np.ones(n_inl)])
            proj = (Hm @ src_h.T).T
            med_err = float(np.median(np.linalg.norm(proj[:, :2] / proj[:, 2:3] - valid_dst[inl], axis=1)))
            H_ref_to_t[t] = Hm @ H_ref_to_t[anchor_idx]
            H_ref_to_t[t] /= H_ref_to_t[t][2, 2]
            prev_shift = (
                float(np.median(valid_dst[inl, 0] - valid_src[inl, 0])),
                float(np.median(valid_dst[inl, 1] - valid_src[inl, 1])),
            )
        else:
            med_err = 99.0
            H_ref_to_t[t] = H_ref_to_t[t - 1].copy()

        errs.append(med_err)
        if t % 100 == 0 or t == n - 1 or med_err > 1.5:
            print(f"frame {t:04d}: inliers={n_inl}/{len(valid_src)} med_err={med_err:.2f}px shift=({prev_shift[0]:+.1f},{prev_shift[1]:+.1f})", flush=True)

    out_data = {
        "width": W,
        "height": H,
        "n_frames": n,
        "median_error_px": float(np.median(errs)),
        "max_error_px": float(np.max(errs)),
        "homographies": [h.tolist() for h in H_ref_to_t],
    }
    TRACK_OUT.write_text(json.dumps(out_data), encoding="utf-8")
    print(f"Saved {TRACK_OUT} | median_err={out_data['median_error_px']:.3f}px max_err={out_data['max_error_px']:.3f}px", flush=True)


if __name__ == "__main__":
    main()
