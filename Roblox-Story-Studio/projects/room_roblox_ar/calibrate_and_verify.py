"""Solve exact 3D room camera pose from orthogonal room vanishing points + vertical room corner,
and verify 3D wall/floor/ceiling lock across frames 0001, 0330, and 0780.
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import numpy as np

PROJ_DIR = Path(__file__).resolve().parent
TRACK_JSON = PROJ_DIR / "camera_track.json"
FRAMES_DIR = PROJ_DIR / "all_frames"
OUT_DIR = PROJ_DIR / "calib_debug"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H = 576, 1024
ROOM_HEIGHT_M = 2.95  # Standard apartment ceiling height (scales all furniture proportionally)


def line_inter(p1: tuple[float, float], p2: tuple[float, float], p3: tuple[float, float], p4: tuple[float, float]) -> np.ndarray:
    A = np.array([[p2[1] - p1[1], p1[0] - p2[0]], [p4[1] - p3[1], p3[0] - p4[0]]], dtype=np.float64)
    b = np.array([A[0, 0] * p1[0] + A[0, 1] * p1[1], A[1, 0] * p3[0] + A[1, 1] * p3[1]], dtype=np.float64)
    return np.linalg.solve(A, b)


def solve_room_camera() -> tuple[float, np.ndarray, np.ndarray]:
    cx, cy = W * 0.5, H * 0.5

    # Two orthogonal horizontal vanishing points from room architecture in frame_0001:
    # +X_room: across back ceiling seam & back curtain floor rail (left -> right)
    vp_x = line_inter((0.0, 165.0), (332.0, 198.0), (0.0, 625.0), (225.0, 595.0))
    # +Y_room: along right wall ceiling seam & doorway-aligned right wall floor line (332,462)->(628,647)
    vp_y = line_inter((332.0, 198.0), (576.0, 86.0), (332.0, 462.0), (628.0, 647.0))

    dot_xy = (vp_x[0] - cx) * (vp_y[0] - cx) + (vp_x[1] - cy) * (vp_y[1] - cy)
    f_px = math.sqrt(max(10000.0, -dot_xy))

    v1 = np.array([vp_x[0] - cx, vp_x[1] - cy, f_px], dtype=np.float64)
    r1 = v1 / np.linalg.norm(v1)
    v2 = np.array([vp_y[0] - cx, vp_y[1] - cy, f_px], dtype=np.float64)
    r2 = v2 / np.linalg.norm(v2)
    r3 = -np.cross(r1, r2)
    if r3[1] > 0:
        r3 = -r3
    U, _, Vt = np.linalg.svd(np.column_stack([r1, r2, r3]))
    R_cw = U @ Vt
    if np.linalg.det(R_cw) < 0:
        U[:, -1] *= -1
        R_cw = U @ Vt

    # Origin (0, 0, 0) = True Back-Right Floor Corner behind armchair!
    # Anchor points:
    #   (0, 0, ROOM_HEIGHT_M) -> (332, 198)
    #   (0, 0, 0)             -> (330, 464)
    pts_3d = np.array([[0.0, 0.0, ROOM_HEIGHT_M], [0.0, 0.0, 0.0]], dtype=np.float64)
    pts_uv = np.array([[332.0, 198.0], [330.0, 464.0]], dtype=np.float64)

    A_t, b_t = [], []
    for pw, (u, v) in zip(pts_3d, pts_uv):
        rp = R_cw @ pw
        un, vn = (u - cx) / f_px, (v - cy) / f_px
        A_t.append([1.0, 0.0, -un])
        b_t.append(un * rp[2] - rp[0])
        A_t.append([0.0, 1.0, -vn])
        b_t.append(vn * rp[2] - rp[1])
    t_opt, _, _, _ = np.linalg.lstsq(np.array(A_t), np.array(b_t), rcond=None)
    cam_pos = -(R_cw.T @ t_opt)

    # Refine 6-DOF pose + focal length jointly against the doorway jamb (from frame_0780) & ceiling corners
    track = json.loads(TRACK_JSON.read_text(encoding="utf-8"))
    H779_inv = np.linalg.inv(np.array(track["homographies"][779], dtype=np.float64))
    dt_v = H779_inv @ np.array([479.0, 200.0, 1.0])
    db_v = H779_inv @ np.array([430.0, 562.0, 1.0])
    dt_f0 = dt_v[:2] / dt_v[2]
    db_f0 = db_v[:2] / db_v[2]
    R_base = R_cw.copy()

    def _proj1(pt3: list[float], f_val: float, cp_val: np.ndarray, R_val: np.ndarray) -> np.ndarray:
        pc = R_val @ (np.array(pt3, dtype=np.float64) - cp_val)
        return np.array([f_val * pc[0] / pc[2] + cx, f_val * pc[1] / pc[2] + cy])

    def _ldist(pt2: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
        ab = b - a
        return float(abs(ab[0] * (pt2[1] - a[1]) - ab[1] * (pt2[0] - a[0])) / np.linalg.norm(ab))

    def _loss(vec: np.ndarray) -> np.ndarray:
        rx, ry, rz, fv, cxp, cyp, czp, y_d, z_d = vec
        Kr = np.array([[0.0, -rz, ry], [rz, 0.0, -rx], [-ry, rx, 0.0]])
        Ur, _, Vtr = np.linalg.svd(np.eye(3) + Kr)
        R_v = (Ur @ Vtr) @ R_base
        cp_v = np.array([cxp, cyp, czp])
        errs: list[float] = []
        errs.extend(((_proj1([0.0, 0.0, ROOM_HEIGHT_M], fv, cp_v, R_v) - [332.0, 198.0]) * 2.0).tolist())
        errs.extend(((_proj1([0.0, 0.0, 0.0], fv, cp_v, R_v) - [330.0, 468.0]) * 2.0).tolist())
        errs.extend(((_proj1([0.0, y_d, 0.0], fv, cp_v, R_v) - db_f0) * 2.0).tolist())
        errs.extend(((_proj1([0.0, y_d, z_d], fv, cp_v, R_v) - dt_f0) * 2.0).tolist())
        errs.append(_ldist(_proj1([-3.5, 0.0, ROOM_HEIGHT_M], fv, cp_v, R_v), np.array([332.0, 198.0]), np.array([0.0, 165.0])) * 2.0)
        errs.append(_ldist(_proj1([-3.5, 0.0, 0.0], fv, cp_v, R_v), np.array([330.0, 468.0]), np.array([0.0, 502.0])) * 1.5)
        errs.append(_ldist(_proj1([0.0, -2.5, ROOM_HEIGHT_M], fv, cp_v, R_v), np.array([332.0, 198.0]), np.array([576.0, 86.0])) * 2.0)
        errs.append((z_d - 2.13) * 1.5)
        return np.array(errs, dtype=np.float64)

    x_opt = np.array([0.0, 0.0, 0.0, f_px, cam_pos[0], cam_pos[1], cam_pos[2], -4.0, 2.13], dtype=np.float64)
    for _ in range(45):
        r0_v = _loss(x_opt)
        J = np.zeros((len(r0_v), len(x_opt)), dtype=np.float64)
        for j in range(len(x_opt)):
            dx = np.zeros_like(x_opt)
            dx[j] = 1e-5
            J[:, j] = (_loss(x_opt + dx) - r0_v) / 1e-5
        step = -np.linalg.lstsq(J.T @ J + 1e-2 * np.eye(len(x_opt)), J.T @ r0_v, rcond=None)[0]
        x_opt += 0.5 * step

    rx, ry, rz, f_px, cxp, cyp, czp, _, _ = x_opt
    Kr = np.array([[0.0, -rz, ry], [rz, 0.0, -rx], [-ry, rx, 0.0]])
    Ur, _, Vtr = np.linalg.svd(np.eye(3) + Kr)
    R_cw = (Ur @ Vtr) @ R_base
    if np.linalg.det(R_cw) < 0:
        R_cw = -R_cw
    cam_pos = np.array([cxp, cyp, czp], dtype=np.float64)

    print(f"Room camera solved: f_px={f_px:.2f} (35mm_eq={f_px/H*36:.1f}mm)")
    print(f"  cam_pos relative to back-right corner = {np.round(cam_pos, 3)} m")
    return float(f_px), cam_pos, R_cw


def project_pts(pts_3d: np.ndarray, f_px: float, cam_pos: np.ndarray, R_cw: np.ndarray) -> np.ndarray:
    p_cam = (R_cw @ (pts_3d - cam_pos).T).T
    z = np.maximum(0.05, p_cam[:, 2])
    u = f_px * (p_cam[:, 0] / z) + W * 0.5
    v = f_px * (p_cam[:, 1] / z) + H * 0.5
    return np.column_stack([u, v])


def _load_rgb(path: Path) -> np.ndarray:
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
    return np.frombuffer(raw, dtype=np.uint8).reshape((H, W, 3)).copy()


def _save_png(arr: np.ndarray, path: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", str(path)],
        input=arr.tobytes(),
        check=True,
    )


def _draw_line(img: np.ndarray, p0: np.ndarray, p1: np.ndarray, col: tuple[int, int, int]) -> None:
    steps = max(2, int(math.hypot(float(p1[0] - p0[0]), float(p1[1] - p0[1]))))
    if steps > 5000:
        return
    ts = np.linspace(0.0, 1.0, steps)
    xs = np.round(p0[0] * (1 - ts) + p1[0] * ts).astype(np.int32)
    ys = np.round(p0[1] * (1 - ts) + p1[1] * ts).astype(np.int32)
    m = (xs >= 1) & (xs < W - 1) & (ys >= 1) & (ys < H - 1)
    for dy in (-1, 0, 1):
        img[ys[m] + dy, xs[m]] = col


def main() -> None:
    f_px, cam_pos, R0_cw = solve_room_camera()
    track = json.loads(TRACK_JSON.read_text(encoding="utf-8"))
    Hs = [np.array(h, dtype=np.float64) for h in track["homographies"]]
    K = np.array([[f_px, 0.0, W * 0.5], [0.0, f_px, H * 0.5], [0.0, 0.0, 1.0]])
    K_inv = np.linalg.inv(K)

    for t in (0, 329, 779):
        img = _load_rgb(FRAMES_DIR / f"frame_{t+1:04d}.png")
        M = K_inv @ Hs[t] @ K
        U, _, Vt = np.linalg.svd(M)
        R_rel = U @ Vt
        if np.linalg.det(R_rel) < 0:
            R_rel = -R_rel
        Rt_cw = R_rel @ R0_cw

        # Draw 0.5m room coordinate wireframe on floor Z=0 (-3.5..0 x -6.0..0) + back/right wall ceiling edges
        for x in np.arange(-3.5, 0.01, 0.5):
            uv = project_pts(np.array([[x, 0.0, 0.0], [x, -5.5, 0.0]]), f_px, cam_pos, Rt_cw)
            _draw_line(img, uv[0], uv[1], (0, 255, 160) if abs(x) < 0.05 else (0, 180, 120))
        for y in np.arange(-5.5, 0.01, 0.5):
            uv = project_pts(np.array([[-3.5, y, 0.0], [0.0, y, 0.0]]), f_px, cam_pos, Rt_cw)
            _draw_line(img, uv[0], uv[1], (0, 255, 160) if abs(y) < 0.05 else (0, 180, 120))

        # Draw room ceiling & vertical corner seams (MAGENTA)
        wall_edges = [
            ([0.0, 0.0, 0.0], [0.0, 0.0, ROOM_HEIGHT_M]),
            ([0.0, 0.0, ROOM_HEIGHT_M], [-3.5, 0.0, ROOM_HEIGHT_M]),
            ([0.0, 0.0, ROOM_HEIGHT_M], [0.0, -5.5, ROOM_HEIGHT_M]),
            ([0.0, 0.0, 0.0], [-3.5, 0.0, 0.0]),
            ([0.0, 0.0, 0.0], [0.0, -5.5, 0.0]),
        ]
        for a, b in wall_edges:
            uv = project_pts(np.array([a, b]), f_px, cam_pos, Rt_cw)
            _draw_line(img, uv[0], uv[1], (255, 60, 220))

        out_p = OUT_DIR / f"grid_verify_{t+1:04d}.png"
        _save_png(img, out_p)
        print(f"Wrote {out_p}")

    calib_data = {
        "width": W,
        "height": H,
        "f_px": f_px,
        "room_height_m": ROOM_HEIGHT_M,
        "cam_pos": cam_pos.tolist(),
        "R0_cw": R0_cw.tolist(),
    }
    (PROJ_DIR / "camera_calib.json").write_text(json.dumps(calib_data, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
