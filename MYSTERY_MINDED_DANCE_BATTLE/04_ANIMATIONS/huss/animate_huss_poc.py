"""Build reusable frame-matched Huss PoC dance action & render 1280x720 PoC.

Synced directly to `01_REFERENCES/HUSS/dense_6fps.png` (b9X3EGU_tm0, 10.52s @ 30 FPS = 316 frames)
and `02_CHOREOGRAPHY/huss_beatmap.csv` (~139.5 BPM).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import bpy

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "04_ANIMATIONS"))

from dance_rig_utils import (
    copy_pose_to_frame,
    enforce_floor_contact,
    keyframe_face_expression,
    set_action_interpolation,
    set_pose_degrees,
    setup_neutral_poc_stage,
)


def build_huss_dance_action(arm: bpy.types.Object) -> bpy.types.Action:
    """Keyframe `Huss_Signature_Dance` matching every beat/cell of reference.mp4."""
    if arm.animation_data is None:
        arm.animation_data_create()
    action = bpy.data.actions.new("Huss_Signature_Dance")
    arm.animation_data.action = action

    # Helper for neutral standing legs/arms
    def arms_by_ears(f: int, wide_x: float = 15.0) -> None:
        set_pose_degrees(arm, f, {
            "hips": (0, 0, 0),
            "spine_lower": (0, 0, 0),
            "spine_upper": (0, 0, 0),
            "head": (0, 0, 0),
            "upper_arm.L": (-12, 0, -25),
            "lower_arm.L": (wide_x, 0, -108),
            "upper_arm.R": (-12, 0, 25),
            "lower_arm.R": (wide_x, 0, 108),
            "thigh.L": (-4, 0, -6),
            "shin.L": (8, 0, 0),
            "foot.L": (-4, 0, 0),
            "thigh.R": (-4, 0, 6),
            "shin.R": (8, 0, 0),
            "foot.R": (-4, 0, 0),
        }, hips_loc=(0.0, 0.0, -0.01))

    # 0.00s - 0.67s (frames 1..20): Hands by hood/ears, subtle bounce settle
    arms_by_ears(1, wide_x=18.0)
    keyframe_face_expression("Huss_FaceMat", "smiling", 1)
    arms_by_ears(10, wide_x=10.0)
    set_pose_degrees(arm, 16, {
        "upper_arm.L": (-28, 0, -38),
        "lower_arm.L": (12, 0, -102),
        "upper_arm.R": (-28, 0, 38),
        "lower_arm.R": (12, 0, 102),
    }, hips_loc=(0.0, 0.0, 0.0))

    # 0.83s - 2.17s (frames 25..65): Arms drop straight down at sides, wide happy stance
    for f, hz in ((25, 0.0), (43, -0.02), (57, 0.0)):
        set_pose_degrees(arm, f, {
            "hips": (0, 0, 0),
            "spine_lower": (0, 0, 0),
            "spine_upper": (2, 0, 0),
            "head": (-2, 0, 0),
            "upper_arm.L": (-74, 0, -6),
            "lower_arm.L": (0, 0, -12),
            "upper_arm.R": (-74, 0, 6),
            "lower_arm.R": (0, 0, 12),
            "thigh.L": (-4, 0, -9),
            "shin.L": (8, 0, 0),
            "foot.L": (-4, 0, 0),
            "thigh.R": (-4, 0, 9),
            "shin.R": (8, 0, 0),
            "foot.R": (-4, 0, 0),
        }, hips_loc=(0.0, 0.0, hz))
    keyframe_face_expression("Huss_FaceMat", "happy", 25)
    # Hold wide arms-down stance cleanly until f63 before crouch
    set_pose_degrees(arm, 63, {
        "hips": (0, 0, 0),
        "spine_lower": (0, 0, 0),
        "spine_upper": (2, 0, 0),
        "upper_arm.L": (-74, 0, -6),
        "lower_arm.L": (0, 0, -12),
        "upper_arm.R": (-74, 0, 6),
        "lower_arm.R": (0, 0, 12),
    }, hips_loc=(0.0, 0.0, 0.0))

    # 2.33s - 3.67s (frames 70..110): Forward crouch + alternating knee-stomp chest pumps!
    keyframe_face_expression("Huss_FaceMat", "hype_squint", 70)
    crouch_beats = [
        # (frame, hips_z, spine_x, head_x, l_arm_up, r_arm_up, l_knee_lift, r_knee_lift) — boosted depth & snap!
        (70, -0.20, 24, -18, False, True, 10, 50),
        (77, -0.05, 10, -8, True, False, 28, 16),
        (83, -0.22, 26, -20, False, True, 12, 54),
        (90, -0.06, 10, -10, True, False, 40, 14),
        (95, -0.23, 28, -22, True, False, 48, 12),
        (101, -0.08, 12, -10, False, True, 16, 44),
        (106, -0.25, 28, -22, True, True, 34, 34),
        (112, -0.04, 6, -6, False, False, 12, 14),
    ]
    for f, hz, sx, hx, la_up, ra_up, lk, rk in crouch_beats:
        ua_l = (-35, 0, -55) if la_up else (-65, 0, 15)
        la_l = (10, 0, -95) if la_up else (-5, 0, -35)
        ua_r = (-35, 0, 55) if ra_up else (-65, 0, -15)
        la_r = (10, 0, 95) if ra_up else (-5, 0, 35)
        set_pose_degrees(arm, f, {
            "hips": (sx * 0.4, 0, 0),
            "spine_lower": (sx * 0.35, 0, 0),
            "spine_upper": (sx * 0.25, 0, 0),
            "head": (hx, 0, 0),
            "upper_arm.L": ua_l,
            "lower_arm.L": la_l,
            "upper_arm.R": ua_r,
            "lower_arm.R": la_r,
            "thigh.L": (-lk, 0, -7),
            "shin.L": (lk * 1.45, 0, 0),
            "foot.L": (-lk * 0.45, 0, 0),
            "thigh.R": (-rk, 0, 7),
            "shin.R": (rk * 1.45, 0, 0),
            "foot.R": (-rk * 0.45, 0, 0),
        }, hips_loc=(0.0, 0.0, hz))

    # 3.83s - 6.33s (frames 115..190): Lateral torso lean right + Left leg extended wide + Left arm extended
    keyframe_face_expression("Huss_FaceMat", "happy", 118)
    sway_beats = [
        (122, -0.14, 24, 12, 32),
        (130, -0.03, 14, 4, 20),
        (134, -0.16, 26, 14, 34),
        (145, -0.15, 25, 12, 32),
        (153, -0.03, 13, 4, 18),
        (160, -0.17, 27, 14, 35),
        (173, -0.16, 26, 12, 34),
        (180, -0.04, 14, 4, 20),
        (186, -0.17, 25, 12, 33),
    ]
    for f, hz, tilt_z, yaw_y, kick_l in sway_beats:
        set_pose_degrees(arm, f, {
            "hips": (6, yaw_y * 0.5, tilt_z * 0.5),
            "spine_lower": (6, yaw_y * 0.5, tilt_z * 0.35),
            "spine_upper": (4, yaw_y * 0.3, tilt_z * 0.25),
            "head": (-6, -yaw_y * 0.6, -tilt_z * 0.55),
            "upper_arm.L": (-6, 0, -6),
            "lower_arm.L": (0, 0, -8),
            "upper_arm.R": (-38, 0, 62),
            "lower_arm.R": (8, 0, 78),
            "thigh.L": (-4, 0, -(kick_l + 6)),
            "shin.L": (10, 0, 0),
            "foot.L": (-6, 0, (kick_l + 6) * 0.5),
            "thigh.R": (-12, 0, 22),
            "shin.R": (22, 0, 0),
            "foot.R": (-10, 0, -14),
        }, hips_loc=(0.0, 0.0, hz))

    # 6.50s - 6.67s (frames 195..200): Crisp upright T-hit! Both arms straight out sideways
    set_pose_degrees(arm, 198, {
        "hips": (0, 0, 0),
        "spine_lower": (0, 0, 0),
        "spine_upper": (0, 0, 0),
        "head": (0, 0, 0),
        "upper_arm.L": (0, 0, 0),
        "lower_arm.L": (0, 0, 0),
        "upper_arm.R": (0, 0, 0),
        "lower_arm.R": (0, 0, 0),
        "thigh.L": (-4, 0, -12),
        "shin.L": (8, 0, 0),
        "foot.L": (-4, 0, 0),
        "thigh.R": (-4, 0, 12),
        "shin.R": (8, 0, 0),
        "foot.R": (-4, 0, 0),
    }, hips_loc=(0.0, 0.0, -0.01))

    # 6.83s - 8.83s (frames 205..265): 180-deg back turn + crouched back-turned groove!
    set_pose_degrees(arm, 205, {
        "hips": (8, -90, 0),
        "spine_lower": (6, 0, 0),
        "spine_upper": (6, 0, 0),
        "head": (0, 0, 0),
        "upper_arm.L": (-55, 0, -45),
        "lower_arm.L": (0, 0, -85),
        "upper_arm.R": (-55, 0, 45),
        "lower_arm.R": (0, 0, 85),
    }, hips_loc=(0.0, 0.0, -0.05))

    back_beats = [
        (211, -0.12, -158, 30, 12),
        (218, -0.06, -162, 16, 22),
        (225, -0.13, -165, 14, 34),
        (231, -0.07, -160, 24, 18),
        (237, -0.14, -166, 32, 14),
        (243, -0.07, -168, 18, 28),
        (248, -0.13, -165, 14, 34),
        (256, -0.08, -162, 24, 20),
        (263, -0.12, -160, 18, 26),
    ]
    for f, hz, yaw, lk, rk in back_beats:
        set_pose_degrees(arm, f, {
            "hips": (10, yaw, 0),
            "spine_lower": (10, 0, 0),
            "spine_upper": (10, 0, 0),
            "head": (6, 0, 0),
            "upper_arm.L": (-52, 0, -52),
            "lower_arm.L": (5, 0, -88),
            "upper_arm.R": (-52, 0, 52),
            "lower_arm.R": (5, 0, 88),
            "thigh.L": (-lk, 0, -7),
            "shin.L": (lk * 1.4, 0, 0),
            "foot.L": (-lk * 0.4, 0, 0),
            "thigh.R": (-rk, 0, 7),
            "shin.R": (rk * 1.4, 0, 0),
            "foot.R": (-rk * 0.4, 0, 0),
        }, hips_loc=(0.0, 0.0, hz))

    # 9.00s - 10.50s (frames 270..315): Snap back to front -> double-hand cheek/mouth cup celebration!
    keyframe_face_expression("Huss_FaceMat", "hype_squint", 272)
    set_pose_degrees(arm, 270, {
        "hips": (6, -65, 0),
        "spine_lower": (4, 0, 0),
        "spine_upper": (4, 0, 0),
        "head": (0, 20, 0),
        "upper_arm.L": (-48, 0, -65),
        "lower_arm.L": (12, 0, -100),
        "upper_arm.R": (-48, 0, 65),
        "lower_arm.R": (12, 0, 100),
    }, hips_loc=(0.0, 0.0, -0.04))

    for f, hz, tilt_z in ((276, -0.09, -4), (283, -0.03, 0), (289, -0.10, 4), (296, -0.04, 0), (302, -0.09, -3), (315, -0.05, 0)):
        set_pose_degrees(arm, f, {
            "hips": (4, 0, tilt_z),
            "spine_lower": (4, 0, tilt_z * 0.5),
            "spine_upper": (2, 0, 0),
            "head": (-6, 0, -tilt_z),
            "upper_arm.L": (-42, 0, -60),
            "lower_arm.L": (24, 0, -104),
            "upper_arm.R": (-42, 0, 60),
            "lower_arm.R": (24, 0, 104),
            "thigh.L": (-14, 0, -12),
            "shin.L": (24, 0, 0),
            "foot.L": (-10, 0, 0),
            "thigh.R": (-14, 0, 12),
            "shin.R": (24, 0, 0),
            "foot.R": (-10, 0, 0),
        }, hips_loc=(0.0, 0.0, hz))

    # Seamless loop-back tail (frames 316..328) so NLA repeats never snap or glitch!
    enforce_floor_contact(arm, 1, 316, sole_clearance=0.0)
    copy_pose_to_frame(arm, 1, 328)
    set_action_interpolation(action, "BEZIER")
    return action


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render", action="store_true")
    p.add_argument("--frame-step", type=int, default=1)
    args = p.parse_args(argv)

    rig_blend = PROJECT_ROOT / "03_CHARACTERS" / "huss" / "huss_rig.blend"
    bpy.ops.wm.open_mainfile(filepath=str(rig_blend))
    arm = bpy.data.objects["Huss_Rig"]
    action = build_huss_dance_action(arm)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 316
    scene.frame_step = args.frame_step

    out_blend = PROJECT_ROOT / "04_ANIMATIONS" / "huss" / "huss_dance_poc.blend"
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED_ACTION: {action.name} -> {out_blend}")

    if args.render:
        setup_neutral_poc_stage((0.08, 0.85, 1.0))
        frames_dir = PROJECT_ROOT / "07_RENDER_PREVIEWS" / "huss_poc_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(frames_dir / "frame_")
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        dt = time.time() - t0
        print(f"RENDERED_HUSS_POC: {scene.frame_end} frames in {dt:.1f}s ({dt/scene.frame_end:.2f}s/frame)")


if __name__ == "__main__":
    main()
