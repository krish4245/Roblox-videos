"""Shared animation, beatmap, face-swap, ear-spring, and Eevee PoC render helpers."""

from __future__ import annotations

import csv
import math
from pathlib import Path

import bpy
from mathutils import Euler, Vector


FACE_CELL_MAP: dict[str, tuple[int, int]] = {
    "smiling": (0, 0),
    "happy": (1, 0),
    "hype_squint": (2, 0),
    "smug": (3, 0),
    "surprised": (0, 1),
    "blink": (1, 1),
    "angry": (2, 1),
    "talk_wide": (3, 1),
    "sad": (0, 2),
    "scared": (1, 2),
    "confused": (2, 2),
    "wink": (3, 2),
    "happy_talk": (0, 3),
    "angry_talk": (1, 3),
    "cool": (2, 3),
    "cheer": (3, 3),
}


def load_beatmap_frames(csv_path: Path, fps: int = 30) -> list[dict]:
    """Load beatmap CSV rows with frame_30fps integer keys."""
    rows: list[dict] = []
    with open(csv_path, "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "beat_index": int(r["beat_index"]),
                "bar": int(r["bar"]),
                "beat_in_bar": int(r["beat_in_bar"]),
                "timestamp_sec": float(r["timestamp_sec"]),
                "frame": int(round(float(r["timestamp_sec"]) * fps)),
                "strength": float(r["strength"]),
                "cue_type": r["cue_type"],
            })
    return rows


def _iter_action_fcurves(act: bpy.types.Action):
    """Yield every FCurve from legacy or Blender 5.x layered/channelbag actions."""
    for fc in getattr(act, "fcurves", []):
        yield fc
    for layer in getattr(act, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cb in getattr(strip, "channelbags", []):
                for fc in getattr(cb, "fcurves", []):
                    yield fc


def _force_constant_interpolation(anim_data: bpy.types.AnimData | None) -> None:
    """Set CONSTANT interpolation across both legacy FCurves and Blender 5.x Channelbags."""
    if not anim_data or not anim_data.action:
        return
    for fc in _iter_action_fcurves(anim_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def set_action_interpolation(act: bpy.types.Action, mode: str = "BEZIER") -> None:
    """Set keyframe interpolation and AUTO_CLAMPED handles across an Action (prevents overshoot)."""
    for fc in _iter_action_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = mode
            if mode == "BEZIER":
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"


def copy_pose_to_frame(arm: bpy.types.Object, src_frame: int, dst_frame: int) -> None:
    """Copy exact pose at `src_frame` to `dst_frame` so NLA loops never snap or glitch."""
    scene = bpy.context.scene
    scene.frame_set(src_frame)
    bpy.context.view_layer.update()
    snap = {}
    for pb in arm.pose.bones:
        snap[pb.name] = (pb.location.copy(), pb.rotation_euler.copy())
    for bname, (loc, rot) in snap.items():
        pb = arm.pose.bones[bname]
        pb.location = loc
        pb.rotation_euler = rot
        pb.keyframe_insert("location", frame=dst_frame)
        pb.keyframe_insert("rotation_euler", frame=dst_frame)


def keyframe_face_expression(mat_name: str, expr: str, frame: int) -> None:
    """Snap 4x4 face-sheet UV mapping node to `expr` at `frame` with zero interpolation slide."""
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.use_nodes:
        return
    mapping = mat.node_tree.nodes.get("FaceMapping")
    if not mapping:
        return
    loc = mapping.inputs["Location"]
    # Hold previous UV coordinate at frame-1 so even Bezier mode cannot slide between expressions
    if frame > 1 and mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        prev = tuple(loc.default_value)
        loc.default_value = prev
        loc.keyframe_insert("default_value", frame=frame - 1)

    col, row = FACE_CELL_MAP.get(expr, (0, 0))
    u = col * 0.25
    v = 0.75 - row * 0.25
    loc.default_value = (u, v, 0.0)
    loc.keyframe_insert("default_value", frame=frame)
    _force_constant_interpolation(mat.node_tree.animation_data)


def set_pose_degrees(
    arm: bpy.types.Object,
    frame: int,
    pose_deg: dict[str, tuple[float, float, float]],
    hips_loc: tuple[float, float, float] | None = None,
) -> None:
    """Apply XYZ Euler rotations in degrees to named pose bones and insert keyframes."""
    if hips_loc is not None and "hips" in arm.pose.bones:
        hb = arm.pose.bones["hips"]
        hb.location = Vector(hips_loc)
        hb.keyframe_insert("location", frame=frame)
    for bname, deg_xyz in pose_deg.items():
        pb = arm.pose.bones.get(bname)
        if not pb:
            continue
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = Euler(
            (math.radians(deg_xyz[0]), math.radians(deg_xyz[1]), math.radians(deg_xyz[2])),
            "XYZ",
        )
        pb.keyframe_insert("rotation_euler", frame=frame)


def enforce_floor_contact(arm: bpy.types.Object, frame_start: int, frame_end: int, sole_clearance: float = 0.0) -> None:
    """Prevent foot/toe bones from dipping below Z=0 by shifting `hips.location.z` per frame."""
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hips = arm.pose.bones.get("hips")
    if not hips:
        return

    foot_bones = [b for b in ("foot.L", "foot.R", "toe.L", "toe.R") if b in arm.pose.bones]
    for f in range(frame_start, frame_end + 1):
        scene.frame_set(f)
        depsgraph.update()
        min_z = 999.0
        for bname in foot_bones:
            pb = arm.pose.bones[bname]
            # Check world Z of bone head and tail (sole bottom sits ~0.03m below foot tail in rest pose)
            w_head = arm.matrix_world @ pb.head
            w_tail = arm.matrix_world @ pb.tail
            sole_offset = 0.03 if "toe" in bname or "foot" in bname else 0.0
            min_z = min(min_z, w_head.z - 0.10, w_tail.z - sole_offset)
        if min_z < sole_clearance:
            hips.location.z += (sole_clearance - min_z)
            hips.keyframe_insert("location", index=2, frame=f)


def add_rabbit_ear_followthrough(arm: bpy.types.Object, frame_start: int, frame_end: int) -> None:
    """Layer springy lag onto Patrick's 3-segment ears & tail based on vertical bounce + head turn."""
    scene = bpy.context.scene
    prev_hips_z = 0.0
    prev_head_z = 0.0
    for f in range(frame_start, frame_end + 1):
        scene.frame_set(f)
        hips = arm.pose.bones.get("hips")
        head = arm.pose.bones.get("head")
        hips_z = hips.location.z if hips else 0.0
        head_z = head.rotation_euler.z if head else 0.0
        vel_z = hips_z - prev_hips_z
        vel_yaw = head_z - prev_head_z
        prev_hips_z = hips_z
        prev_head_z = head_z

        for side, sx in (("L", 1.0), ("R", -1.0)):
            b1 = arm.pose.bones.get(f"ear.{side}.01")
            b2 = arm.pose.bones.get(f"ear.{side}.02")
            b3 = arm.pose.bones.get(f"ear.{side}.03")
            if b1:
                b1.rotation_euler = Euler((
                    math.radians(5.0) - max(-0.25, min(0.25, vel_z * 1.4)),
                    math.radians(sx * 7.0) - max(-0.2, min(0.2, vel_yaw * 0.25)),
                    0.0,
                ), "XYZ")
                b1.keyframe_insert("rotation_euler", frame=f)
            if b2:
                b2.rotation_euler = Euler((
                    math.radians(7.0) - max(-0.35, min(0.35, vel_z * 2.0)),
                    math.radians(sx * 3.0) - max(-0.3, min(0.3, vel_yaw * 0.35)),
                    0.0,
                ), "XYZ")
                b2.keyframe_insert("rotation_euler", frame=f)
            if b3:
                b3.rotation_euler = Euler((
                    math.radians(8.0) - max(-0.45, min(0.45, vel_z * 2.4)),
                    -max(-0.35, min(0.35, vel_yaw * 0.45)),
                    0.0,
                ), "XYZ")
                b3.keyframe_insert("rotation_euler", frame=f)

        tail = arm.pose.bones.get("tail.01")
        if tail:
            tail.rotation_euler = Euler((-vel_z * 2.5, math.sin(f * 0.25) * 0.12, 0.0), "XYZ")
            tail.keyframe_insert("rotation_euler", frame=f)


def setup_neutral_poc_stage(accent_rgb: tuple[float, float, float]) -> None:
    """Create a clean 16:9 neutral dance stage (<= 4 GB VRAM safe Eevee + AgX + Glare)."""
    scene = bpy.context.scene
    avail = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("PoC_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.015, 0.02, 0.035, 1.0)
        bg.inputs["Strength"].default_value = 0.7

    # Studio circular stage + subtle rim ring
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.0, depth=0.16, location=(0.0, 0.0, -0.08))
    stage = bpy.context.active_object
    stage.name = "PoC_Stage"
    stage_mat = bpy.data.materials.new("PoC_Stage_Mat")
    stage_mat.use_nodes = True
    bsdf = stage_mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.08, 0.09, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.28
    stage.data.materials.append(stage_mat)

    bpy.ops.mesh.primitive_torus_add(major_radius=2.95, minor_radius=0.04, location=(0.0, 0.0, 0.01))
    ring = bpy.context.active_object
    ring.name = "PoC_Stage_Rim"
    ring_mat = bpy.data.materials.new("PoC_Rim_Mat")
    ring_mat.use_nodes = True
    r_bsdf = ring_mat.node_tree.nodes.get("Principled BSDF")
    r_bsdf.inputs["Base Color"].default_value = (*accent_rgb, 1.0)
    r_bsdf.inputs["Emission Color"].default_value = (*accent_rgb, 1.0)
    r_bsdf.inputs["Emission Strength"].default_value = 3.5
    ring.data.materials.append(ring_mat)

    # 3-point lighting
    bpy.ops.object.light_add(type="AREA", location=(2.6, -4.4, 3.8))
    key = bpy.context.active_object
    key.data.energy = 680
    key.data.size = 2.8
    key.rotation_euler = (math.radians(56), 0.0, math.radians(30))

    bpy.ops.object.light_add(type="AREA", location=(-3.0, -3.5, 2.5))
    fill = bpy.context.active_object
    fill.data.energy = 260
    fill.data.size = 3.2
    fill.rotation_euler = (math.radians(65), 0.0, math.radians(-38))

    bpy.ops.object.light_add(type="AREA", location=(0.0, 3.4, 3.2))
    rim = bpy.context.active_object
    rim.data.energy = 520
    rim.data.color = accent_rgb
    rim.data.size = 2.4
    rim.rotation_euler = (math.radians(-52), 0.0, math.radians(180))

    # Full-body front-facing 16:9 camera (35mm, feet to ears comfortably framed)
    bpy.ops.object.camera_add(location=(0.0, -5.2, 1.32), rotation=(math.radians(88), 0.0, 0.0))
    cam = bpy.context.active_object
    cam.name = "PoC_Cam"
    cam.data.lens = 35
    scene.camera = cam
