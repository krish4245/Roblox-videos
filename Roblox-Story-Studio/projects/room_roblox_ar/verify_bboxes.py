"""Project 3D wireframe bounding boxes of all room objects onto key frames (0001, 0330, 0555, 0780)
using camera_calib.json + camera_track.json to verify 1:1 coverage BEFORE full Blender scene build.
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np

PROJ_DIR = Path(__file__).resolve().parent
CALIB = json.loads((PROJ_DIR / "camera_calib.json").read_text(encoding="utf-8"))
TRACK = json.loads((PROJ_DIR / "camera_track.json").read_text(encoding="utf-8"))
OUT_DIR = PROJ_DIR / "calib_debug"
W, H = CALIB["width"], CALIB["height"]
F_PX = float(CALIB["f_px"])
CAM_POS = np.array(CALIB["cam_pos"], dtype=np.float64)
R0_CW = np.array(CALIB["R0_cw"], dtype=np.float64)
HS = [np.array(h, dtype=np.float64) for h in TRACK["homographies"]]

# Tuned to hug room landmarks seamlessly with generous 3-5% cover margin:
BOXES = {
    "sofa": ((-3.55, -2.14), (-4.05, -1.15), (0.0, 0.90), (255, 160, 40)),
    "coffee_table": ((-2.22, -1.48), (-2.42, -1.32), (0.0, 0.50), (60, 220, 255)),
    "diwan": ((-0.80, 0.02), (-3.25, -1.00), (0.0, 0.56), (100, 255, 100)),
    "armchair": ((-0.82, 0.02), (-1.00, 0.0), (0.0, 0.88), (255, 100, 200)),
    "curtains": ((-3.55, 0.02), (-0.12, 0.08), (0.0, 2.38), (255, 240, 60)),
    "chair": ((-0.80, -0.05), (-4.38, -3.55), (0.0, 1.06), (120, 140, 255)),
    "desk": ((-0.12, 0.72), (-5.35, -3.85), (0.0, 0.78), (255, 80, 80)),
    "right_wall": ((0.0, 0.04), (-5.50, 0.08), (0.0, 2.95), (200, 200, 200)),
}


def cam_pose_for_frame(t: int) -> np.ndarray:
    K = np.array([[F_PX, 0.0, W * 0.5], [0.0, F_PX, H * 0.5], [0.0, 0.0, 1.0]])
    M = np.linalg.inv(K) @ HS[t] @ K
    U, _, Vt = np.linalg.svd(M)
    R_rel = U @ Vt
    if np.linalg.det(R_rel) < 0:
        R_rel = -R_rel
    return R_rel @ R0_CW


def proj_pts(pts: np.ndarray, Rt: np.ndarray) -> np.ndarray:
    pc = (Rt @ (pts - CAM_POS).T).T
    z = pc[:, 2]
    # clip behind camera
    z_safe = np.where(z > 0.05, z, 0.05)
    u = F_PX * (pc[:, 0] / z_safe) + W * 0.5
    v = F_PX * (pc[:, 1] / z_safe) + H * 0.5
    return np.column_stack([u, v, z])


def draw_seg(img: np.ndarray, p0: np.ndarray, p1: np.ndarray, col: tuple[int, int, int]) -> None:
    if p0[2] < 0.08 or p1[2] < 0.08:
        return
    steps = max(2, min(3000, int(math.hypot(float(p1[0] - p0[0]), float(p1[1] - p0[1])))))
    ts = np.linspace(0.0, 1.0, steps)
    xs = np.round(p0[0] * (1 - ts) + p1[0] * ts).astype(np.int32)
    ys = np.round(p0[1] * (1 - ts) + p1[1] * ts).astype(np.int32)
    m = (xs >= 1) & (xs < W - 1) & (ys >= 1) & (ys < H - 1)
    for dy in (-1, 0, 1):
        img[ys[m] + dy, xs[m]] = col


EDGES = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]


def main() -> None:
    for f1 in (1, 330, 555, 780):
        t = f1 - 1
        img = np.frombuffer(
            subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(PROJ_DIR / f"all_frames/frame_{f1:04d}.png"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]),
            dtype=np.uint8,
        ).reshape((H, W, 3)).copy()
        Rt = cam_pose_for_frame(t)
        for name, ((x0, x1), (y0, y1), (z0, z1), col) in BOXES.items():
            corners = np.array([
                [x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],
                [x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1],
            ], dtype=np.float64)
            uvz = proj_pts(corners, Rt)
            for a, b in EDGES:
                draw_seg(img, uvz[a], uvz[b], col)
        out_p = OUT_DIR / f"bbox_verify_{f1:04d}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", str(out_p)],
            input=img.tobytes(),
            check=True,
        )
        print(f"Wrote {out_p}")


if __name__ == "__main__":
    main()
