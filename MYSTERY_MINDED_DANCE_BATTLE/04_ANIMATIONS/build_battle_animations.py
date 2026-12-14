"""Build reusable battle, entrance, reaction, crowd, DJ, and judge animation libraries.

All Actions target `mm_humanoid_rig` (`huss_rig.blend` / `patrick_rig.blend`) so they can
be swapped and blended in Blender NLA strips across any Mystery Minded Dance Battle.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "04_ANIMATIONS"))

from dance_rig_utils import (
    add_rabbit_ear_followthrough,
    copy_pose_to_frame,
    enforce_floor_contact,
    keyframe_face_expression,
    set_action_interpolation,
    set_pose_degrees,
)


def _new_action(arm: bpy.types.Object, name: str) -> bpy.types.Action:
    if arm.animation_data is None:
        arm.animation_data_create()
    act = bpy.data.actions.new(name)
    arm.animation_data.action = act
    return act


def build_walk_entrance(arm: bpy.types.Object, action_name: str, frames: int = 60, is_rabbit: bool = False) -> bpy.types.Action:
    """Confident swagger walk cycle in place (root path handled by scene object / NLA)."""
    act = _new_action(arm, action_name)
    steps = 4
    step_len = frames // steps
    for i in range(steps + 1):
        f = 1 + i * step_len
        phase = 1.0 if (i % 2 == 0) else -1.0
        # Stride alternating L/R leg forward + arm swing + hip twist
        set_pose_degrees(arm, f, {
            "hips": (4, phase * 10, phase * 4),
            "spine_lower": (3, -phase * 6, -phase * 2),
            "spine_upper": (2, -phase * 8, -phase * 2),
            "head": (-2, phase * 4, 0),
            "upper_arm.L": (-72, 0, -phase * 22),
            "lower_arm.L": (10, 0, -20),
            "upper_arm.R": (-72, 0, -phase * 22),
            "lower_arm.R": (10, 0, 20),
            "thigh.L": (-phase * 24, 0, -6),
            "shin.L": (max(8.0, phase * 28), 0, 0),
            "foot.L": (-max(4.0, phase * 10), 0, 0),
            "thigh.R": (phase * 24, 0, 6),
            "shin.R": (max(8.0, -phase * 28), 0, 0),
            "foot.R": (-max(4.0, -phase * 10), 0, 0),
        }, hips_loc=(0.0, 0.0, -0.03 + 0.02 * abs(phase)))
        # Mid-stride passing bounce
        if i < steps:
            fm = f + step_len // 2
            set_pose_degrees(arm, fm, {
                "hips": (2, 0, 0),
                "thigh.L": (-8 if phase < 0 else 4, 0, -6),
                "shin.L": (26 if phase < 0 else 8, 0, 0),
                "thigh.R": (-8 if phase > 0 else 4, 0, 6),
                "shin.R": (26 if phase > 0 else 8, 0, 0),
            }, hips_loc=(0.0, 0.0, 0.01))
    enforce_floor_contact(arm, 1, frames + 1, sole_clearance=0.0)
    copy_pose_to_frame(arm, 1, frames + 1)
    set_action_interpolation(act, "BEZIER")
    if is_rabbit:
        add_rabbit_ear_followthrough(arm, 1, frames + 1)
    return act


def build_idle_groove(arm: bpy.types.Object, action_name: str, frames: int = 48, is_rabbit: bool = False) -> bpy.types.Action:
    """Alert corner waiting bounce watching opponent perform."""
    act = _new_action(arm, action_name)
    for idx, f in enumerate((1, 13, 25, 37, frames + 1)):
        down = (idx % 2 == 1)
        hz = -0.05 if down else 0.0
        tilt = 3.0 if (idx == 1) else (-3.0 if idx == 3 else 0.0)
        set_pose_degrees(arm, f, {
            "hips": (4, 0, tilt),
            "spine_lower": (3, 0, 0),
            "spine_upper": (2, 0, 0),
            "head": (-3, 0, -tilt),
            "upper_arm.L": (-64, 0, -28),
            "lower_arm.L": (10, 0, -45),
            "upper_arm.R": (-64, 0, 28),
            "lower_arm.R": (10, 0, 45),
            "thigh.L": (-14 if down else -5, 0, -8),
            "shin.L": (24 if down else 10, 0, 0),
            "foot.L": (-10 if down else -5, 0, 0),
            "thigh.R": (-14 if down else -5, 0, 8),
            "shin.R": (24 if down else 10, 0, 0),
            "foot.R": (-10 if down else -5, 0, 0),
        }, hips_loc=(0.0, 0.0, hz))
    enforce_floor_contact(arm, 1, frames + 1, sole_clearance=0.0)
    copy_pose_to_frame(arm, 1, frames + 1)
    set_action_interpolation(act, "BEZIER")
    if is_rabbit:
        add_rabbit_ear_followthrough(arm, 1, frames + 1)
    return act


def build_celebrate_jump(arm: bpy.types.Object, action_name: str, frames: int = 60, is_rabbit: bool = False) -> bpy.types.Action:
    """High-energy victory / hype celebration fist-pump + jump."""
    act = _new_action(arm, action_name)
    poses = [
        (1, -0.08, 0, 18, -68, -28),
        (15, 0.24, 5, -8, 34, 48),
        (30, -0.09, -4, 22, -62, -24),
        (45, 0.22, 4, -6, 36, 44),
        (frames + 1, -0.08, 0, 18, -68, -28),
    ]
    for f, hz, tilt, knee, arm_x, arm_z in poses:
        set_pose_degrees(arm, f, {
            "hips": (4, 0, tilt),
            "spine_lower": (-4 if hz > 0 else 6, 0, 0),
            "spine_upper": (-6 if hz > 0 else 4, 0, 0),
            "head": (-8 if hz > 0 else 0, 0, -tilt),
            "upper_arm.L": (arm_x, 0, -arm_z),
            "lower_arm.L": (12, 0, -68 if hz > 0 else -42),
            "upper_arm.R": (arm_x, 0, arm_z),
            "lower_arm.R": (12, 0, 68 if hz > 0 else 42),
            "thigh.L": (-knee, 0, -10),
            "shin.L": (max(8.0, knee * 1.4), 0, 0),
            "foot.L": (-max(4.0, knee * 0.4), 0, 0),
            "thigh.R": (-knee, 0, 10),
            "shin.R": (max(8.0, knee * 1.4), 0, 0),
            "foot.R": (-max(4.0, knee * 0.4), 0, 0),
        }, hips_loc=(0.0, 0.0, hz))
    enforce_floor_contact(arm, 1, frames + 1, sole_clearance=0.0)
    copy_pose_to_frame(arm, 1, frames + 1)
    set_action_interpolation(act, "BEZIER")
    if is_rabbit:
        add_rabbit_ear_followthrough(arm, 1, frames + 1)
    return act


def build_loss_reaction(arm: bpy.types.Object, action_name: str, frames: int = 90, is_rabbit: bool = True) -> bpy.types.Action:
    """Shocked jaw-drop -> respectful clap for winner Huss."""
    act = _new_action(arm, action_name)
    # Shocked freeze (1..36), then sportsmanlike clap (40..90)
    set_pose_degrees(arm, 1, {
        "hips": (2, 0, 0),
        "spine_lower": (-4, 0, 0),
        "spine_upper": (-6, 0, 0),
        "head": (-10, 0, 8),
        "upper_arm.L": (-36, 0, -45),
        "lower_arm.L": (18, 0, -95),
        "upper_arm.R": (-36, 0, 45),
        "lower_arm.R": (18, 0, 95),
        "thigh.L": (-8, 0, -8),
        "shin.L": (14, 0, 0),
        "foot.L": (-6, 0, 0),
        "thigh.R": (-8, 0, 8),
        "shin.R": (14, 0, 0),
        "foot.R": (-6, 0, 0),
    }, hips_loc=(0.0, 0.0, -0.02))
    set_pose_degrees(arm, 32, {"head": (-8, 6, -6)}, hips_loc=(0.0, 0.0, -0.03))
    for i, f in enumerate((42, 52, 62, 72, 82, frames + 1)):
        closed = (i % 2 == 0)
        z_clap = 64 if closed else 42
        set_pose_degrees(arm, f, {
            "hips": (4, -18, 0),
            "spine_lower": (4, -6, 0),
            "spine_upper": (2, -6, 0),
            "head": (-2, -8, 0),
            "upper_arm.L": (-52, 0, -z_clap),
            "lower_arm.L": (14, 0, -86 if closed else -68),
            "upper_arm.R": (-52, 0, z_clap),
            "lower_arm.R": (14, 0, 86 if closed else 68),
        }, hips_loc=(0.0, 0.0, -0.03 if closed else -0.01))
    enforce_floor_contact(arm, 1, frames + 1, sole_clearance=0.0)
    set_action_interpolation(act, "BEZIER")
    if is_rabbit:
        add_rabbit_ear_followthrough(arm, 1, frames + 1)
    return act


def build_faceoff_stare(arm: bpy.types.Object, action_name: str, frames: int = 60, is_rabbit: bool = False) -> bpy.types.Action:
    """Locked athletic dance-battle ready stance with intense breathing & head nod."""
    act = _new_action(arm, action_name)
    for idx, f in enumerate((1, 20, 40, frames + 1)):
        inhale = (idx % 2 == 1)
        set_pose_degrees(arm, f, {
            "hips": (8, 0, 0),
            "spine_lower": (6, 0, 0),
            "spine_upper": (6, 0, 0),
            "head": (-10 if inhale else -6, 0, 0),
            "upper_arm.L": (-48, 0, -36),
            "lower_arm.L": (14, 0, -72),
            "upper_arm.R": (-48, 0, 36),
            "lower_arm.R": (14, 0, 72),
            "thigh.L": (-14, 0, -11),
            "shin.L": (24, 0, 0),
            "foot.L": (-10, 0, 0),
            "thigh.R": (-14, 0, 11),
            "shin.R": (24, 0, 0),
            "foot.R": (-10, 0, 0),
        }, hips_loc=(0.0, 0.0, -0.06 if inhale else -0.04))
    enforce_floor_contact(arm, 1, frames + 1, sole_clearance=0.0)
    copy_pose_to_frame(arm, 1, frames + 1)
    set_action_interpolation(act, "BEZIER")
    if is_rabbit:
        add_rabbit_ear_followthrough(arm, 1, frames + 1)
    return act


def build_crowd_dj_judge_actions(out_blend: Path) -> None:
    """Create reusable Crowd_Cheer_Wave, DJ_Turntable_Groove, and Judge_React_Score actions."""
    rig_src = PROJECT_ROOT / "03_CHARACTERS" / "huss" / "huss_rig.blend"
    bpy.ops.wm.open_mainfile(filepath=str(rig_src))
    arm = bpy.data.objects["Huss_Rig"]

    # 1. Crowd cheer loop (36 frames)
    _new_action(arm, "Crowd_Cheer_Wave")
    for idx, f in enumerate((1, 10, 19, 28, 37)):
        up = (idx % 2 == 1)
        set_pose_degrees(arm, f, {
            "hips": (3, 0, 4 if idx == 1 else (-4 if idx == 3 else 0)),
            "spine_upper": (-4 if up else 4, 0, 0),
            "head": (-6 if up else 2, 0, 0),
            "upper_arm.L": (32 if up else -24, 0, -28),
            "lower_arm.L": (16, 0, -35),
            "upper_arm.R": (32 if up else -24, 0, 28),
            "lower_arm.R": (16, 0, 35),
            "thigh.L": (-8 if not up else -16, 0, -7),
            "shin.L": (14 if not up else 26, 0, 0),
            "foot.L": (-6 if not up else -10, 0, 0),
            "thigh.R": (-8 if not up else -16, 0, 7),
            "shin.R": (14 if not up else 26, 0, 0),
            "foot.R": (-6 if not up else -10, 0, 0),
        }, hips_loc=(0.0, 0.0, 0.04 if up else -0.06))

    # 2. DJ Turntable Groove (32 frames)
    _new_action(arm, "DJ_Turntable_Groove")
    for idx, f in enumerate((1, 9, 17, 25, 33)):
        bounce = (idx % 2 == 1)
        scratch = 1.0 if idx in (1, 2) else -1.0
        set_pose_degrees(arm, f, {
            "hips": (6, 0, 0),
            "spine_lower": (6, scratch * 5, 0),
            "spine_upper": (8, scratch * 6, 0),
            "head": (10 if bounce else -4, scratch * 8, 0),
            "upper_arm.L": (-50, 0, -50 - scratch * 12),
            "lower_arm.L": (15, 0, -55),
            "upper_arm.R": (-50, 0, 50 - scratch * 12),
            "lower_arm.R": (15, 0, 55),
        }, hips_loc=(0.0, 0.0, -0.05 if bounce else 0.0))

    # 3. Judge Seated React & Scorecard Raise (48 frames)
    _new_action(arm, "Judge_React_Score")
    for idx, f in enumerate((1, 16, 32, 49)):
        raise_card = (idx >= 2)
        set_pose_degrees(arm, f, {
            "hips": (0, 0, 0),
            "spine_lower": (-2, 0, 0),
            "spine_upper": (4 if idx == 1 else -4, 0, 0),
            "head": (6 if idx == 1 else -4, -8 if idx == 1 else 6, 0),
            "upper_arm.L": (-60, 0, -35),
            "lower_arm.L": (10, 0, -55),
            "upper_arm.R": (40 if raise_card else -58, 0, 48),
            "lower_arm.R": (20 if raise_card else 10, 0, 62),
            "thigh.L": (-86, 0, -6),
            "shin.L": (86, 0, 0),
            "foot.L": (0, 0, 0),
            "thigh.R": (-86, 0, 6),
            "shin.R": (86, 0, 0),
            "foot.R": (0, 0, 0),
        }, hips_loc=(0.0, 0.0, -0.35))

    for act in bpy.data.actions:
        act.use_fake_user = True
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED_CROWD_ACTIONS -> {out_blend}")


def main() -> None:
    # Build Huss reusable battle library
    bpy.ops.wm.open_mainfile(filepath=str(PROJECT_ROOT / "04_ANIMATIONS" / "huss" / "huss_dance_poc.blend"))
    h_arm = bpy.data.objects["Huss_Rig"]
    if h_arm.animation_data and h_arm.animation_data.action:
        h_arm.animation_data.action.use_fake_user = True
    build_walk_entrance(h_arm, "Huss_Walk_Entrance", frames=60, is_rabbit=False).use_fake_user = True
    build_idle_groove(h_arm, "Huss_Idle_Groove", frames=48, is_rabbit=False).use_fake_user = True
    build_faceoff_stare(h_arm, "Huss_FaceOff_Stare", frames=60, is_rabbit=False).use_fake_user = True
    build_celebrate_jump(h_arm, "Huss_Celebrate_Winner", frames=60, is_rabbit=False).use_fake_user = True
    keyframe_face_expression("Huss_FaceMat", "hype_squint", 1)
    huss_lib = PROJECT_ROOT / "04_ANIMATIONS" / "huss" / "huss_battle_actions.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(huss_lib))
    print(f"SAVED_HUSS_LIB -> {huss_lib}")

    # Build Patrick reusable battle library
    bpy.ops.wm.open_mainfile(filepath=str(PROJECT_ROOT / "04_ANIMATIONS" / "patrick" / "patrick_dance_poc.blend"))
    p_arm = bpy.data.objects["Patrick_Rig"]
    if p_arm.animation_data and p_arm.animation_data.action:
        p_arm.animation_data.action.use_fake_user = True
    build_walk_entrance(p_arm, "Patrick_Walk_Entrance", frames=60, is_rabbit=True).use_fake_user = True
    build_idle_groove(p_arm, "Patrick_Idle_Groove", frames=48, is_rabbit=True).use_fake_user = True
    build_faceoff_stare(p_arm, "Patrick_FaceOff_Stare", frames=60, is_rabbit=True).use_fake_user = True
    build_celebrate_jump(p_arm, "Patrick_Celebrate_Hype", frames=60, is_rabbit=True).use_fake_user = True
    build_loss_reaction(p_arm, "Patrick_Loss_Clap", frames=90, is_rabbit=True).use_fake_user = True
    pat_lib = PROJECT_ROOT / "04_ANIMATIONS" / "patrick" / "patrick_battle_actions.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(pat_lib))
    print(f"SAVED_PATRICK_LIB -> {pat_lib}")

    # Build Crowd / DJ / Judge action library
    build_crowd_dj_judge_actions(PROJECT_ROOT / "04_ANIMATIONS" / "crowd" / "arena_cast_actions.blend")


if __name__ == "__main__":
    main()
