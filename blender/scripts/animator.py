"""Bounce spring-physics animation driver, horror transformations, lip-sync, and safe player camera."""

from __future__ import annotations

import math
from typing import Any

import bpy

from character_builder import apply_expression


def _set_constant_face_interpolation(face_mapping: bpy.types.Node | None) -> None:
    """Force UV face-sheet swaps to snap cleanly frame-by-frame without sliding."""
    if face_mapping is None:
        return
    nt = face_mapping.id_data
    anim = getattr(nt, "animation_data", None)
    if anim is None or anim.action is None:
        return
    for fc in getattr(anim.action, "fcurves", []):
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"


def _animate_body_transformation(rig: dict[str, Any], frame: int, u: float) -> None:
    """Keyframe gradual horror body transformations (transparent feet, vanishing hands, turning black)."""
    state = rig.get("body_state", "normal")
    if state == "transparent_feet":
        leg_mat = rig.get("leg_mat")
        if leg_mat and leg_mat.node_tree:
            bsdf = leg_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = max(0.14, 0.85 - 0.70 * u)
                bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)
    elif state == "no_hands":
        hand_mat = rig.get("hand_mat")
        if hand_mat and hand_mat.node_tree:
            bsdf = hand_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = max(0.0, 0.78 * (1.0 - min(1.0, u * 1.25)))
                bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)
        sc = max(0.04, 1.0 - min(0.96, u * 1.2))
        for h_key in ("hand_l", "hand_r"):
            h_obj = rig.get(h_key)
            if h_obj is not None:
                h_obj.scale = (sc, sc, sc)
                h_obj.keyframe_insert(data_path="scale", frame=frame)
    elif state == "turning_black":
        dark_fac = min(1.0, u * 1.15)
        for mat in rig.get("darken_mats", []):
            if not mat or not mat.node_tree:
                continue
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Base Color" in bsdf.inputs:
                orig = getattr(mat, "_orig_base_col", None)
                if orig is None:
                    orig = tuple(bsdf.inputs["Base Color"].default_value)
                    mat["_orig_base_col"] = orig
                target = (0.004, 0.004, 0.008, 1.0)
                bsdf.inputs["Base Color"].default_value = tuple(
                    orig[c] + (target[c] - orig[c]) * dark_fac for c in range(4)
                )
                bsdf.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=frame)


def animate_character(
    rig: dict[str, Any],
    action: str,
    expression: str,
    frame_start: int,
    frame_end: int,
    lipsync_values: list[float],
    char_index: int = 0,
    spring_track: dict[str, list[float]] | None = None,
) -> None:
    """Animate R6 actor via Bounce damped-spring curves + transformations + face anticipation + lip-sync."""
    root = rig["root"]
    torso = rig["torso"]
    head = rig["head"]
    arm_l = rig["arm_l"]
    arm_r = rig["arm_r"]
    leg_l = rig["leg_l"]
    leg_r = rig["leg_r"]

    base_loc = tuple(root.location)
    base_yaw = root.rotation_euler.z
    total_frames = max(1, frame_end - frame_start + 1)

    def _tr(key: str, idx: int, default: float = 0.0) -> float:
        if spring_track and key in spring_track and idx < len(spring_track[key]):
            return float(spring_track[key][idx])
        return default

    for i, frame in enumerate(range(frame_start, frame_end + 1)):
        u = i / max(1, total_frames - 1)
        if spring_track:
            root.location = (
                base_loc[0] + _tr("root_x", i),
                base_loc[1] + _tr("root_y", i),
                base_loc[2] + _tr("root_z", i),
            )
            root.rotation_euler = (0.0, 0.0, base_yaw + math.radians(_tr("root_yaw", i)))
            torso.rotation_euler = (
                math.radians(_tr("torso_pitch", i)),
                math.radians(_tr("torso_roll", i)),
                0.0,
            )
            head.rotation_euler = (
                math.radians(_tr("head_nod", i)),
                0.0,
                math.radians(_tr("head_turn", i)),
            )
            # XZY order on limbs: (swing_X, twist_Z, raise_Y)
            arm_l.rotation_euler = (
                math.radians(_tr("larm_swing", i)),
                math.radians(_tr("larm_raise", i)),
                0.0,
            )
            arm_r.rotation_euler = (
                math.radians(_tr("rarm_swing", i)),
                math.radians(_tr("rarm_raise", i)),
                0.0,
            )
            leg_l.rotation_euler = (math.radians(_tr("lleg_swing", i)), 0.0, 0.0)
            leg_r.rotation_euler = (math.radians(_tr("rleg_swing", i)), 0.0, 0.0)
        else:
            breathe = math.sin(u * math.pi * 2.0 + char_index)
            root.location = (base_loc[0], base_loc[1], base_loc[2] + abs(breathe) * 0.03)
            head.rotation_euler = (0.0, breathe * 0.08, 0.0)

        lip_idx = min(len(lipsync_values) - 1, i) if lipsync_values else -1
        mouth_open = float(lipsync_values[lip_idx]) if lip_idx >= 0 else 0.0

        blink_now = (
            expression not in ("surprised", "scared", "crying")
            and ((frame + char_index * 7) % 24 in (18, 19))
            and total_frames > 4
        )
        apply_expression(rig, expression, mouth_open=mouth_open, is_blink=blink_now, frame=frame)
        _animate_body_transformation(rig, frame, u)

        for obj in (root, torso, head, arm_l, arm_r, leg_l, leg_r):
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)

    _set_constant_face_interpolation(rig.get("face_mapping"))


def _push_camera_clear(
    pos: tuple[float, float, float],
    char_positions: list[tuple[float, float, float]],
    min_clearance: float = 2.05,
) -> tuple[float, float, float]:
    """Ensure camera stays in front of actors (y <= -2.3) and outside character bodies."""
    cx, cy, cz = pos
    cy = min(cy, -2.35)
    for ax, ay, _az in char_positions:
        dx = cx - ax
        dy = cy - ay
        dist = math.hypot(dx, dy)
        if dist < min_clearance:
            # Push camera straight forward toward viewer (-Y) so nobody clips the lens
            cy = min(cy, ay - min_clearance)
    return (cx, cy, max(0.85, cz))


def setup_animated_camera(
    angle_preset: str,
    movement: str,
    frame_start: int,
    frame_end: int,
    target_point: tuple[float, float, float] = (0.0, 0.0, 1.75),
    has_shock: bool = False,
    distance_scale: float = 1.0,
    char_positions: list[tuple[float, float, float]] | None = None,
) -> bpy.types.Object:
    """Create cinematic Player Camera with character-clearance guard, handheld & horror moves."""
    scene = bpy.context.scene
    target = bpy.data.objects.new("CameraTarget", None)
    scene.collection.objects.link(target)
    target.location = target_point

    cam_data = bpy.data.cameras.new(name="StudioCamera")
    cam_obj = bpy.data.objects.new(name="StudioCamera", object_data=cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    angle_configs = {
        "establishing_wide": (26.0, (0.0, -13.5, 4.9)),
        "medium_action": (32.0, (1.0, -9.2, 2.75)),
        "closeup_face": (46.0, (target_point[0] * 0.9, -4.35, 2.15)),
        "low_angle_dramatic": (28.0, (-0.75, -8.2, 1.25)),
        "over_shoulder": (34.0, (-1.6, -8.0, 2.60)),
        "top_down_clue": (32.0, (0.2, -5.6, 6.4)),
    }
    lens_mm, base_loc = angle_configs.get(angle_preset, angle_configs["medium_action"])
    start_loc = (
        base_loc[0] * distance_scale,
        base_loc[1] * distance_scale,
        base_loc[2] + (distance_scale - 1.0) * 1.1,
    )
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.1
    cam_data.clip_end = 150.0
    # Zero depth-of-field blur (laSenu rule: keep edges crisp at phone size)
    cam_data.dof.use_dof = False

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    sx, sy, sz = start_loc
    end_loc = start_loc
    if movement in ("slow_push_in", "dolly_in"):
        end_loc = (sx * 0.72, sy * 0.68, sz - 0.12)
    elif movement in ("pull_back", "dolly_out"):
        end_loc = (sx * 1.22, sy * 1.28, sz + 0.50)
    elif movement == "orbit_left":
        end_loc = (sx - 2.0, sy - 0.3, sz + 0.10)
    elif movement == "orbit_right":
        end_loc = (sx + 2.0, sy - 0.3, sz + 0.10)
    elif movement in ("pan_across", "pan_follow"):
        end_loc = (sx + 1.8, sy, sz)
    elif movement == "whip_tilt":
        end_loc = (sx, sy * 0.80, sz + 0.85)
    elif movement == "snap_zoom":
        end_loc = (sx * 0.55, sy * 0.52, sz - 0.10)
    elif movement == "crane_down":
        sx, sy, sz = (sx * 1.15, sy * 1.25, sz + 3.6)
        end_loc = (sx * 0.85, sy * 0.82, max(1.6, sz - 3.4))
    elif movement == "handheld_tense":
        end_loc = (sx * 0.88, sy * 0.85, sz + 0.08)

    occupied = list(char_positions or [])
    cx, cy, cz = sx, sy, sz
    drift_x = (end_loc[0] - sx) * 0.012
    drift_y = (end_loc[1] - sy) * 0.012
    drift_z = (end_loc[2] - sz) * 0.010

    total = max(1, frame_end - frame_start)
    for i, frame in enumerate(range(frame_start, frame_end + 1)):
        u = i / total
        rate = 0.28 if movement == "snap_zoom" else 0.16
        cx = cx + (end_loc[0] - cx) * rate + drift_x
        cy = cy + (end_loc[1] - cy) * rate + drift_y
        cz = cz + (end_loc[2] - cz) * rate + drift_z

        # Subtle handheld movement on tense scenes or impact shake on shock
        hh_x = math.sin(i * 0.85) * 0.035 if movement == "handheld_tense" else 0.0
        hh_z = math.cos(i * 1.15) * 0.025 if movement == "handheld_tense" else 0.0
        shake_x = math.sin(i * 1.9) * 0.065 if has_shock and i < 8 else 0.0
        shake_z = math.cos(i * 2.3) * 0.050 if has_shock and i < 8 else 0.0

        safe_x, safe_y, safe_z = _push_camera_clear((cx + hh_x + shake_x, cy, cz + hh_z + shake_z), occupied)
        cam_obj.location = (safe_x, safe_y, safe_z)
        cam_obj.keyframe_insert(data_path="location", frame=frame)

        if movement in ("pan_across", "pan_follow"):
            tx = target_point[0] - 0.55 + 1.10 * (1.0 - (1.0 - u) ** 2)
            target.location = (tx, target_point[1], target_point[2])
            target.keyframe_insert(data_path="location", frame=frame)

    return cam_obj
