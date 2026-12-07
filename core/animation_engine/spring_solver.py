"""Damped spring physics & pose-to-pose Bounce animation solver (MIT-inspired R6 timing)."""

from __future__ import annotations

import math
from typing import Any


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
                # Fast smoothstep for snappy 2-3 frame pose travel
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


def build_actor_spring_tracks(
    action: str,
    fps: int,
    frame_count: int,
    char_index: int = 0,
) -> dict[str, list[float]]:
    """Generate spring-driven pose-to-pose joint angles (degrees) & root offsets for an R6 actor."""
    dur = frame_count / float(max(1, fps))
    snap = min(0.10, dur * 0.25)  # 2-3 frame snap
    mid = dur * 0.52

    # Target curves: (time_sec, value)
    root_x: list[tuple[float, float]] = [(0.0, 0.0)]
    root_y: list[tuple[float, float]] = [(0.0, 0.0)]
    root_z: list[tuple[float, float]] = [(0.0, 0.0)]
    root_yaw: list[tuple[float, float]] = [(0.0, 0.0)]
    torso_pitch: list[tuple[float, float]] = [(0.0, 0.0)]
    torso_roll: list[tuple[float, float]] = [(0.0, 0.0)]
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
        steps = max(2, int(dur / 0.22))
        root_y = [(0.0, 0.45), (dur, -0.85)]
        torso_pitch = [(0.0, 7.0), (dur, 7.0)]
        root_z = []
        lleg_swing, rleg_swing, larm_swing, rarm_swing = [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.08 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 32.0))
            rleg_swing.append((ts, -sign * 32.0))
            larm_swing.append((ts, -sign * 26.0))
            rarm_swing.append((ts, sign * 26.0))
    elif action == "run":
        steps = max(3, int(dur / 0.14))
        root_y = [(0.0, 0.8), (dur, -1.5)]
        torso_pitch = [(0.0, 14.0), (dur, 14.0)]
        head_nod = [(0.0, -8.0), (dur, -8.0)]
        root_z = []
        lleg_swing, rleg_swing, larm_swing, rarm_swing = [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.14 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 52.0))
            rleg_swing.append((ts, -sign * 52.0))
            larm_swing.append((ts, -sign * 48.0))
            rarm_swing.append((ts, sign * 48.0))
    elif action == "point":
        spring_mode = "pop"
        q1, q2, q3 = dur * 0.25, dur * 0.58, dur * 0.85
        torso_pitch = [(0.0, 0.0), (snap, 10.0), (q2, 6.0), (q3, 11.0)]
        torso_roll = [(0.0, 0.0), (snap, -5.0), (q2, 3.0)]
        head_turn = [(0.0, 0.0), (snap, -12.0), (q2, 6.0), (q3, -10.0)]
        head_nod = [(0.0, 0.0), (snap, -6.0), (q2, 4.0)]
        # R6 overhead/forward rule + emphatic second jab
        rarm_swing = [(0.0, 0.0), (snap, 96.0), (q1, 82.0), (q2, 102.0), (q3, 88.0)]
        rarm_raise = [(0.0, 4.0), (snap, 12.0), (q2, 18.0)]
        larm_swing = [(0.0, 0.0), (snap, -22.0), (q2, -12.0)]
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
        root_z = [(0.0, 0.0), (ant, -0.16), (ant + snap, 0.36), (ant + snap * 2.5, 0.0)]
        torso_pitch = [(0.0, 0.0), (ant, 12.0), (ant + snap, -16.0), (mid, -8.0), (dur * 0.85, -4.0)]
        head_nod = [(0.0, 0.0), (ant + snap, -20.0), (mid, -10.0), (dur * 0.85, -14.0)]
        head_turn = [(0.0, 0.0), (ant + snap, -10.0), (mid, 10.0), (dur * 0.85, 0.0)]
        larm_swing = [(0.0, 0.0), (ant, -28.0), (ant + snap, 155.0), (mid, 138.0)]
        rarm_swing = [(0.0, 0.0), (ant, -28.0), (ant + snap, 155.0), (mid, 138.0)]
        larm_raise = [(0.0, -4.0), (ant + snap, -32.0), (mid, -22.0)]
        rarm_raise = [(0.0, 4.0), (ant + snap, 32.0), (mid, 22.0)]
    elif action == "react_sad":
        spring_mode = "light"
        torso_pitch = [(0.0, 0.0), (snap * 1.4, 16.0), (mid, 12.0), (dur * 0.85, 18.0)]
        torso_roll = [(0.0, 0.0), (snap * 1.4, -4.0), (mid, 4.0)]
        head_nod = [(0.0, 0.0), (snap * 1.5, 24.0), (mid, 18.0), (dur, 26.0)]
        head_turn = [(0.0, 0.0), (mid, -10.0), (dur, 6.0)]
        larm_swing = [(0.0, 0.0), (snap * 1.5, 18.0), (mid, 10.0)]
        rarm_swing = [(0.0, 0.0), (snap * 1.5, 18.0), (mid, 10.0)]
    elif action == "react_happy":
        spring_mode = "pop"
        root_z = [(0.0, 0.0), (snap, 0.30), (snap * 2.4, 0.0), (mid, 0.28), (mid + snap * 1.4, 0.0), (dur * 0.82, 0.20), (dur, 0.0)]
        torso_roll = [(0.0, 0.0), (snap, 8.0), (mid, -8.0), (dur * 0.85, 6.0)]
        larm_swing = [(0.0, 0.0), (snap, 166.0), (mid, 150.0), (dur * 0.8, 168.0)]
        rarm_swing = [(0.0, 0.0), (snap, 166.0), (mid, 150.0), (dur * 0.8, 168.0)]
        larm_raise = [(0.0, -4.0), (snap, -28.0), (mid, -18.0)]
        rarm_raise = [(0.0, 4.0), (snap, 28.0), (mid, 18.0)]
    elif action == "sit":
        spring_mode = "pop"
        root_z = [(0.0, -0.78), (dur, -0.78)]
        lleg_swing = [(0.0, 86.0), (dur, 86.0)]
        rleg_swing = [(0.0, 86.0), (dur, 86.0)]
        torso_pitch = [(0.0, -5.0), (mid, 4.0)]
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
        # Two characters side-by-side reaching inward gently
        side = 1.0 if char_index % 2 == 0 else -1.0
        rarm_swing = [(0.0, 0.0), (snap * 1.5, 55.0)] if side > 0 else [(0.0, 0.0)]
        larm_swing = [(0.0, 0.0), (snap * 1.5, 55.0)] if side < 0 else [(0.0, 0.0)]
        rarm_raise = [(0.0, 4.0), (snap * 1.5, -18.0)] if side > 0 else [(0.0, 4.0)]
        larm_raise = [(0.0, -4.0), (snap * 1.5, 18.0)] if side < 0 else [(0.0, -4.0)]
        head_turn = [(0.0, 0.0), (snap, -18.0 * side)]
    elif action == "turn":
        spring_mode = "std"
        root_yaw = [(0.0, 0.0), (snap * 1.5, 160.0)]
        head_turn = [(0.0, 0.0), (snap * 1.5, 18.0)]
    elif action == "pickup":
        spring_mode = "pop"
        torso_pitch = [(0.0, 0.0), (snap, 38.0), (mid + snap, 8.0)]
        larm_swing = [(0.0, 0.0), (snap, 78.0), (mid + snap, 30.0)]
        rarm_swing = [(0.0, 0.0), (snap, 78.0), (mid + snap, 30.0)]
    elif action == "reach_door":
        spring_mode = "std"
        t1, t2, t3 = dur * 0.25, dur * 0.55, dur * 0.85
        root_y = [(0.0, 0.0), (t1, 0.45), (dur, 0.45)]
        torso_pitch = [(0.0, 0.0), (t1, 8.0), (t2, 12.0), (t3, 2.0)]
        rarm_swing = [(0.0, 0.0), (t1, 84.0), (t2, 92.0), (t3, 16.0)]
        rarm_raise = [(0.0, 4.0), (t1, 10.0), (t2, -16.0), (t3, 4.0)]
        head_nod = [(0.0, 0.0), (t1, -6.0), (t2, 4.0)]
    elif action == "close_window":
        spring_mode = "std"
        t1, t2, t3 = dur * 0.28, dur * 0.62, dur * 0.88
        root_y = [(0.0, -0.35), (t1, 0.40), (dur, 0.40)]
        torso_pitch = [(0.0, 4.0), (t1, 8.0), (t2, 14.0), (t3, 0.0)]
        larm_swing = [(0.0, 0.0), (t1, 118.0), (t2, 72.0), (t3, 8.0)]
        rarm_swing = [(0.0, 0.0), (t1, 118.0), (t2, 72.0), (t3, 8.0)]
        head_nod = [(0.0, 0.0), (t1, -12.0), (t2, 6.0)]
    elif action == "look_window":
        spring_mode = "light"
        t1, t2 = dur * 0.30, dur * 0.72
        root_y = [(0.0, -0.25), (t1, 0.35), (dur, 0.35)]
        torso_pitch = [(0.0, 0.0), (t1, 10.0), (t2, 12.0)]
        head_turn = [(0.0, 0.0), (t1, -24.0), (t2, 26.0), (dur, 8.0)]
        head_nod = [(0.0, 0.0), (t1, -8.0), (t2, -4.0)]
    elif action == "sweep":
        spring_mode = "std"
        steps = max(3, int(dur / 0.25))
        larm_swing, rarm_swing, torso_roll, head_nod = [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            larm_swing.append((ts, 58.0 + sign * 18.0))
            rarm_swing.append((ts, 66.0 - sign * 18.0))
            torso_roll.append((ts, sign * 7.0))
            head_nod.append((ts, 12.0))
    elif action == "carry_box":
        spring_mode = "std"
        steps = max(2, int(dur / 0.22))
        root_x = [(0.0, -0.55), (dur, 0.65)]
        torso_pitch = [(0.0, 10.0), (dur, 10.0)]
        larm_swing = [(0.0, 74.0), (dur, 74.0)]
        rarm_swing = [(0.0, 74.0), (dur, 74.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.07 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 28.0))
            rleg_swing.append((ts, -sign * 28.0))
    elif action == "shadow_rise":
        spring_mode = "light"
        root_z = [(0.0, -0.95), (dur * 0.45, -0.42), (dur * 0.85, 0.0)]
        torso_pitch = [(0.0, 42.0), (dur * 0.55, 16.0), (dur * 0.88, -2.0)]
        head_nod = [(0.0, 28.0), (dur * 0.60, 8.0), (dur * 0.90, -8.0)]
        larm_swing = [(0.0, 20.0), (dur * 0.70, -6.0)]
        rarm_swing = [(0.0, 20.0), (dur * 0.70, -6.0)]
    elif action == "whisper_lean":
        spring_mode = "light"
        torso_pitch = [(0.0, 0.0), (dur * 0.45, 16.0), (dur * 0.90, 20.0)]
        head_nod = [(0.0, 8.0), (dur * 0.55, -14.0), (dur, -16.0)]
        head_turn = [(0.0, 18.0), (dur * 0.50, 0.0), (dur, -4.0)]
        rarm_swing = [(0.0, 0.0), (dur * 0.50, 32.0)]
    elif action == "panic_look":
        spring_mode = "pop"
        q1, q2, q3 = dur * 0.25, dur * 0.55, dur * 0.82
        root_z = [(0.0, 0.0), (snap, -0.14), (q1, 0.22), (q2, 0.0)]
        torso_pitch = [(0.0, 0.0), (snap, 26.0), (q2, -16.0), (q3, 18.0)]
        head_nod = [(0.0, 0.0), (snap, 34.0), (q2, -18.0), (q3, 28.0)]
        head_turn = [(0.0, 0.0), (snap, -22.0), (q2, 24.0), (q3, -18.0)]
        larm_swing = [(0.0, 0.0), (snap, 118.0), (q2, 145.0), (q3, 95.0)]
        rarm_swing = [(0.0, 0.0), (snap, 118.0), (q2, 145.0), (q3, 95.0)]
    elif action == "step_sunlight":
        spring_mode = "pop"
        steps = max(2, int(dur / 0.24))
        root_y = [(0.0, 0.35), (dur * 0.65, -0.35), (dur, -0.45)]
        torso_pitch = [(0.0, 6.0), (dur * 0.70, -6.0)]
        head_nod = [(0.0, 0.0), (dur * 0.70, -10.0)]
        rarm_swing = [(0.0, 12.0), (dur * 0.65, 92.0)]
        larm_swing = [(0.0, -10.0), (dur * 0.65, 22.0)]
        lleg_swing, rleg_swing = [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur * 0.70
            sign = 1.0 if s % 2 == 0 else -1.0
            lleg_swing.append((ts, sign * 24.0))
            rleg_swing.append((ts, -sign * 24.0))
    elif action == "eat_toffee":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.28, dur * 0.56, dur * 0.84
        rarm_swing = [(0.0, 20.0), (t1, 128.0), (t2, 136.0), (t3, 35.0)]
        rarm_raise = [(0.0, 4.0), (t1, -24.0), (t2, -26.0), (t3, 6.0)]
        head_nod = [(0.0, 0.0), (t1, -14.0), (t2, -18.0), (t3, 6.0)]
        torso_pitch = [(0.0, 4.0), (t1, -8.0), (t3, 4.0)]
        root_z = [(0.0, 0.0), (t2, 0.0), (t3, 0.26), (dur, 0.0)]
    elif action == "smug_dodge":
        spring_mode = "pop"
        t1, t2 = dur * 0.35, dur * 0.75
        torso_pitch = [(0.0, 0.0), (t1, -14.0), (t2, -6.0)]
        torso_roll = [(0.0, 0.0), (t1, 12.0), (t2, -6.0)]
        head_turn = [(0.0, 0.0), (t1, -26.0), (t2, 14.0)]
        rarm_swing = [(0.0, 0.0), (t1, 45.0), (t2, 24.0)]
        larm_swing = [(0.0, 0.0), (t1, -18.0)]
    elif action == "victory_leap":
        spring_mode = "pop"
        t1, t2, t3 = dur * 0.22, dur * 0.55, dur * 0.85
        root_z = [(0.0, 0.0), (t1, -0.15), (t2, 0.95), (t3, 0.0), (dur, 0.22)]
        root_yaw = [(0.0, 0.0), (t2, 18.0), (t3, -10.0), (dur, 0.0)]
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
        root_y = [(0.0, 0.6), (dur, -0.9)]
        torso_pitch = [(0.0, -5.0), (dur, -5.0)]
        lleg_swing, rleg_swing, larm_swing, rarm_swing, torso_roll, root_z = [], [], [], [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.10 if s % 2 == 1 else 0.0))
            torso_roll.append((ts, sign * 7.0))
            lleg_swing.append((ts, sign * 38.0))
            rleg_swing.append((ts, -sign * 38.0))
            larm_swing.append((ts, -sign * 32.0))
            rarm_swing.append((ts, sign * 32.0))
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
        root_x = [(0.0, 0.8), (dur * 0.65, 0.0), (dur, 0.0)]
        rarm_swing = [(0.0, 15.0), (dur * 0.65, 88.0), (dur, 92.0)]
        rarm_raise = [(0.0, 4.0), (dur * 0.65, -14.0), (dur, -16.0)]
        head_nod = [(0.0, 0.0), (dur * 0.70, -8.0)]
        lleg_swing, rleg_swing, root_z = [], [], []
        for s in range(steps + 1):
            ts = (s / steps) * dur * 0.65
            sign = 1.0 if s % 2 == 0 else -1.0
            root_z.append((ts, 0.06 if s % 2 == 1 else 0.0))
            lleg_swing.append((ts, sign * 26.0))
            rleg_swing.append((ts, -sign * 26.0))
    else:  # stand / talking — multi-beat expressive talking gestures & weight shifts
        spring_mode = "std"
        side = 1.0 if char_index % 2 == 0 else -1.0
        q1, q2, q3 = dur * 0.28, dur * 0.56, dur * 0.82
        torso_pitch = [(0.0, 0.0), (snap, 6.0), (q2, -3.0), (q3, 5.0)]
        torso_roll = [(0.0, 0.0), (snap, 4.0 * side), (q2, -4.0 * side)]
        head_turn = [(0.0, 0.0), (snap, 10.0 * side), (q1, -4.0 * side), (q2, 8.0 * side), (q3, -6.0 * side)]
        head_nod = [(0.0, 0.0), (snap, -6.0), (q1, 6.0), (q2, -5.0), (q3, 4.0)]
        rarm_swing = [(0.0, 0.0), (snap, 38.0), (q1, 14.0), (q2, 42.0), (q3, 18.0)]
        larm_swing = [(0.0, 0.0), (snap, -10.0), (q2, 22.0), (q3, -6.0)]
        rarm_raise = [(0.0, 4.0), (snap, 12.0), (q2, 6.0)]
        larm_raise = [(0.0, -4.0), (q2, -12.0), (q3, -4.0)]

    p_std, z_std, k_std = SPRING_SPECS[spring_mode]
    f30 = 1.0 / 30.0

    torso_p = simulate_spring_channel(torso_pitch, fps, frame_count, p_std, 0.50, k_std, 0.0)
    lleg_tr = simulate_spring_channel(lleg_swing, fps, frame_count, p_std, 0.55, 0.0, 0.0)
    rleg_tr = simulate_spring_channel(rleg_swing, fps, frame_count, p_std, 0.55, 0.0, 0.0)
    # Planted-feet compensation when standing/gesturing (BOUNCE_ANIMATION_GUIDE.md 3.4)
    if action not in ("walk", "run", "sit", "lying"):
        lleg_tr = [round(lg - tp * 0.55, 4) for lg, tp in zip(lleg_tr, torso_p)]
        rleg_tr = [round(rg - tp * 0.55, 4) for rg, tp in zip(rleg_tr, torso_p)]

    return {
        "root_x": simulate_spring_channel(root_x, fps, frame_count, p_std, 0.65, 0.0, 0.0),
        "root_y": simulate_spring_channel(root_y, fps, frame_count, p_std, 0.65, 0.0, 0.0),
        "root_z": simulate_spring_channel(root_z, fps, frame_count, p_std, 0.50, k_std, 0.0),
        "root_yaw": simulate_spring_channel(root_yaw, fps, frame_count, p_std, 0.55, 0.0, 0.0),
        "torso_pitch": torso_p,
        "torso_roll": simulate_spring_channel(torso_roll, fps, frame_count, p_std, 0.50, k_std, 0.0),
        # Head & arms lag 1 frame behind torso and head overshoots most (zeta=0.38)
        "head_nod": simulate_spring_channel(head_nod, fps, frame_count, p_std, 0.38, k_std, f30),
        "head_turn": simulate_spring_channel(head_turn, fps, frame_count, p_std, 0.38, k_std, f30),
        "larm_swing": simulate_spring_channel(larm_swing, fps, frame_count, p_std, z_std, k_std, f30),
        "larm_raise": simulate_spring_channel(larm_raise, fps, frame_count, p_std, z_std, k_std, f30),
        "rarm_swing": simulate_spring_channel(rarm_swing, fps, frame_count, p_std, z_std, k_std, f30),
        "rarm_raise": simulate_spring_channel(rarm_raise, fps, frame_count, p_std, z_std, k_std, f30),
        "lleg_swing": lleg_tr,
        "rleg_swing": rleg_tr,
    }
