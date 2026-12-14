"""Retarget Rokoko Studio FBX mocap exports onto canonical `mm_humanoid_rig` characters.

Fixes calibration T-poses (trims frames 1..trim_start), removes horizontal root drift,
enforces Z=0 floor contact, adds Patrick ear spring lag, and renders 7s (210f) approval clips.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

import bpy

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = PROJECT_ROOT / "tools"
sys.path.insert(0, str(TOOLS_DIR))
sys.path.insert(0, str(PROJECT_ROOT / "04_ANIMATIONS"))

from dance_rig_utils import (
    _iter_action_fcurves,
    add_rabbit_ear_followthrough,
    copy_pose_to_frame,
    enforce_floor_contact,
    keyframe_face_expression,
    set_action_interpolation,
    setup_neutral_poc_stage,
)

BONE_MAP: list[tuple[str, str, str]] = [
    ("Hips", "hips", "hips"),
    ("Spine1", "spine_lower", "spine"),
    ("Spine3", "spine_upper", "chest"),
    ("Neck", "neck", "neck"),
    ("Head", "head", "head"),
    ("LeftShoulder", "shoulder.L", "left_shoulder"),
    ("LeftArm", "upper_arm.L", "left_upper_arm"),
    ("LeftForeArm", "lower_arm.L", "left_lower_arm"),
    ("LeftHand", "hand.L", "left_hand"),
    ("RightShoulder", "shoulder.R", "right_shoulder"),
    ("RightArm", "upper_arm.R", "right_upper_arm"),
    ("RightForeArm", "lower_arm.R", "right_lower_arm"),
    ("RightHand", "hand.R", "right_hand"),
    ("LeftThigh", "thigh.L", "left_thigh"),
    ("LeftShin", "shin.L", "left_shin"),
    ("LeftFoot", "foot.L", "left_foot"),
    ("LeftToe", "toe.L", "left_toe"),
    ("RightThigh", "thigh.R", "right_thigh"),
    ("RightShin", "shin.R", "right_shin"),
    ("RightFoot", "foot.R", "right_foot"),
    ("RightToe", "toe.R", "right_toe"),
]


def _ensure_rokoko_registered() -> None:
    if not hasattr(bpy.types.Scene, "rsl_retargeting_bone_list"):
        mod = __import__("rokoko-studio-live-blender")
        mod.register()


def _shift_action_frames(act: bpy.types.Action, offset: int) -> None:
    """Shift all keyframes in an Action by `offset` (e.g. -4 to start after T-pose)."""
    for fc in _iter_action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.co.x += offset
            kp.handle_left.x += offset
            kp.handle_right.x += offset


def retarget_fbx_to_rig(
    fbx_path: Path,
    rig_blend: Path,
    target_rig_name: str,
    out_blend: Path,
    action_name: str,
    trim_start: int = 5,
    max_frames: int = 210,
    hips_yaw_offset_deg: float = 0.0,
    spine_pitch_offset_deg: float = 0.0,
    is_rabbit: bool = False,
) -> tuple[int, int]:
    _ensure_rokoko_registered()
    bpy.ops.wm.open_mainfile(filepath=str(rig_blend))
    target_arm = bpy.data.objects[target_rig_name]

    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    imported = [bpy.data.objects[k] for k in bpy.data.objects.keys() if k not in before]
    src_arm = next((o for o in imported if o.type == "ARMATURE"), None)
    assert src_arm is not None, f"No armature imported from {fbx_path}"

    src_act = src_arm.animation_data.action
    raw_end = int(round(src_act.frame_range[1]))

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = raw_end
    scene.rsl_retargeting_armature_source = src_arm
    scene.rsl_retargeting_armature_target = target_arm
    scene.rsl_retargeting_auto_scaling = True
    scene.rsl_retargeting_use_pose = "REST"

    scene.rsl_retargeting_bone_list.clear()
    for b_src, b_tgt, b_key in BONE_MAP:
        if b_src in src_arm.data.bones and b_tgt in target_arm.data.bones:
            item = scene.rsl_retargeting_bone_list.add()
            item.bone_name_key = b_key
            item.bone_name_source = b_src
            item.bone_name_target = b_tgt

    bpy.ops.rsl.retarget_animation()

    # Delete source FBX objects
    bpy.ops.object.select_all(action="DESELECT")
    for o in imported:
        if o.name in bpy.data.objects:
            o.select_set(True)
    bpy.ops.object.delete()

    act = target_arm.animation_data.action
    act.name = action_name
    act.use_fake_user = True

    # Trim calibration T-pose frames (1..trim_start) and shift so frame 1 is clean dance motion
    _shift_action_frames(act, -(trim_start - 1))
    valid_end = min(max_frames, raw_end - (trim_start - 1))

    # Delete any keyframes < 1 or > valid_end
    for fc in _iter_action_fcurves(act):
        to_remove = [kp for kp in fc.keyframe_points if kp.co.x < 1.0 or kp.co.x > float(valid_end)]
        for kp in reversed(to_remove):
            fc.keyframe_points.remove(kp)

    # Apply orientation/posture polish + eliminate horizontal root drift
    hips = target_arm.pose.bones.get("hips")
    spine_u = target_arm.pose.bones.get("spine_upper")
    if hips:
        xs, ys = [], []
        for f in range(1, valid_end + 1):
            scene.frame_set(f)
            xs.append(hips.location.x)
            ys.append(hips.location.y)
        cx = sorted(xs)[len(xs) // 2]
        cy = sorted(ys)[len(ys) // 2]
        yaw_rad = math.radians(hips_yaw_offset_deg)
        pitch_rad = math.radians(spine_pitch_offset_deg)
        for f in range(1, valid_end + 1):
            scene.frame_set(f)
            hips.location.x = (hips.location.x - cx) * 0.22
            hips.location.y = (hips.location.y - cy) * 0.22
            hips.keyframe_insert("location", index=0, frame=f)
            hips.keyframe_insert("location", index=1, frame=f)
            if abs(yaw_rad) > 1e-4:
                hips.rotation_euler.y += yaw_rad
                hips.keyframe_insert("rotation_euler", index=1, frame=f)
            if spine_u and abs(pitch_rad) > 1e-4:
                spine_u.rotation_euler.x += pitch_rad
                spine_u.keyframe_insert("rotation_euler", index=0, frame=f)

    enforce_floor_contact(target_arm, 1, valid_end, sole_clearance=0.0)
    # Seamless 12-frame loop-return tail so NLA repeats in Rounds 1-3 never snap or glitch
    loop_end = valid_end + 12
    copy_pose_to_frame(target_arm, 1, loop_end)
    if is_rabbit:
        add_rabbit_ear_followthrough(target_arm, 1, loop_end)
        keyframe_face_expression("Patrick_FaceMat", "smug", 1)
        keyframe_face_expression("Patrick_FaceMat", "happy", 55)
        keyframe_face_expression("Patrick_FaceMat", "hype_squint", 115)
        keyframe_face_expression("Patrick_FaceMat", "cheer", 165)
        keyframe_face_expression("Patrick_FaceMat", "smug", loop_end)
    else:
        keyframe_face_expression("Huss_FaceMat", "happy", 1)
        keyframe_face_expression("Huss_FaceMat", "hype_squint", 60)
        keyframe_face_expression("Huss_FaceMat", "cheer", 135)
        keyframe_face_expression("Huss_FaceMat", "happy", loop_end)

    set_action_interpolation(act, "BEZIER")
    scene.frame_start = 1
    scene.frame_end = loop_end

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED_CLEAN_ROKOKO {out_blend.name}: frames 1..{valid_end} ({valid_end/30.0:.2f}s)")
    return 1, valid_end


def render_7s_clip(blend_path: Path, out_dir: Path, accent: tuple[float, float, float]) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(blend_path))
    setup_neutral_poc_stage(accent)
    cam = bpy.data.objects.get("PoC_Cam")
    if cam:
        cam.location = (0.0, -5.8, 1.40)
    scene = bpy.context.scene
    scene.frame_step = 1
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.png"):
        old.unlink()
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_dir / "frame_")
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f"RENDERED_7S {blend_path.name} ({scene.frame_end}f) in {time.time()-t0:.1f}s")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--render", action="store_true")
    args = p.parse_args(argv)

    fbx_dir = PROJECT_ROOT / "04_ANIMATIONS" / "rokoko_fbx"
    huss_out = PROJECT_ROOT / "04_ANIMATIONS" / "huss" / "huss_rokoko_fbx.blend"
    pat_out = PROJECT_ROOT / "04_ANIMATIONS" / "patrick" / "patrick_rokoko_fbx.blend"

    # Trim calibration T-pose (frames 1..6), cap cleanly at 210 frames (7.0s @ 30 FPS)
    # Straighten Huss yaw (-42 deg) & torso pitch (-10 deg) so he faces the front camera clearly
    retarget_fbx_to_rig(
        fbx_dir / "videoplayback.fbx",
        PROJECT_ROOT / "03_CHARACTERS" / "huss" / "huss_rig.blend",
        "Huss_Rig",
        huss_out,
        "Huss_Rokoko_FBX_Dance",
        trim_start=6,
        max_frames=210,
        hips_yaw_offset_deg=-42.0,
        spine_pitch_offset_deg=-10.0,
        is_rabbit=False,
    )
    retarget_fbx_to_rig(
        fbx_dir / "videoplayback_(1).fbx",
        PROJECT_ROOT / "03_CHARACTERS" / "patrick" / "patrick_rig.blend",
        "Patrick_Rig",
        pat_out,
        "Patrick_Rokoko_FBX_Dance",
        trim_start=6,
        max_frames=210,
        hips_yaw_offset_deg=0.0,
        spine_pitch_offset_deg=0.0,
        is_rabbit=True,
    )

    if args.render:
        render_7s_clip(huss_out, PROJECT_ROOT / "07_RENDER_PREVIEWS" / "fbx_huss_7s_frames", (0.08, 0.85, 1.0))
        render_7s_clip(pat_out, PROJECT_ROOT / "07_RENDER_PREVIEWS" / "fbx_patrick_7s_frames", (1.0, 0.35, 0.45))


if __name__ == "__main__":
    main()
