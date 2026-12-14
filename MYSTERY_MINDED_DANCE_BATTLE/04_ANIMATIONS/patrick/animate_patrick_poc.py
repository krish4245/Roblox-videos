"""Build reusable frame-matched Patrick (Petryk) PoC dance action & render 1280x720 PoC.

Synced directly to `01_REFERENCES/PATRICK/dense_6fps.png` (YoNQ1qZLrwo, 8.52s @ 30 FPS = 256 frames)
and `02_CHOREOGRAPHY/patrick_beatmap.csv` (120.0 BPM), including rabbit ear spring physics
and hand-to-mouth snout clearance.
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
    add_rabbit_ear_followthrough,
    copy_pose_to_frame,
    enforce_floor_contact,
    keyframe_face_expression,
    set_action_interpolation,
    set_pose_degrees,
    setup_neutral_poc_stage,
)


def build_patrick_dance_action(arm: bpy.types.Object) -> bpy.types.Action:
    """Keyframe `Patrick_Signature_Dance` matching alternating arm swings, hip sway & hand-to-mouth."""
    if arm.animation_data is None:
        arm.animation_data_create()
    action = bpy.data.actions.new("Patrick_Signature_Dance")
    arm.animation_data.action = action

    # Reusable hand-to-mouth vs extended-out arm states (snout clearance kept via forward Z/X angle)
    def set_groove_pose(
        f: int,
        mouth_side: str,  # "R" | "L" | "none" | "cross"
        body_yaw_deg: float,
        hips_z: float,
        hips_x_shift: float,
        hip_tilt_deg: float,
        lk_deg: float,
        rk_deg: float,
    ) -> None:
        if mouth_side == "R":
            # Right hand raised clearly to mouth/muzzle; Left arm extended straight out left
            ua_r, la_r = (-26, 0, 64), (44, 0, 104)
            ua_l, la_l = (-6, 0, -6), (0, 0, -14)
        elif mouth_side == "L":
            # Left hand raised clearly to mouth/muzzle; Right arm extended straight out right
            ua_l, la_l = (-26, 0, -64), (44, 0, -104)
            ua_r, la_r = (-6, 0, 6), (0, 0, 14)
        elif mouth_side == "cross":
            # Mid-transition symmetrical arm cross near chest
            ua_l, la_l = (-46, 0, -52), (10, 0, -78)
            ua_r, la_r = (-46, 0, 52), (10, 0, 78)
        else:
            # Relaxed standing arms down
            ua_l, la_l = (-74, 0, -4), (0, 0, -8)
            ua_r, la_r = (-74, 0, 4), (0, 0, 8)

        set_pose_degrees(arm, f, {
            "hips": (3, body_yaw_deg * 0.55, hip_tilt_deg),
            "spine_lower": (3, body_yaw_deg * 0.25, -hip_tilt_deg * 0.4),
            "spine_upper": (2, body_yaw_deg * 0.20, -hip_tilt_deg * 0.4),
            "head": (-2, -body_yaw_deg * 0.45, -hip_tilt_deg * 0.3),
            "upper_arm.L": ua_l,
            "lower_arm.L": la_l,
            "upper_arm.R": ua_r,
            "lower_arm.R": la_r,
            "thigh.L": (-lk_deg, 0, -7),
            "shin.L": (lk_deg * 1.45, 0, 0),
            "foot.L": (-lk_deg * 0.45, 0, 0),
            "thigh.R": (-rk_deg, 0, 7),
            "shin.R": (rk_deg * 1.45, 0, 0),
            "foot.R": (-rk_deg * 0.45, 0, 0),
        }, hips_loc=(hips_x_shift * 0.35, 0.0, hips_z))

    # 0.00s - 0.33s (frames 1..10): Relaxed ready pose
    keyframe_face_expression("Patrick_FaceMat", "smiling", 1)
    set_groove_pose(1, "none", 0.0, 0.0, 0.0, 2.0, 6.0, 6.0)
    set_groove_pose(10, "none", 4.0, -0.02, 0.02, 3.0, 10.0, 8.0)

    # 0.50s - 0.83s (frames 15..25): L arm swings out horizontal, R bends up
    keyframe_face_expression("Patrick_FaceMat", "smug", 19)
    set_pose_degrees(arm, 20, {
        "hips": (2, 8, 5),
        "spine_lower": (2, 4, -3),
        "spine_upper": (2, 4, -3),
        "head": (-2, -8, 0),
        "upper_arm.L": (-10, 0, -6),
        "lower_arm.L": (0, 0, -14),
        "upper_arm.R": (-54, 0, 42),
        "lower_arm.R": (10, 0, 68),
        "thigh.L": (-10, 0, -7),
        "shin.L": (14, 0, 0),
        "foot.L": (-4, 0, 0),
    }, hips_loc=(0.03, 0.0, -0.03))

    # 1.00s - 1.50s (frames 30..45): R hand-to-mouth + L arm out
    keyframe_face_expression("Patrick_FaceMat", "happy", 33)
    # Boosted bounce depth & sharper hip/torso snap on downbeats
    set_groove_pose(33, "R", 16.0, -0.14, 0.04, 10.0, 28.0, 12.0)
    set_groove_pose(42, "R", 10.0, -0.03, 0.03, 5.0, 14.0, 10.0)

    # 1.67s (frame 50): Crossover swap
    set_groove_pose(48, "cross", 0.0, -0.15, 0.0, 0.0, 22.0, 22.0)

    # 1.83s - 2.17s (frames 55..65): L hand-to-mouth + R arm out
    set_groove_pose(58, "L", -16.0, -0.04, -0.04, -9.0, 10.0, 26.0)
    set_groove_pose(63, "L", -18.0, -0.15, -0.04, -10.0, 12.0, 30.0)

    # 2.33s - 2.67s (frames 70..80): R hand-to-mouth + L arm out
    set_groove_pose(73, "R", 16.0, -0.04, 0.03, 9.0, 26.0, 10.0)
    set_groove_pose(78, "R", 18.0, -0.15, 0.04, 10.0, 30.0, 12.0)

    # 2.83s - 3.50s (frames 85..105): L hand-to-mouth -> R hand-to-mouth swap
    set_groove_pose(86, "cross", 0.0, -0.13, 0.0, 0.0, 20.0, 20.0)
    set_groove_pose(93, "L", -18.0, -0.04, -0.04, -10.0, 10.0, 28.0)
    set_groove_pose(102, "R", 18.0, -0.14, 0.04, 10.0, 28.0, 10.0)

    # 3.67s - 5.00s (frames 110..150): Crisp alternating crossovers on beats 108, 123, 139, 154
    set_groove_pose(110, "cross", 0.0, -0.15, 0.0, 0.0, 24.0, 24.0)
    set_groove_pose(120, "R", 18.0, -0.04, 0.04, 10.0, 28.0, 10.0)
    set_groove_pose(130, "cross", 0.0, -0.15, 0.0, 0.0, 24.0, 24.0)
    set_groove_pose(139, "L", -18.0, -0.04, -0.04, -10.0, 10.0, 28.0)
    set_groove_pose(148, "R", 16.0, -0.14, 0.03, 9.0, 26.0, 12.0)

    # 5.17s (frame 155): Transition drop prepping 3/4 groove hold
    set_pose_degrees(arm, 155, {
        "hips": (2, -16, -2),
        "spine_lower": (2, -8, 0),
        "spine_upper": (2, -8, 0),
        "head": (-2, 16, 0),
        "upper_arm.L": (-12, 0, -8),
        "lower_arm.L": (0, 0, -14),
        "upper_arm.R": (-68, 0, 16),
        "lower_arm.R": (0, 0, 20),
    }, hips_loc=(-0.02, 0.0, -0.03))

    # 5.33s - 8.53s (frames 160..256): Angled ~40-deg 3/4 groove with punchy bounce
    keyframe_face_expression("Patrick_FaceMat", "cool", 162)
    for f, hz, tilt in ((165, -0.14, 7.0), (175, -0.02, 2.0), (184, -0.15, 8.0), (199, -0.02, 2.0), (208, -0.14, 7.0)):
        set_groove_pose(f, "R", -40.0, hz, 0.01, tilt, 20.0, 20.0)

    keyframe_face_expression("Patrick_FaceMat", "cheer", 218)
    for f, hz, tilt in ((218, -0.15, -6.0), (229, -0.02, -1.0), (238, -0.15, -6.0), (248, -0.02, -1.0), (256, -0.10, -3.0)):
        set_groove_pose(f, "R", -30.0, hz, 0.0, tilt, 18.0, 18.0)

    enforce_floor_contact(arm, 1, 256, sole_clearance=0.0)
    # Seamless loop-back tail (frames 256..268) so NLA repeats never snap!
    copy_pose_to_frame(arm, 1, 268)
    add_rabbit_ear_followthrough(arm, 1, 268)
    set_action_interpolation(action, "BEZIER")
    return action


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render", action="store_true")
    p.add_argument("--frame-step", type=int, default=1)
    args = p.parse_args(argv)

    rig_blend = PROJECT_ROOT / "03_CHARACTERS" / "patrick" / "patrick_rig.blend"
    bpy.ops.wm.open_mainfile(filepath=str(rig_blend))
    arm = bpy.data.objects["Patrick_Rig"]
    action = build_patrick_dance_action(arm)

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 256
    scene.frame_step = args.frame_step

    out_blend = PROJECT_ROOT / "04_ANIMATIONS" / "patrick" / "patrick_dance_poc.blend"
    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED_ACTION: {action.name} -> {out_blend}")

    if args.render:
        setup_neutral_poc_stage((1.0, 0.35, 0.45))
        # Pull camera slightly back & up for tall rabbit ears headroom
        cam = bpy.data.objects.get("PoC_Cam")
        if cam:
            cam.location = (0.0, -5.8, 1.42)
        frames_dir = PROJECT_ROOT / "07_RENDER_PREVIEWS" / "patrick_poc_frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(frames_dir / "frame_")
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        dt = time.time() - t0
        print(f"RENDERED_PATRICK_POC: {scene.frame_end} frames in {dt:.1f}s ({dt/scene.frame_end:.2f}s/frame)")


if __name__ == "__main__":
    main()
