"""Damped spring physics, full-body path locomotion, and Bounce R6 animation solver."""

from __future__ import annotations

import math


# Measured spring specs: (period_sec, damping_zeta, launch_kick)
SPRING_SPECS: dict[str, tuple[float, float, float]] = {
    "light": (1.0 / 6.5, 0.70, 1.0),
    "std": (5.0 / 30.0, 0.45, 0.0),
    "pop": (1.0 / 3.2, 0.55, 1.8),
    "heavy": (1.0 / 2.17, 1.28, 4.55),
}


def simulate_spring_channel(
    targets: list[tuple[float, float]],
    fps: int,
    frame_count: int,
    period_sec: float = 5.0 / 30.0,
    zeta: float = 0.45,
    kick: float = 0.0,
    lag_sec: float = 0.0,
) -> list[float]:
    """Simulate a 480 Hz semi-implicit Euler damped spring chasing piecewise target poses."""
    if frame_count <= 0:
        return []
    if not targets:
        return [0.0] * frame_count

    targets = sorted(targets, key=lambda kv: kv[0])
    w = (2.0 * math.pi) / max(0.03, period_sec)
    substeps_hz = 480.0
    dt = 1.0 / substeps_hz

    def _sample_target(t: float) -> float:
        ts = t - lag_sec
        if ts <= targets[0][0]:
            return targets[0][1]
        if ts >= targets[-1][0]:
            return targets[-1][1]
        for i in range(len(targets) - 1):
            t0, v0 = targets[i]
            t1, v1 = targets[i + 1]
            if t0 <= ts <= t1:
                u = (ts - t0) / max(1e-6, t1 - t0)
                smooth = u * u * (3.0 - 2.0 * u)
                return v0 + (v1 - v0) * smooth
        return targets[-1][1]

    x = targets[0][1]
    v = 0.0
    prev_target = x
    out: list[float] = []
    sim_t = 0.0

    for frame_idx in range(frame_count):
        target_t = frame_idx / float(max(1, fps))
        while sim_t < target_t + 1e-6:
            tgt = _sample_target(sim_t)
            delta = tgt - prev_target
            if abs(delta) > 1e-4 and kick > 0.0:
                v += kick * w * delta * 0.12
            prev_target = tgt
            acc = (w * w) * (tgt - x) - 2.0 * zeta * w * v
            v += acc * dt
            x += v * dt
            sim_t += dt
        out.append(round(x, 4))
    return out


def _unwrap_angles_deg(angles: list[float]) -> list[float]:
    if not angles:
        return []
    out = [angles[0]]
    for a in angles[1:]:
        prev = out[-1]
        diff = ((a - prev + 180.0) % 360.0) - 180.0
        out.append(prev + diff)
    return out


def build_path_locomotion_tracks(
    waypoints: list[tuple[float, float]],
    fps: int,
    frame_count: int,
    mode: str = "walk",
    phase_offset: float = 0.0,
    speed_mult: float = 1.0,
) -> dict[str, list[float]]:
    """Compute zero-slide full-body locomotion tracks along a 2D waypoint path."""
    if frame_count <= 0:
        return {}
    if len(waypoints) < 2:
        return build_actor_spring_tracks(mode, fps=fps, frame_count=frame_count)

    seg_lens: list[float] = []
    cum_len = [0.0]
    for (x0, y0), (x1, y1) in zip(waypoints, waypoints[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        seg_lens.append(max(1e-4, d))
        cum_len.append(cum_len[-1] + max(1e-4, d))
    total_dist = max(1e-4, cum_len[-1])

    is_run = mode == "run"
    is_zombie = mode == "zombie_march"
    is_enter = mode == "enter_building"
    stride_len = 1.85 if is_run else (1.05 if is_zombie else 1.42)
    leg_amp = 56.0 if is_run else (24.0 if is_zombie else 42.0)
    arm_amp = 50.0 if is_run else (10.0 if is_zombie else 36.0)
    bob_amp = 0.12 if is_run else (0.04 if is_zombie else 0.075)
    lean_deg = 14.0 if is_run else (6.0 if is_zombie else 6.5)

    rx_list: list[float] = []
    ry_list: list[float] = []
    rz_list: list[float] = []
    yaw_raw: list[float] = []
    tp_list: list[float] = []
    tr_list: list[float] = []
    ty_list: list[float] = []
    hn_list: list[float] = []
    ht_list: list[float] = []
    la_sw: list[float] = []
    ra_sw: list[float] = []
    la_rs: list[float] = []
    ra_rs: list[float] = []
    ll_sw: list[float] = []
    rl_sw: list[float] = []

    total_frames = max(1, frame_count - 1)
    for i in range(frame_count):
        u = i / total_frames
        # For enter_building: walk to door (0..0.44), pause & reach handle (0.44..0.60), step inside (0.60..1.0)
        if is_enter:
            if u < 0.44:
                path_u = (u / 0.44) * 0.65
                moving = True
                reaching = False
            elif u < 0.60:
                path_u = 0.65
                moving = False
                reaching = True
            else:
                path_u = 0.65 + ((u - 0.60) / 0.40) * 0.35
                moving = True
                reaching = False
        else:
            path_u = min(1.0, u * speed_mult)
            moving = path_u < 0.999
            reaching = False

        dist_now = path_u * total_dist
        seg_idx = 0
        for si in range(len(seg_lens)):
            if dist_now <= cum_len[si + 1] or si == len(seg_lens) - 1:
                seg_idx = si
                break
        x0, y0 = waypoints[seg_idx]
        x1, y1 = waypoints[seg_idx + 1]
        local_u = (dist_now - cum_len[seg_idx]) / seg_lens[seg_idx]
        local_u = max(0.0, min(1.0, local_u))

        px = x0 + (x1 - x0) * local_u
        py = y0 + (y1 - y0) * local_u
        dx, dy = x1 - x0, y1 - y0
        heading = math.degrees(math.atan2(dx, -dy)) if (abs(dx) + abs(dy) > 1e-4) else 0.0

        phase = phase_offset + (2.0 * math.pi * dist_now) / stride_len
        s = math.sin(phase) if moving else 0.0
        c2 = abs(math.sin(phase)) if moving else 0.0

        rx_list.append(round(px, 4))
        ry_list.append(round(py, 4))
        rz_list.append(round(bob_amp * c2, 4))
        yaw_raw.append(round(heading, 3))
        tp_list.append(round(lean_deg if moving else 8.0 if reaching else 2.0, 3))
        tr_list.append(round(s * 3.5, 3))
        ty_list.append(round(s * 6.0, 3))
        hn_list.append(round(-4.0 if is_run else (math.sin(u * 6.0 + phase_offset) * 5.0), 3))
        ht_list.append(round(math.sin(u * 4.0 + phase_offset) * 8.0 if not is_zombie else 0.0, 3))

        if is_zombie:
            la_sw.append(74.0)
            ra_sw.append(74.0)
        elif reaching:
            reach_p = math.sin(((u - 0.44) / 0.16) * math.pi)
            la_sw.append(-8.0)
            ra_sw.append(round(92.0 * max(0.2, reach_p), 3))
        else:
            la_sw.append(round(-s * arm_amp, 3))
            ra_sw.append(round(s * arm_amp, 3))

        la_rs.append(-4.0)
        ra_rs.append(4.0)
        ll_sw.append(round(s * leg_amp, 3))
        rl_sw.append(round(-s * leg_amp, 3))

    yaw_unwrapped = _unwrap_angles_deg(yaw_raw)
    # Smooth yaw turns over ~6 frames
    yaw_smooth: list[float] = []
    cur = yaw_unwrapped[0]
    for yv in yaw_unwrapped:
        cur = cur + (yv - cur) * 0.28
        yaw_smooth.append(round(cur, 3))

    return {
        "root_x": rx_list,
        "root_y": ry_list,
        "root_z": rz_list,
        "root_yaw": yaw_smooth,
        "torso_pitch": tp_list,
        "torso_roll": tr_list,
        "torso_yaw": ty_list,
        "head_nod": hn_list,
        "head_turn": ht_list,
        "larm_swing": la_sw,
        "larm_raise": la_rs,
        "rarm_swing": ra_sw,
        "rarm_raise": ra_rs,
        "lleg_swing": ll_sw,
        "rleg_swing": rl_sw,
    }


def build_actor_spring_tracks(
    action: str,
    fps: int,
    frame_count: int,
    char_index: int = 0,
) -> dict[str, list[float]]:
    """Generate spring-driven full-body pose-to-pose joint angles & root offsets for an R6 actor."""
    dur = frame_count / float(max(1, fps))
    snap = min(0.10, dur * 0.25)
    mid = dur * 0.52

    root_x: list[tuple[float, float]] = [(0.0, 0.0)]
    root_y: list[tuple[float, float]] = [(0.0, 0.0)]
    root_z: list[tuple[float, float]] = [(0.0, 0.0)]
    root_yaw: list[tuple[float, float]] = [(0.0, 0.0)]
    torso_pitch: list[tuple[float, float]] = [(0.0, 0.0)]
    torso_roll: list[tuple[float, float]] = [(0.0, 0.0)]
    torso_yaw: list[tuple[float, float]] = [(0.0, 0.0)]
    head_nod: list[tuple[float, float]] = [(0.0, 0.0)]
    head_turn: list[tuple[float, float]] = [(0.0, 0.0)]
    larm_swing: list[tuple[float, float]] = [(0.0, 0.0)]
    larm_raise: list[tuple[float, float]] = [(0.0, -4.0)]
    rarm_swing: list[tuple[float, float]] = [(0.0, 0.0)]
    rarm_raise: list[tuple[float, float]] = [(0.0, 4.0)]
    lleg_swing: list[tuple[float, float]] = [(0.0, 0.0)]
    rleg_swing: list[tuple[float, float]] = [(0.0, 0.0)]

    spring_mode = "std"

    if action == "walk":
        steps = max(3, int(dur / 0.24))
        root_y = [(0.0, 0.70), (dur, -1.25)]
        torso_pitch = [(0.0, 8.0), (dur, 8.0)]
        root_z, lleg_swing, rleg_swing, larm_swing, rarm_swing, torso_yaw = [], [], [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.09 if s % 2 == 1 else 0.0))
            torso_yaw.append((ts, sign * 6.5))
            lleg_swing.append((ts, sign * 42.0))
            rleg_swing.append((ts, -sign * 42.0))
            larm_swing.append((ts, -sign * 36.0))
            rarm_swing.append((ts, sign * 36.0))
    elif action == "run":
        steps = max(4, int(dur / 0.15))
        root_y = [(0.0, 1.15), (dur, -2.05)]
        torso_pitch = [(0.0, 16.0), (dur, 16.0)]
        head_nod = [(0.0, -9.0), (dur, -9.0)]
        root_z, lleg_swing, rleg_swing, larm_swing, rarm_swing, torso_yaw = [], [], [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.15 if s % 2 == 1 else 0.0))
            torso_yaw.append((ts, sign * 9.0))
            lleg_swing.append((ts, sign * 58.0))
            rleg_swing.append((ts, -sign * 58.0))
            larm_swing.append((ts, -sign * 52.0))
            rarm_swing.append((ts, sign * 52.0))
    elif action == "point":
        spring_mode = "pop"
        q1, q2, q3 = dur * 0.25, dur * 0.58, dur * 0.85
        torso_pitch = [(0.0, 0.0), (snap, 11.0), (q2, 6.0), (q3, 12.0)]
        torso_roll = [(0.0, 0.0), (snap, -6.0), (q2, 4.0)]
        torso_yaw = [(0.0, 0.0), (snap, -10.0), (q2, 6.0)]
        head_turn = [(0.0, 0.0), (snap, -14.0), (q2, 8.0), (q3, -12.0)]
        head_nod = [(0.0, 0.0), (snap, -8.0), (q2, 5.0)]
        rarm_swing = [(0.0, 0.0), (snap, 98.0), (q1, 82.0), (q2, 104.0), (q3, 88.0)]
        rarm_raise = [(0.0, 4.0), (snap, 14.0), (q2, 20.0)]
        larm_swing = [(0.0, 0.0), (snap, -24.0), (q2, -14.0)]
    elif action == "wave":
        spring_mode = "pop"
        rarm_swing = [(0.0, 0.0), (snap, 160.0), (dur * 0.65, 154.0)]
        rarm_raise = [(0.0, 4.0), (snap, 22.0), (dur * 0.35, 44.0), (dur * 0.58, 16.0), (dur * 0.80, 42.0), (dur, 20.0)]
        larm_swing = [(0.0, 0.0), (snap, 14.0), (mid, -10.0)]
        head_nod = [(0.0, 0.0), (snap, -10.0), (mid, 6.0), (dur * 0.8, -6.0)]
        torso_roll = [(0.0, 0.0), (snap, -7.0), (mid, 7.0), (dur * 0.8, -5.0)]
    elif action == "react_shock":
        spring_mode = "pop"
        ant = min(0.06, dur * 0.14)
        root_z = [(0.0, 0.0), (ant, -0.18), (ant + snap, 0.42), (ant + snap * 2.5, 0.0)]
        torso_pitch = [(0.0, 0.0), (ant, 12.0), (ant + snap, -18.0), (mid, -9.0), (dur * 0.85, -4.0)]
        head_nod = [(0.0, 0.0), (ant + snap, -20.0), (mid, -10.0), (dur * 0.85, -14.0)]
        head_turn = [(0.0, 0.0), (ant + snap, -12.0), (mid, 12.0), (dur * 0.85, 0.0)]
        larm_swing = [(0.0, 0.0), (ant, -28.0), (ant + snap, 158.0), (mid, 138.0)]
        rarm_swing = [(0.0, 0.0), (ant, -28.0), (ant + snap, 158.0), (mid, 138.0)]
        larm_raise = [(0.0, -4.0), (ant + snap, -32.0), (mid, -22.0)]
        rarm_raise = [(0.0, 4.0), (ant + snap, 32.0), (mid, 22.0)]
    elif action == "react_sad":
        spring_mode = "light"
        torso_pitch = [(0.0, 0.0), (snap * 1.4, 18.0), (mid, 14.0), (dur * 0.85, 20.0)]
        torso_roll = [(0.0, 0.0), (snap * 1.4, -5.0), (mid, 5.0)]
        head_nod = [(0.0, 0.0), (snap * 1.5, 26.0), (mid, 18.0), (dur, 28.0)]
        head_turn = [(0.0, 0.0), (mid, -12.0), (dur, 8.0)]
        larm_swing = [(0.0, 0.0), (snap * 1.5, 20.0), (mid, 12.0)]
        rarm_swing = [(0.0, 0.0), (snap * 1.5, 20.0), (mid, 12.0)]
    elif action == "react_happy":
        spring_mode = "pop"
        root_z = [(0.0, 0.0), (snap, 0.36), (snap * 2.4, 0.0), (mid, 0.34), (mid + snap * 1.4, 0.0), (dur * 0.82, 0.24), (dur, 0.0)]
        torso_roll = [(0.0, 0.0), (snap, 9.0), (mid, -9.0), (dur * 0.85, 7.0)]
        larm_swing = [(0.0, 0.0), (snap, 166.0), (mid, 150.0), (dur * 0.8, 168.0)]
        rarm_swing = [(0.0, 0.0), (snap, 166.0), (mid, 150.0), (dur * 0.8, 168.0)]
        larm_raise = [(0.0, -4.0), (snap, -28.0), (mid, -18.0)]
        rarm_raise = [(0.0, 4.0), (snap, 28.0), (mid, 18.0)]
    elif action == "sit":
        spring_mode = "pop"
        root_z = [(0.0, 0.0), (snap * 1.6, -0.78), (dur, -0.78)]
        lleg_swing = [(0.0, 0.0), (snap * 1.6, 86.0), (dur, 86.0)]
        rleg_swing = [(0.0, 0.0), (snap * 1.6, 86.0), (dur, 86.0)]
        torso_pitch = [(0.0, 12.0), (snap * 1.6, -5.0), (mid, 4.0)]
        head_nod = [(0.0, 8.0), (mid, 14.0)]
    elif action == "lying":
        spring_mode = "light"
        root_z = [(0.0, -1.65), (dur, -1.65)]
        torso_pitch = [(0.0, -88.0), (dur, -88.0)]
        head_nod = [(0.0, 12.0), (dur, 14.0)]
        larm_raise = [(0.0, -18.0)]
        rarm_raise = [(0.0, 18.0)]
    elif action == "hold_hands":
        spring_mode = "light"
        side = 1.0 if char_index % 2 == 0 else -1.0
        rarm_swing = [(0.0, 0.0), (snap * 1.5, 55.0)] if side > 0 else [(0.0, 0.0)]
        larm_swing = [(0.0, 0.0), (snap * 1.5, 55.0)] if side < 0 else [(0.0, 0.0)]
        rarm_raise = [(0.0, 4.0), (snap * 1.5, -18.0)] if side > 0 else [(0.0, 4.0)]
        larm_raise = [(0.0, -4.0), (snap * 1.5, 18.0)] if side < 0 else [(0.0, -4.0)]
        head_turn = [(0.0, 0.0), (snap, -18.0 * side)]
    elif action == "turn":
        spring_mode = "std"
        root_yaw = [(0.0, 0.0), (snap * 2.2, 160.0)]
        head_turn = [(0.0, 0.0), (snap * 1.2, 24.0), (snap * 2.5, 0.0)]
        lleg_swing = [(0.0, 0.0), (snap, 22.0), (snap * 2.2, 0.0)]
        rleg_swing = [(0.0, 0.0), (snap, -22.0), (snap * 2.2, 0.0)]
    elif action == "pickup":
        spring_mode = "pop"
        torso_pitch = [(0.0, 0.0), (snap * 1.5, 44.0), (mid + snap, 6.0)]
        root_z = [(0.0, 0.0), (snap * 1.5, -0.22), (mid + snap, 0.0)]
        larm_swing = [(0.0, 0.0), (snap * 1.5, 84.0), (mid + snap, 30.0)]
        rarm_swing = [(0.0, 0.0), (snap * 1.5, 84.0), (mid + snap, 30.0)]
    elif action == "jump":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.22, dur * 0.54, dur * 0.84
        root_z = [(0.0, 0.0), (t1, -0.22), (t2, 1.15), (t3, 0.0)]
        larm_swing = [(0.0, 0.0), (t1, -35.0), (t2, 165.0), (t3, 20.0)]
        rarm_swing = [(0.0, 0.0), (t1, -35.0), (t2, 165.0), (t3, 20.0)]
        lleg_swing = [(0.0, 0.0), (t2, 42.0), (t3, 0.0)]
        rleg_swing = [(0.0, 0.0), (t2, -32.0), (t3, 0.0)]
    elif action == "fall":
        spring_mode = "heavy"
        t1, t2 = dur * 0.30, dur * 0.65
        root_z = [(0.0, 0.0), (t1, 0.15), (t2, -1.45), (dur, -1.45)]
        torso_pitch = [(0.0, 0.0), (t1, -18.0), (t2, -88.0), (dur, -88.0)]
        larm_swing = [(0.0, 20.0), (t1, 155.0), (t2, 70.0)]
        rarm_swing = [(0.0, 20.0), (t1, 155.0), (t2, 70.0)]
    elif action == "reach_door":
        spring_mode = "std"
        t1, t2, t3 = dur * 0.25, dur * 0.55, dur * 0.85
        root_y = [(0.0, 0.0), (t1, 0.65), (dur, 0.95)]
        torso_pitch = [(0.0, 0.0), (t1, 10.0), (t2, 14.0), (t3, 4.0)]
        rarm_swing = [(0.0, 0.0), (t1, 88.0), (t2, 96.0), (t3, 18.0)]
        rarm_raise = [(0.0, 4.0), (t1, 10.0), (t2, -16.0), (t3, 4.0)]
        lleg_swing = [(0.0, 0.0), (t1 * 0.5, 28.0), (t1, -24.0), (t3, 0.0)]
        rleg_swing = [(0.0, 0.0), (t1 * 0.5, -28.0), (t1, 24.0), (t3, 0.0)]
    elif action == "close_window":
        spring_mode = "std"
        t1, t2, t3 = dur * 0.28, dur * 0.62, dur * 0.88
        root_y = [(0.0, -0.45), (t1, 0.45), (dur, 0.45)]
        torso_pitch = [(0.0, 4.0), (t1, 10.0), (t2, 16.0), (t3, 0.0)]
        larm_swing = [(0.0, 0.0), (t1, 122.0), (t2, 72.0), (t3, 8.0)]
        rarm_swing = [(0.0, 0.0), (t1, 122.0), (t2, 72.0), (t3, 8.0)]
        head_nod = [(0.0, 0.0), (t1, -12.0), (t2, 6.0)]
    elif action == "look_window":
        spring_mode = "light"
        t1, t2 = dur * 0.30, dur * 0.72
        root_y = [(0.0, -0.30), (t1, 0.40), (dur, 0.40)]
        torso_pitch = [(0.0, 0.0), (t1, 12.0), (t2, 14.0)]
        head_turn = [(0.0, 0.0), (t1, -26.0), (t2, 28.0), (dur, 8.0)]
        head_nod = [(0.0, 0.0), (t1, -8.0), (t2, -4.0)]
    elif action == "sweep":
        spring_mode = "std"
        steps = max(3, int(dur / 0.25))
        larm_swing, rarm_swing, torso_roll, torso_yaw, head_nod = [], [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            larm_swing.append((ts, 62.0 + sign * 22.0))
            rarm_swing.append((ts, 68.0 - sign * 22.0))
            torso_roll.append((ts, sign * 9.0))
            torso_yaw.append((ts, sign * 10.0))
            head_nod.append((ts, 14.0))
    elif action == "carry_box":
        spring_mode = "std"
        steps = max(3, int(dur / 0.22))
        root_x = [(0.0, -0.75), (dur, 0.85)]
        torso_pitch = [(0.0, 12.0), (dur, 12.0)]
        larm_swing = [(0.0, 78.0), (dur, 78.0)]
        rarm_swing = [(0.0, 78.0), (dur, 78.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.08 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 32.0))
            rleg_swing.append((ts, -sign * 32.0))
    elif action == "shadow_rise":
        spring_mode = "light"
        root_z = [(0.0, -0.95), (dur * 0.45, -0.42), (dur * 0.85, 0.0)]
        torso_pitch = [(0.0, 42.0), (dur * 0.55, 16.0), (dur * 0.88, -2.0)]
        head_nod = [(0.0, 28.0), (dur * 0.60, 8.0), (dur * 0.90, -8.0)]
        larm_swing = [(0.0, 20.0), (dur * 0.70, -6.0)]
        rarm_swing = [(0.0, 20.0), (dur * 0.70, -6.0)]
    elif action == "whisper_lean":
        spring_mode = "light"
        torso_pitch = [(0.0, 0.0), (dur * 0.45, 18.0), (dur * 0.90, 22.0)]
        head_nod = [(0.0, 8.0), (dur * 0.55, -14.0), (dur, -16.0)]
        head_turn = [(0.0, 20.0), (dur * 0.50, 0.0), (dur, -4.0)]
        rarm_swing = [(0.0, 0.0), (dur * 0.50, 36.0)]
    elif action == "panic_look":
        spring_mode = "pop"
        q1, q2, q3 = dur * 0.25, dur * 0.55, dur * 0.82
        root_z = [(0.0, 0.0), (snap, -0.14), (q1, 0.28), (q2, 0.0)]
        root_y = [(0.0, 0.0), (q2, 0.45), (dur, 0.65)]
        torso_pitch = [(0.0, 0.0), (snap, 26.0), (q2, -16.0), (q3, 18.0)]
        head_nod = [(0.0, 0.0), (snap, 34.0), (q2, -18.0), (q3, 28.0)]
        head_turn = [(0.0, 0.0), (snap, -26.0), (q2, 26.0), (q3, -20.0)]
        larm_swing = [(0.0, 0.0), (snap, 122.0), (q2, 150.0), (q3, 100.0)]
        rarm_swing = [(0.0, 0.0), (snap, 122.0), (q2, 150.0), (q3, 100.0)]
    elif action == "step_sunlight":
        spring_mode = "pop"
        steps = max(2, int(dur / 0.24))
        root_y = [(0.0, 0.45), (dur * 0.65, -0.45), (dur, -0.55)]
        torso_pitch = [(0.0, 6.0), (dur * 0.70, -6.0)]
        head_nod = [(0.0, 0.0), (dur * 0.70, -10.0)]
        rarm_swing = [(0.0, 12.0), (dur * 0.65, 92.0)]
        larm_swing = [(0.0, -10.0), (dur * 0.65, 22.0)]
        lleg_swing, rleg_swing = [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur * 0.70
            sign = 1.0 if s % 2 == 0 else -1.0
            lleg_swing.append((ts, sign * 28.0))
            rleg_swing.append((ts, -sign * 28.0))
    elif action == "eat_toffee":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.28, dur * 0.56, dur * 0.84
        rarm_swing = [(0.0, 20.0), (t1, 128.0), (t2, 136.0), (t3, 35.0)]
        rarm_raise = [(0.0, 4.0), (t1, -24.0), (t2, -26.0), (t3, 6.0)]
        head_nod = [(0.0, 0.0), (t1, -14.0), (t2, -18.0), (t3, 6.0)]
        torso_pitch = [(0.0, 4.0), (t1, -8.0), (t3, 4.0)]
        root_z = [(0.0, 0.0), (t2, 0.0), (t3, 0.28), (dur, 0.0)]
    elif action == "smug_dodge":
        spring_mode = "pop"
        t1, t2 = dur * 0.35, dur * 0.75
        torso_pitch = [(0.0, 0.0), (t1, -16.0), (t2, -6.0)]
        torso_roll = [(0.0, 0.0), (t1, 14.0), (t2, -6.0)]
        head_turn = [(0.0, 0.0), (t1, -26.0), (t2, 14.0)]
        rarm_swing = [(0.0, 0.0), (t1, 48.0), (t2, 24.0)]
        larm_swing = [(0.0, 0.0), (t1, -22.0)]
    elif action == "victory_leap":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.22, dur * 0.55, dur * 0.85
        root_z = [(0.0, 0.0), (t1, -0.15), (t2, 0.98), (t3, 0.0), (dur, 0.24)]
        root_yaw = [(0.0, 0.0), (t2, 20.0), (t3, -10.0), (dur, 0.0)]
        larm_swing = [(0.0, 0.0), (t1, -25.0), (t2, 170.0), (t3, 145.0)]
        rarm_swing = [(0.0, 0.0), (t1, -25.0), (t2, 170.0), (t3, 145.0)]
        larm_raise = [(0.0, -4.0), (t2, -32.0)]
        rarm_raise = [(0.0, 4.0), (t2, 32.0)]
        lleg_swing = [(0.0, 0.0), (t2, 42.0), (t3, 0.0)]
        rleg_swing = [(0.0, 0.0), (t2, -35.0), (t3, 0.0)]
    elif action == "dive_pool":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.20, dur * 0.62, dur * 0.88
        root_z = [(0.0, 3.4), (t1, 4.1), (t2, 1.4), (t3, -0.35), (dur, -0.15)]
        root_y = [(0.0, 2.2), (t2, 0.4), (t3, -0.4)]
        torso_pitch = [(0.0, 12.0), (t1, -18.0), (t2, 55.0), (t3, 10.0)]
        larm_swing = [(0.0, 20.0), (t1, 165.0), (t2, 160.0), (t3, 85.0)]
        rarm_swing = [(0.0, 20.0), (t1, 165.0), (t2, 160.0), (t3, 85.0)]
        lleg_swing = [(0.0, 0.0), (t2, -25.0), (t3, 15.0)]
        rleg_swing = [(0.0, 0.0), (t2, -25.0), (t3, -15.0)]
    elif action == "confident_strut":
        spring_mode = "std"
        steps = max(3, int(dur / 0.22))
        root_y = [(0.0, 0.75), (dur, -1.15)]
        torso_pitch = [(0.0, -5.0), (dur, -5.0)]
        lleg_swing, rleg_swing, larm_swing, rarm_swing, torso_roll, torso_yaw, root_z = [], [], [], [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.11 if s % 2 == 1 else 0.0))
            torso_roll.append((ts, sign * 7.5))
            torso_yaw.append((ts, sign * 7.0))
            lleg_swing.append((ts, sign * 40.0))
            rleg_swing.append((ts, -sign * 40.0))
            larm_swing.append((ts, -sign * 34.0))
            rarm_swing.append((ts, sign * 34.0))
    elif action == "pull_lever":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.25, dur * 0.55, dur * 0.82
        rarm_swing = [(0.0, 30.0), (t1, 145.0), (t2, 32.0), (t3, 162.0)]
        larm_swing = [(0.0, 0.0), (t2, 18.0), (t3, 162.0)]
        torso_pitch = [(0.0, 0.0), (t1, -6.0), (t2, 18.0), (t3, -8.0)]
        root_z = [(0.0, 0.0), (t2, 0.0), (t3, 0.34), (dur, 0.0)]
    elif action == "check_watch":
        spring_mode = "pop"
        t1, t2 = dur * 0.30, dur * 0.72
        rarm_swing = [(0.0, 0.0), (t1, 95.0), (t2, 102.0)]
        rarm_raise = [(0.0, 4.0), (t1, -28.0), (t2, -32.0)]
        head_nod = [(0.0, 0.0), (t1, 24.0), (t2, 28.0)]
        head_turn = [(0.0, 0.0), (t1, -16.0), (t2, -18.0)]
        torso_pitch = [(0.0, 0.0), (t1, 10.0), (t2, 12.0)]
    elif action == "turn_shock":
        spring_mode = "pop"
        t1, t2 = dur * 0.32, dur * 0.72
        root_yaw = [(0.0, 0.0), (t1, 145.0), (t2, 160.0)]
        larm_swing = [(0.0, 0.0), (t1, 140.0), (t2, 155.0)]
        rarm_swing = [(0.0, 0.0), (t1, 140.0), (t2, 155.0)]
        root_z = [(0.0, 0.0), (t1, 0.28), (t2, 0.0)]
        torso_pitch = [(0.0, 0.0), (t1, -16.0), (t2, -8.0)]
    elif action == "crushed_fall":
        spring_mode = "heavy"
        t1, t2 = dur * 0.35, dur * 0.58
        root_z = [(0.0, 0.0), (t1, 0.0), (t2, -1.45), (dur, -1.45)]
        torso_pitch = [(0.0, 0.0), (t1, -12.0), (t2, -86.0), (dur, -86.0)]
        larm_swing = [(0.0, 20.0), (t1, 150.0), (t2, 85.0)]
        rarm_swing = [(0.0, 20.0), (t1, 150.0), (t2, 85.0)]
    elif action == "walk_offer":
        spring_mode = "std"
        steps = max(2, int(dur / 0.24))
        root_x = [(0.0, 0.85), (dur * 0.65, 0.0), (dur, 0.0)]
        rarm_swing = [(0.0, 15.0), (dur * 0.65, 88.0), (dur, 92.0)]
        rarm_raise = [(0.0, 4.0), (dur * 0.65, -14.0), (dur, -16.0)]
        head_nod = [(0.0, 0.0), (dur * 0.70, -8.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur * 0.65
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.07 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 28.0))
            rleg_swing.append((ts, -sign * 28.0))
    elif action == "insert_dvd":
        spring_mode = "std"
        t1, t2, t3 = dur * 0.30, dur * 0.62, dur * 0.88
        root_y = [(0.0, -0.40), (t1, 0.30), (dur, 0.20)]
        torso_pitch = [(0.0, 6.0), (t1, 16.0), (t2, 8.0), (t3, -6.0)]
        rarm_swing = [(0.0, 20.0), (t1, 95.0), (t2, 108.0), (t3, 25.0)]
        head_nod = [(0.0, 0.0), (t1, 10.0), (t3, -12.0)]
    elif action == "zombie_march":
        spring_mode = "heavy"
        steps = max(2, int(dur / 0.34))
        root_y = [(0.0, 0.45), (dur, -0.65)]
        torso_pitch = [(0.0, 5.0), (dur, 5.0)]
        larm_swing = [(0.0, 74.0), (dur, 74.0)]
        rarm_swing = [(0.0, 74.0), (dur, 74.0)]
        head_nod = [(0.0, 6.0), (dur, 6.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.03 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 22.0))
            rleg_swing.append((ts, -sign * 22.0))
    elif action == "tv_switch_off":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.26, dur * 0.56, dur * 0.85
        root_y = [(0.0, -0.50), (t1, 0.35), (t3, 0.15)]
        rarm_swing = [(0.0, 0.0), (t1, 98.0), (t2, 104.0), (t3, 22.0)]
        head_turn = [(0.0, 0.0), (t2, -26.0), (t3, 26.0), (dur, 0.0)]
        torso_pitch = [(0.0, 0.0), (t1, 12.0), (t3, -6.0)]
    elif action == "throw_dvd":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.24, dur * 0.48, dur * 0.82
        rarm_swing = [(0.0, 10.0), (t1, -55.0), (t2, 128.0), (t3, 45.0)]
        rarm_raise = [(0.0, 4.0), (t1, 22.0), (t2, -10.0), (t3, 4.0)]
        torso_pitch = [(0.0, 0.0), (t1, -14.0), (t2, 26.0), (t3, 14.0)]
        head_nod = [(0.0, 0.0), (t1, -8.0), (t2, 24.0), (t3, 20.0)]
        root_z = [(0.0, 0.0), (t2, 0.20), (t3, 0.0)]
    elif action == "hammer_smash_act":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.32, dur * 0.52, dur * 0.84
        larm_swing = [(0.0, 20.0), (t1, 168.0), (t2, 32.0), (t3, 75.0)]
        rarm_swing = [(0.0, 20.0), (t1, 168.0), (t2, 32.0), (t3, 75.0)]
        torso_pitch = [(0.0, 0.0), (t1, -18.0), (t2, 34.0), (t3, 10.0)]
        root_z = [(0.0, 0.0), (t1, 0.24), (t2, -0.10), (t3, 0.0)]
        head_nod = [(0.0, 0.0), (t1, -14.0), (t2, 26.0), (t3, 6.0)]
    elif action == "hug_embrace":
        spring_mode = "pop"
        t1, t2 = dur * 0.45, dur * 0.85
        root_x = [(0.0, 0.95), (t1, 0.15), (dur, 0.10)]
        larm_swing = [(0.0, 20.0), (t1, 96.0), (t2, 84.0)]
        rarm_swing = [(0.0, 20.0), (t1, 96.0), (t2, 84.0)]
        larm_raise = [(0.0, -4.0), (t1, 24.0), (t2, 16.0)]
        rarm_raise = [(0.0, 4.0), (t1, -24.0), (t2, -16.0)]
        torso_pitch = [(0.0, 8.0), (t1, 14.0), (t2, 8.0)]
    elif action == "creepy_approach":
        spring_mode = "light"
        steps = max(2, int(dur / 0.34))
        root_y = [(0.0, 0.70), (dur * 0.75, -0.20), (dur, -0.25)]
        torso_roll = [(0.0, 8.0), (dur, 10.0)]
        head_turn = [(0.0, -10.0), (dur, -6.0)]
        head_nod = [(0.0, 14.0), (dur * 0.7, -8.0)]
        rarm_swing = [(0.0, 42.0), (dur * 0.75, 86.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur * 0.75
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.04 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 20.0))
            rleg_swing.append((ts, -sign * 20.0))
    elif action == "sneak_tiptoe":
        spring_mode = "std"
        steps = max(3, int(dur / 0.24))
        root_x = [(0.0, -0.8), (dur, 0.8)]
        torso_pitch = [(0.0, 22.0), (dur, 22.0)]
        larm_swing = [(0.0, 58.0), (dur, 58.0)]
        rarm_swing = [(0.0, 58.0), (dur, 58.0)]
        larm_raise = [(0.0, -22.0), (dur, -22.0)]
        rarm_raise = [(0.0, 22.0), (dur, 22.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.12 if s % 2 == 1 else -0.08))
            lleg_swing.append((ts, sign * 44.0))
            rleg_swing.append((ts, -sign * 44.0))
    elif action == "peek_copy":
        spring_mode = "light"
        t1, t2 = dur * 0.35, dur * 0.75
        root_x = [(0.0, -0.45), (t1, 0.15), (dur, 0.15)]
        torso_pitch = [(0.0, 8.0), (t1, 26.0), (t2, 24.0)]
        torso_roll = [(0.0, 0.0), (t1, 14.0), (t2, 12.0)]
        head_turn = [(0.0, 0.0), (t1, 28.0), (t2, -16.0)]
        rarm_swing = [(0.0, 20.0), (t1, 74.0), (t2, 62.0)]
    elif action == "laugh_amused":
        spring_mode = "pop"
        steps = max(3, int(dur / 0.22))
        torso_pitch, head_nod, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            torso_pitch.append((ts, -10.0 + sign * 6.0))
            head_nod.append((ts, -16.0 + sign * 8.0))
            root_z.append((ts, 0.06 if s % 2 == 1 else 0.0))
        rarm_swing = [(0.0, 0.0), (snap, 96.0), (dur * 0.8, 82.0)]
    elif action == "sad_spark_idea":
        # Shot 2: starts slumped sad (0..40%), perks up with realization spark (40..100%)
        spring_mode = "pop"
        t1, t2 = dur * 0.40, dur * 0.70
        torso_pitch = [(0.0, 14.0), (t1, 16.0), (t2, -6.0), (dur, 0.0)]
        head_nod = [(0.0, 22.0), (t1, 24.0), (t2, -16.0), (dur, -8.0)]
        larm_swing = [(0.0, -8.0), (t1, -8.0), (t2, 34.0), (dur, 20.0)]
        rarm_swing = [(0.0, -8.0), (t1, -8.0), (t2, 118.0), (dur, 88.0)]
        rarm_raise = [(0.0, 0.0), (t1, 0.0), (t2, 16.0)]
        root_z = [(0.0, -0.04), (t1, -0.04), (t2, 0.14), (dur, 0.0)]
    elif action == "sit_write":
        # Shot 7: SmartKid sitting upright at desk, right arm writing fast across paper
        spring_mode = "light"
        root_z = [(0.0, -0.35), (dur, -0.35)]
        torso_pitch = [(0.0, 14.0), (dur, 16.0)]
        lleg_swing = [(0.0, 84.0), (dur, 84.0)]
        rleg_swing = [(0.0, 84.0), (dur, 84.0)]
        head_nod = [(0.0, 18.0), (dur * 0.5, 22.0), (dur, 18.0)]
        larm_swing = [(0.0, 42.0), (dur, 42.0)]
        rarm_swing, rarm_raise = [], []
        strokes = max(4, int(dur / 0.18))
        for s in range(strokes + 1):
            ts = (s / strokes) * dur
            rarm_swing.append((ts, 54.0 + (12.0 if s % 2 == 0 else -6.0)))
            rarm_raise.append((ts, -8.0 + (10.0 if s % 2 == 0 else -10.0)))
    elif action == "double_take_shrug":
        # Shot 8: writing fast (0..35%), sharp double-take back over shoulder (35..65%), shrug (65..100%)
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.35, dur * 0.62, dur * 0.85
        root_z = [(0.0, -0.34), (dur, -0.34)]
        lleg_swing = [(0.0, 84.0), (dur, 84.0)]
        rleg_swing = [(0.0, 84.0), (dur, 84.0)]
        torso_yaw = [(0.0, 0.0), (t1, 24.0), (t2, -16.0), (t3, 0.0)]
        head_turn = [(0.0, 0.0), (t1, 46.0), (t2, -32.0), (t3, 0.0)]
        head_nod = [(0.0, 16.0), (t1, -10.0), (t2, 6.0), (t3, -6.0)]
        larm_swing = [(0.0, 35.0), (t1, 42.0), (t2, 82.0), (t3, 72.0)]
        rarm_swing = [(0.0, 56.0), (t1, 42.0), (t2, 82.0), (t3, 72.0)]
        larm_raise = [(0.0, 0.0), (t2, -38.0), (t3, -28.0)]
        rarm_raise = [(0.0, 0.0), (t2, 38.0), (t3, 28.0)]
    elif action == "confused_look_around":
        # Shot 9: Teacher walks forward down aisle, stops at desk, tilts head & scans left/right
        spring_mode = "std"
        t1, t2, t3 = dur * 0.40, dur * 0.65, dur * 0.85
        root_y = [(0.0, 1.15), (t1, -0.10), (dur, -0.10)]
        steps = max(2, int((t1) / 0.28))
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * t1
            sign = 1.0 if s % 2 == 0 else -1.0
            lleg_swing.append((ts, sign * 36.0))
            rleg_swing.append((ts, -sign * 36.0))
            root_z.append((ts, 0.06 if s % 2 == 1 else 0.0))
        lleg_swing.append((dur, 0.0))
        rleg_swing.append((dur, 0.0))
        root_z.append((dur, 0.0))
        torso_pitch = [(0.0, 6.0), (t1, 18.0), (t2, -4.0), (dur, 0.0)]
        torso_roll = [(0.0, 0.0), (t1, 12.0), (t2, -14.0), (t3, 10.0)]
        head_turn = [(0.0, 0.0), (t1, -8.0), (t2, -42.0), (t3, 42.0), (dur, 0.0)]
        head_nod = [(0.0, 6.0), (t1, 16.0), (t2, -6.0), (dur, 0.0)]
        larm_swing = [(0.0, -28.0), (t1, 56.0), (t2, 68.0)]
        rarm_swing = [(0.0, 28.0), (t1, 64.0), (t2, 74.0)]
    elif action == "sit_chill_feet_up":
        # Shot 10b: relaxed ghost-glass Alex reclining on sofa with feet kicked up
        spring_mode = "light"
        root_z = [(0.0, -0.28), (dur, -0.24)]
        torso_pitch = [(0.0, -24.0), (dur * 0.5, -28.0), (dur, -22.0)]
        lleg_swing = [(0.0, 102.0), (dur * 0.5, 94.0), (dur, 104.0)]
        rleg_swing = [(0.0, 96.0), (dur * 0.5, 108.0), (dur, 98.0)]
        larm_swing = [(0.0, 132.0), (dur, 126.0)]
        rarm_swing = [(0.0, 132.0), (dur, 126.0)]
        larm_raise = [(0.0, -24.0), (dur, -20.0)]
        rarm_raise = [(0.0, 24.0), (dur, 20.0)]
        head_nod = [(0.0, -10.0), (dur * 0.5, -6.0), (dur, -10.0)]
    elif action == "talk_anchor":
        # Shot 12: seated behind news desk with crisp authoritative anchor gestures
        spring_mode = "std"
        q1, q2, q3 = dur * 0.25, dur * 0.55, dur * 0.82
        root_z = [(0.0, -0.26), (dur, -0.26)]
        lleg_swing = [(0.0, 82.0), (dur, 82.0)]
        rleg_swing = [(0.0, 82.0), (dur, 82.0)]
        torso_pitch = [(0.0, 6.0), (q1, 8.0), (q2, 4.0), (q3, 8.0)]
        head_nod = [(0.0, 0.0), (q1, -8.0), (q2, 6.0), (q3, -6.0)]
        head_turn = [(0.0, -4.0), (q1, 8.0), (q2, -8.0), (q3, 4.0)]
        larm_swing = [(0.0, 48.0), (q1, 68.0), (q2, 46.0), (q3, 64.0)]
        rarm_swing = [(0.0, 56.0), (q1, 78.0), (q2, 86.0), (q3, 52.0)]
        rarm_raise = [(0.0, 10.0), (q2, 20.0), (q3, 8.0)]
    elif action == "laugh_then_falter":
        # Shot 13: laughs on sofa (0..55%), smile & posture falter as reality sinks in (55..100%)
        spring_mode = "pop"
        mid = dur * 0.55
        root_z = [(0.0, -0.24), (mid * 0.5, -0.18), (mid, -0.24), (dur, -0.26)]
        lleg_swing = [(0.0, 82.0), (dur, 82.0)]
        rleg_swing = [(0.0, 82.0), (dur, 82.0)]
        torso_pitch = [(0.0, -12.0), (mid * 0.5, -16.0), (mid, 2.0), (dur, 10.0)]
        head_nod = [(0.0, -16.0), (mid * 0.5, -22.0), (mid, 4.0), (dur, 12.0)]
        rarm_swing = [(0.0, 84.0), (mid * 0.5, 98.0), (mid, 32.0), (dur, 14.0)]
        larm_swing = [(0.0, 48.0), (mid, 14.0), (dur, 8.0)]
    elif action == "react_smile_fade":
        # Shot 15: seated closeup — smile drops slowly into dread
        spring_mode = "heavy"
        t1 = dur * 0.45
        torso_pitch = [(0.0, -4.0), (t1, 4.0), (dur, 10.0)]
        head_nod = [(0.0, -4.0), (t1, 8.0), (dur, 14.0)]
        head_turn = [(0.0, 0.0), (t1, -6.0), (dur, 8.0)]
        larm_swing = [(0.0, 26.0), (dur, 8.0)]
        rarm_swing = [(0.0, 26.0), (dur, 8.0)]
    elif action == "turn_slow_horror":
        # Shot 17: full TURN state — feet shuffle, torso turns 180 deg, head leads rotation toward back window
        spring_mode = "std"
        t1, t2, t3 = dur * 0.25, dur * 0.65, dur * 0.90
        root_yaw = [(0.0, 0.0), (t1, 28.0), (t2, 138.0), (t3, 178.0), (dur, 180.0)]
        head_turn = [(0.0, 0.0), (t1, 36.0), (t2, 12.0), (t3, 0.0)]
        torso_yaw = [(0.0, 0.0), (t1, 18.0), (t2, 0.0)]
        lleg_swing = [(0.0, 0.0), (t1, 24.0), (t2, -22.0), (t3, 0.0)]
        rleg_swing = [(0.0, 0.0), (t1, -24.0), (t2, 22.0), (t3, 0.0)]
        root_z = [(0.0, 0.0), (t1, 0.04), (t2, 0.03), (t3, 0.0)]
        larm_swing = [(0.0, 20.0), (t2, 48.0), (t3, 42.0)]
        rarm_swing = [(0.0, 20.0), (t2, 54.0), (t3, 46.0)]
    elif action == "walk_backward_scared":
        # Shot 19: backing away in terror while looking forward at the window message
        spring_mode = "pop"
        steps = max(3, int(dur / 0.22))
        root_y = [(0.0, 0.35), (dur, -0.75)]
        torso_pitch = [(0.0, -8.0), (dur, -12.0)]
        larm_swing = [(0.0, 96.0), (dur, 108.0)]
        rarm_swing = [(0.0, 96.0), (dur, 108.0)]
        larm_raise = [(0.0, -18.0), (dur, -24.0)]
        rarm_raise = [(0.0, 18.0), (dur, 24.0)]
        lleg_swing, rleg_swing, root_z, head_turn = [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.05 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 32.0))
            rleg_swing.append((ts, -sign * 32.0))
            head_turn.append((ts, sign * 10.0))
    elif action == "step_boom":
        # Deliberate comedic step-stomp at u=0.42 -> BOOM reaction bounce!
        spring_mode = "pop"
        t_lift, t_stomp, t_pop = dur * 0.22, dur * 0.42, dur * 0.68
        root_y = [(0.0, -0.20), (t_lift, -0.05), (t_stomp, 0.35), (dur, 0.35)]
        root_z = [(0.0, 0.0), (t_lift, 0.12), (t_stomp, -0.04), (t_pop, 0.10), (dur, 0.0)]
        lleg_swing = [(0.0, 0.0), (t_lift, -46.0), (t_stomp, 24.0), (dur, 6.0)]
        rleg_swing = [(0.0, 0.0), (t_lift, 18.0), (t_stomp, -16.0), (dur, -6.0)]
        torso_pitch = [(0.0, 0.0), (t_lift, 6.0), (t_stomp, -10.0), (t_pop, 12.0), (dur, 4.0)]
        torso_yaw = [(0.0, 0.0), (t_stomp, 14.0), (t_pop, -26.0), (dur, -16.0)]
        head_turn = [(0.0, 0.0), (t_stomp, 28.0), (t_pop, -48.0), (dur, -32.0)]
        head_nod = [(0.0, 0.0), (t_stomp, -8.0), (t_pop, 14.0), (dur, 6.0)]
        larm_swing = [(0.0, 0.0), (t_lift, 32.0), (t_stomp, 88.0), (t_pop, 108.0), (dur, 65.0)]
        rarm_swing = [(0.0, 0.0), (t_lift, -24.0), (t_stomp, 84.0), (t_pop, 104.0), (dur, 62.0)]
        larm_raise = [(0.0, 0.0), (t_stomp, -28.0), (dur, -14.0)]
        rarm_raise = [(0.0, 0.0), (t_stomp, 28.0), (dur, 14.0)]
    elif action == "door_stuck_bounce":
        # Walks eagerly forward toward doorway, bumps/gets stuck, bounces back in panic!
        spring_mode = "pop"
        t_hit, t_reb = dur * 0.45, dur * 0.72
        root_y = [(0.0, -0.65), (t_hit, 0.35), (t_reb, -0.15), (dur, 0.25)]
        root_z = [(0.0, 0.0), (t_hit, 0.08), (t_reb, 0.14), (dur, 0.0)]
        lleg_swing = [(0.0, 32.0), (t_hit, -38.0), (t_reb, 34.0), (dur, -26.0)]
        rleg_swing = [(0.0, -32.0), (t_hit, 38.0), (t_reb, -34.0), (dur, 26.0)]
        torso_pitch = [(0.0, 12.0), (t_hit, -18.0), (t_reb, 14.0), (dur, -8.0)]
        head_nod = [(0.0, 0.0), (t_hit, -14.0), (t_reb, 10.0)]
        larm_swing = [(0.0, 42.0), (t_hit, 110.0), (dur, 88.0)]
        rarm_swing = [(0.0, 42.0), (t_hit, 110.0), (dur, 88.0)]
        larm_raise = [(0.0, -10.0), (t_hit, -34.0)]
        rarm_raise = [(0.0, 10.0), (t_hit, 34.0)]
    elif action == "penguin_waddle":
        # Arms pinned stiff at sides, knees tight, fast comic side-to-side penguin waddle!
        spring_mode = "light"
        root_x, root_y, root_z = [], [], []
        torso_roll, torso_yaw, lleg_swing, rleg_swing, head_turn = [], [], [], [], []
        larm_raise = [(0.0, -24.0), (dur, -24.0)]
        rarm_raise = [(0.0, 24.0), (dur, 24.0)]
        larm_swing = [(0.0, 14.0), (dur, 14.0)]
        rarm_swing = [(0.0, 14.0), (dur, 14.0)]
        torso_pitch = [(0.0, 10.0), (dur, 10.0)]
        steps = max(6, int(round(dur / 0.18)))
        for s in range(steps + 1):
            ts = dur * (s / steps)
            u_s = s / steps
            sign = 1.0 if s % 2 == 0 else -1.0
            root_y.append((ts, 0.7 - 1.5 * u_s))
            root_x.append((ts, sign * 0.14))
            root_z.append((ts, 0.07 if s % 2 == 0 else 0.0))
            torso_roll.append((ts, sign * 15.0))
            torso_yaw.append((ts, sign * 10.0))
            lleg_swing.append((ts, sign * 18.0))
            rleg_swing.append((ts, -sign * 18.0))
            head_turn.append((ts, -sign * 8.0))
    elif action == "clench_shake":
        # Holding it in desperately — knees squeezed, arms clenched over hips, rapid trembling!
        spring_mode = "light"
        torso_pitch = [(0.0, 14.0), (dur, 14.0)]
        larm_swing = [(0.0, -28.0), (dur, -28.0)]
        rarm_swing = [(0.0, -28.0), (dur, -28.0)]
        larm_raise = [(0.0, 16.0), (dur, 16.0)]
        rarm_raise = [(0.0, -16.0), (dur, -16.0)]
        lleg_swing = [(0.0, 12.0), (dur, 12.0)]
        rleg_swing = [(0.0, -12.0), (dur, -12.0)]
        root_x, torso_roll, head_turn = [], [], []
        shakes = max(8, int(round(dur / 0.09)))
        for s in range(shakes + 1):
            ts = dur * (s / shakes)
            sign = 1.0 if s % 2 == 0 else -1.0
            root_x.append((ts, sign * 0.045))
            torso_roll.append((ts, sign * 5.0))
            head_turn.append((ts, sign * 9.0))
    elif action == "baby_fart_cry":
        # Cute hop on toot (u=0.35), then throws head back flailing arms crying!
        spring_mode = "pop"
        t_p, t_c = dur * 0.35, dur * 0.52
        root_z = [(0.0, 0.0), (t_p, 0.34), (t_c, 0.0), (dur, 0.08)]
        torso_pitch = [(0.0, 4.0), (t_p, -12.0), (t_c, -16.0), (dur, -10.0)]
        head_nod = [(0.0, 0.0), (t_p, -18.0), (t_c, -26.0), (dur, -18.0)]
        larm_swing = [(0.0, 20.0), (t_p, 125.0), (t_c, 155.0), (dur, 120.0)]
        rarm_swing = [(0.0, 20.0), (t_p, 125.0), (t_c, 155.0), (dur, 120.0)]
        larm_raise = [(0.0, -12.0), (t_c, -35.0)]
        rarm_raise = [(0.0, 12.0), (t_c, 35.0)]
    elif action == "speech_fart_oops":
        # Gestures proudly, pops on sudden toot (u=0.45), sheepishly glances back, continues!
        spring_mode = "pop"
        t_pop, t_chk = dur * 0.44, dur * 0.68
        root_z = [(0.0, 0.0), (t_pop, 0.22), (t_chk, 0.0), (dur, 0.0)]
        torso_pitch = [(0.0, 4.0), (t_pop, 14.0), (t_chk, 2.0), (dur, 4.0)]
        head_turn = [(0.0, 0.0), (t_pop, 38.0), (t_chk, -18.0), (dur, 0.0)]
        rarm_swing = [(0.0, 48.0), (t_pop, 92.0), (t_chk, 55.0), (dur, 42.0)]
        larm_swing = [(0.0, 18.0), (t_pop, 85.0), (dur, 20.0)]
    elif action == "mayor_explosion_blast":
        # Grips rumbling belly (0..0.38), then rockets forward from mega rear blast!
        spring_mode = "heavy"
        t_bl = dur * 0.38
        root_y = [(0.0, 0.0), (t_bl, 0.0), (dur, -1.6)]
        root_z = [(0.0, 0.0), (t_bl, -0.08), (dur * 0.65, 0.65), (dur, 0.15)]
        torso_pitch = [(0.0, 22.0), (t_bl, 32.0), (dur * 0.65, -24.0), (dur, -10.0)]
        larm_swing = [(0.0, 62.0), (t_bl, 70.0), (dur, 145.0)]
        rarm_swing = [(0.0, 62.0), (t_bl, 70.0), (dur, 145.0)]
        lleg_swing = [(0.0, 12.0), (t_bl, 18.0), (dur, -34.0)]
        rleg_swing = [(0.0, -12.0), (t_bl, -18.0), (dur, 34.0)]
    elif action == "space_float_panic":
        # Zero-gravity joyous/panicked floating tumble with flailing limbs!
        spring_mode = "light"
        root_z = [(0.0, 0.25), (dur * 0.5, 0.85), (dur, 0.55)]
        torso_pitch = [(0.0, -14.0), (dur * 0.5, 16.0), (dur, -8.0)]
        torso_roll = [(0.0, -12.0), (dur * 0.5, 14.0), (dur, -10.0)]
        larm_swing = [(0.0, 130.0), (dur * 0.5, 95.0), (dur, 150.0)]
        rarm_swing = [(0.0, 145.0), (dur * 0.5, 110.0), (dur, 135.0)]
        lleg_swing = [(0.0, -28.0), (dur * 0.5, 32.0), (dur, -22.0)]
        rleg_swing = [(0.0, 32.0), (dur * 0.5, -28.0), (dur, 26.0)]
    else:  # stand / talking — energetic full-body weight shifts, torso twist & talking gestures
        spring_mode = "std"
        side = 1.0 if char_index % 2 == 0 else -1.0
        q1, q2, q3 = dur * 0.26, dur * 0.54, dur * 0.82
        root_z = [(0.0, 0.0), (q1, 0.05), (q2, 0.0), (q3, 0.04), (dur, 0.0)]
        torso_pitch = [(0.0, 0.0), (snap, 8.0), (q2, -4.0), (q3, 7.0)]
        torso_roll = [(0.0, 0.0), (snap, 6.0 * side), (q2, -6.0 * side)]
        torso_yaw = [(0.0, 0.0), (snap, 8.0 * side), (q2, -8.0 * side)]
        head_turn = [(0.0, 0.0), (snap, 12.0 * side), (q1, -6.0 * side), (q2, 10.0 * side), (q3, -8.0 * side)]
        head_nod = [(0.0, 0.0), (snap, -7.0), (q1, 7.0), (q2, -6.0), (q3, 5.0)]
        rarm_swing = [(0.0, 0.0), (snap, 46.0), (q1, 18.0), (q2, 52.0), (q3, 22.0)]
        larm_swing = [(0.0, 0.0), (snap, -12.0), (q2, 28.0), (q3, -8.0)]
        rarm_raise = [(0.0, 4.0), (snap, 16.0), (q2, 8.0)]
        larm_raise = [(0.0, -4.0), (q2, -16.0), (q3, -4.0)]

    p_std, z_std, k_std = SPRING_SPECS[spring_mode]
    f30 = 1.0 / 30.0

    torso_p = simulate_spring_channel(torso_pitch, fps, frame_count, p_std, 0.50, k_std, 0.0)
    lleg_tr = simulate_spring_channel(lleg_swing, fps, frame_count, p_std, 0.55, 0.0, 0.0)
    rleg_tr = simulate_spring_channel(rleg_swing, fps, frame_count, p_std, 0.55, 0.0, 0.0)
    if action not in (
        "walk",
        "run",
        "sit",
        "lying",
        "jump",
        "fall",
        "zombie_march",
        "confident_strut",
        "dive_pool",
        "crushed_fall",
        "sit_write",
        "double_take_shrug",
        "sit_chill_feet_up",
        "talk_anchor",
        "laugh_then_falter",
        "turn_slow_horror",
        "walk_backward_scared",
        "step_boom",
        "door_stuck_bounce",
        "penguin_waddle",
        "clench_shake",
        "baby_fart_cry",
        "speech_fart_oops",
        "mayor_explosion_blast",
        "space_float_panic",
    ):
        lleg_tr = [round(lg - tp * 0.55, 4) for lg, tp in zip(lleg_tr, torso_p)]
        rleg_tr = [round(rg - tp * 0.55, 4) for rg, tp in zip(rleg_tr, torso_p)]

    return {
        "root_x": simulate_spring_channel(root_x, fps, frame_count, p_std, 0.65, 0.0, 0.0),
        "root_y": simulate_spring_channel(root_y, fps, frame_count, p_std, 0.65, 0.0, 0.0),
        "root_z": simulate_spring_channel(root_z, fps, frame_count, p_std, 0.50, k_std, 0.0),
        "root_yaw": simulate_spring_channel(root_yaw, fps, frame_count, p_std, 0.55, 0.0, 0.0),
        "torso_pitch": torso_p,
        "torso_roll": simulate_spring_channel(torso_roll, fps, frame_count, p_std, 0.50, k_std, 0.0),
        "torso_yaw": simulate_spring_channel(torso_yaw, fps, frame_count, p_std, 0.50, k_std, 0.0),
        "head_nod": simulate_spring_channel(head_nod, fps, frame_count, p_std, 0.38, k_std, f30),
        "head_turn": simulate_spring_channel(head_turn, fps, frame_count, p_std, 0.38, k_std, f30),
        "larm_swing": simulate_spring_channel(larm_swing, fps, frame_count, p_std, z_std, k_std, f30),
        "larm_raise": simulate_spring_channel(larm_raise, fps, frame_count, p_std, z_std, k_std, f30),
        "rarm_swing": simulate_spring_channel(rarm_swing, fps, frame_count, p_std, z_std, k_std, f30),
        "rarm_raise": simulate_spring_channel(rarm_raise, fps, frame_count, p_std, z_std, k_std, f30),
        "lleg_swing": lleg_tr,
        "rleg_swing": rleg_tr,
    }
