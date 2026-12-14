"""Bounce spring-physics animation driver, horror transformations, lip-sync, and safe player camera."""

from __future__ import annotations

import math
from typing import Any

import bpy

from character_builder import apply_expression
from common_utils import make_box, make_material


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


def _animate_body_transformation(
    rig: dict[str, Any],
    frame: int,
    u: float,
    total_frames: int = 24,
) -> None:
    """Keyframe gradual horror body & invisibility transformations (feet-up dissolve, ghost shimmer, glitch)."""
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
    elif state == "brainwashed":
        for h_eye in rig.get("hypno_eyes", []):
            h_eye.rotation_euler = (0.0, math.radians(360.0 * u * 2.0), 0.0)
            pulse = 0.92 + 0.22 * abs(math.sin(u * math.pi * 4.0))
            h_eye.scale = (pulse, 1.0, pulse)
            h_eye.keyframe_insert(data_path="rotation_euler", frame=frame)
            h_eye.keyframe_insert(data_path="scale", frame=frame)
    elif state == "eyes_restore":
        fade_sc = max(0.01, 1.0 - min(1.0, u * 1.45))
        for h_eye in rig.get("hypno_eyes", []):
            h_eye.rotation_euler = (0.0, math.radians(360.0 * u), 0.0)
            h_eye.scale = (fade_sc, 1.0, fade_sc)
            h_eye.keyframe_insert(data_path="rotation_euler", frame=frame)
            h_eye.keyframe_insert(data_path="scale", frame=frame)
    elif state in ("invisible", "ghost_glass"):
        ghost_mat = rig.get("ghost_mat")
        if ghost_mat and ghost_mat.node_tree:
            bsdf = ghost_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.22 + 0.06 * math.sin(u * math.pi * 6.0)
                bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)
    elif state == "ghost_fade_in":
        ghost_mat = rig.get("ghost_mat")
        if ghost_mat and ghost_mat.node_tree:
            bsdf = ghost_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Alpha" in bsdf.inputs:
                vis_prog = max(0.0, min(1.0, (u - 0.20) / 0.35))
                bsdf.inputs["Alpha"].default_value = 0.02 + 0.24 * vis_prog
                bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)
    elif state == "ghost_glitch":
        ghost_mat = rig.get("ghost_mat")
        if ghost_mat and ghost_mat.node_tree:
            bsdf = ghost_mat.node_tree.nodes.get("Principled BSDF")
            if bsdf and "Alpha" in bsdf.inputs:
                glitch_wave = abs(math.sin(frame * 1.9)) * abs(math.cos(frame * 3.1))
                bsdf.inputs["Alpha"].default_value = 0.05 if glitch_wave > 0.42 else 0.34
                bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)
    elif state == "turning_invisible":
        # 10-frame feet-up dissolve after initial reaction beat, ending cleanly on empty spot
        dissolve_start = 0.36
        dissolve_span = min(0.46, 10.0 / max(10, total_frames))
        d_u = max(0.0, min(1.0, (u - dissolve_start) / max(0.08, dissolve_span)))
        tiers = rig.get("dissolve_tiers", {})

        def _fade_tier(mats: list[Any], t0: float, t1: float) -> None:
            tier_p = max(0.0, min(1.0, (d_u - t0) / max(0.05, t1 - t0)))
            a_val = max(0.0, 1.0 - tier_p)
            for mat in mats:
                if mat and mat.node_tree:
                    bsdf = mat.node_tree.nodes.get("Principled BSDF")
                    if bsdf and "Alpha" in bsdf.inputs:
                        bsdf.inputs["Alpha"].default_value = a_val
                        bsdf.inputs["Alpha"].keyframe_insert(data_path="default_value", frame=frame)

        _fade_tier(tiers.get("legs", []), 0.0, 0.38)
        _fade_tier(tiers.get("torso", []), 0.28, 0.72)
        head_mats = list(tiers.get("head", []))
        if rig.get("face_mat") is not None:
            head_mats.append(rig["face_mat"])
        _fade_tier(head_mats, 0.60, 1.0)

        ring = rig.get("dissolve_ring")
        if ring is not None:
            active_dissolve = 0.0 < d_u < 0.99
            ring.location = (0.0, 0.0, 0.08 + d_u * 2.65 if active_dissolve else -6.0)
            ring_sc = 1.05 + 0.15 * math.sin(d_u * math.pi) if active_dissolve else 0.001
            ring.scale = (ring_sc, ring_sc, 1.0 if active_dissolve else 0.001)
            ring.keyframe_insert(data_path="location", frame=frame)
            ring.keyframe_insert(data_path="scale", frame=frame)

        for sp_idx, sp in enumerate(rig.get("dissolve_sparks", [])):
            ang = sp_idx * (math.pi / 3.0) + d_u * 4.0
            active_sp = 0.0 < d_u < 0.98
            rad = 0.55 + d_u * 0.75
            sp.location = (
                math.cos(ang) * rad if active_sp else 0.0,
                math.sin(ang) * rad if active_sp else 0.0,
                0.25 + d_u * 2.35 + (sp_idx % 2) * 0.22 if active_sp else -6.0,
            )
            sp_sc = 1.0 if active_sp else 0.001
            sp.scale = (sp_sc, sp_sc, sp_sc)
            sp.keyframe_insert(data_path="location", frame=frame)
            sp.keyframe_insert(data_path="scale", frame=frame)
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
    elif state.startswith("gyatt_"):
        gp = rig.get("gyatt_pivot")
        if gp is not None:
            if state == "gyatt_1":
                s = 0.25 if u < 0.40 else (1.75 - 0.25 * min(1.0, (u - 0.40) / 0.25) if u < 0.65 else 1.50)
            elif state == "gyatt_2":
                s = 1.50 if u < 0.40 else (2.95 - 0.30 * min(1.0, (u - 0.40) / 0.25) if u < 0.65 else 2.65)
            elif state == "gyatt_3":
                s = 2.65 + 1.55 * u + 0.14 * abs(math.sin(u * math.pi * 4.0))
            elif state == "gyatt_stuck":
                s = 4.60 + 0.28 * abs(math.sin(u * math.pi * 3.0))
            elif state == "gyatt_building":
                s = 6.40 + 1.20 * u
            elif state == "gyatt_whisper":
                s = 7.40 + 0.12 * math.sin(u * math.pi * 6.0)
            elif state == "gyatt_boom":
                pulse = 1.8 * math.sin(max(0.0, min(1.0, (u - 0.20) / 0.35)) * math.pi) if u >= 0.20 else 0.0
                s = 7.40 + pulse
            else:
                s = 1.50
            gp.scale = (s, s * 1.15, s)
            gp.keyframe_insert(data_path="scale", frame=frame)
        fc = rig.get("fart_cloud")
        br = rig.get("boom_ring")
        if state == "gyatt_boom" and (fc is not None or br is not None):
            blast_u = max(0.0, min(1.0, (u - 0.22) / 0.65)) if u >= 0.22 else 0.0
            f_sc = 0.001 + blast_u * 4.8
            r_sc = 0.001 + blast_u * 6.5
            if fc is not None:
                fc.scale = (f_sc, f_sc * 0.9, f_sc)
                fc.keyframe_insert(data_path="scale", frame=frame)
            if br is not None:
                br.scale = (r_sc, r_sc, 0.35 + blast_u * 0.45)
                br.keyframe_insert(data_path="scale", frame=frame)
    elif state in ("baby_toot", "comic_fart_puff", "mayor_rumble", "mayor_mega_fart", "everyone_fart_blast"):
        fc = rig.get("fart_cloud")
        br = rig.get("boom_ring")
        if state == "mayor_rumble":
            torso = rig.get("torso")
            if torso is not None:
                sw = 1.0 + 0.16 * abs(math.sin(u * math.pi * 8.0))
                torso.scale = (sw, sw * 1.18, 1.0)
                torso.keyframe_insert(data_path="scale", frame=frame)
        elif fc is not None:
            trig = 0.32 if state in ("baby_toot", "comic_fart_puff") else (0.38 if state == "mayor_mega_fart" else 0.20)
            if u < trig:
                f_sc, r_sc = 0.001, 0.001
            else:
                bu = min(1.0, (u - trig) / (1.0 - trig))
                if state == "baby_toot":
                    f_sc = 0.15 + math.sin(bu * math.pi) * 1.25
                    r_sc = 0.001
                elif state == "comic_fart_puff":
                    f_sc = 0.25 + math.sin(bu * math.pi) * 2.25
                    r_sc = 0.2 + bu * 2.4
                elif state == "mayor_mega_fart":
                    f_sc = 0.4 + bu * 5.6
                    r_sc = 0.5 + bu * 7.2
                else:
                    f_sc = 0.3 + bu * 4.0
                    r_sc = 0.4 + bu * 4.8
            fc.scale = (f_sc, f_sc * 0.9, f_sc)
            fc.keyframe_insert(data_path="scale", frame=frame)
            if br is not None:
                br.scale = (r_sc, r_sc, 0.35 + (u * 0.4 if r_sc > 0.05 else 0.0))
                br.keyframe_insert(data_path="scale", frame=frame)
    elif state in ("shrink_burger", "shrink_car", "shrink_tiny", "shrink_vanish", "shoe_tiny_man"):
        root = rig["root"]
        base_s = float(rig.get("base_h_scale", 1.0))
        if state == "shrink_burger":
            su = max(0.0, min(1.0, (u - 0.34) / 0.24))
            sc = base_s * (1.0 - 0.24 * (su * su * (3.0 - 2.0 * su)))
        elif state == "shrink_car":
            su = max(0.0, min(1.0, (u - 0.34) / 0.26))
            sc = base_s * (0.76 - 0.32 * (su * su * (3.0 - 2.0 * su)))
        elif state == "shrink_tiny":
            su = max(0.0, min(1.0, (u - 0.28) / 0.35))
            sc = base_s * (0.44 - 0.22 * (su * su * (3.0 - 2.0 * su)))
        elif state == "shrink_vanish":
            su = max(0.0, min(1.0, (u - 0.32) / 0.48))
            sc = base_s * (1.26 - 1.18 * (su * su * (3.0 - 2.0 * su)))
        else:
            sc = 0.24
            root.location = (0.0, -0.35, 0.86)
            root.keyframe_insert(data_path="location", frame=frame)
        root.scale = (sc, sc, sc)
        root.keyframe_insert(data_path="scale", frame=frame)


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
                math.radians(_tr("torso_yaw", i)),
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
        _animate_body_transformation(rig, frame, u, total_frames=total_frames)

        for obj in (root, torso, head, arm_l, arm_r, leg_l, leg_r):
            obj.keyframe_insert(data_path="location", frame=frame)
            obj.keyframe_insert(data_path="rotation_euler", frame=frame)

    _set_constant_face_interpolation(rig.get("face_mapping"))

    # Invisible walking still needs physical floor feedback: dust puffs + floor ripples on footfalls
    state = rig.get("body_state", "normal")
    is_invis_walker = state in ("invisible", "ghost_glass", "ghost_fade_in", "ghost_glitch", "fully_invisible")
    walks = action in ("walk", "sneak_tiptoe", "run", "walk_backward_scared", "turn_slow_horror")
    if is_invis_walker and walks and total_frames >= 6:
        dust_mat = make_material(f"{root.name}_FootDust", (0.94, 0.96, 1.0), roughness=0.75, alpha=0.55)
        ring_mat = make_material(f"{root.name}_FootRipple", (0.45, 0.94, 1.0), emission_strength=1.4, alpha=0.50)
        num_steps = 4
        for s_idx in range(num_steps):
            trig_i = min(total_frames - 1, max(1, int(((s_idx + 0.5) / num_steps) * (total_frames - 1))))
            trig_f = frame_start + trig_i
            rx = spring_track["root_x"][trig_i] if (spring_track and "root_x" in spring_track and trig_i < len(spring_track["root_x"])) else 0.0
            ry = spring_track["root_y"][trig_i] if (spring_track and "root_y" in spring_track and trig_i < len(spring_track["root_y"])) else 0.0
            sx = base_loc[0] + rx + (-0.22 if s_idx % 2 == 0 else 0.22)
            sy = base_loc[1] + ry
            puff = make_box(f"{root.name}_DustPuff_{s_idx}", (0.28, 0.28, 0.14), (sx, sy, 0.07), dust_mat, 0.04)
            rip = make_box(f"{root.name}_StepRipple_{s_idx}", (0.46, 0.46, 0.03), (sx, sy, 0.02), ring_mat, 0.01)
            for f in range(frame_start, frame_end + 1):
                dt_f = f - trig_f
                if 0 <= dt_f <= 5:
                    p = dt_f / 5.0
                    puff.scale = (0.6 + 0.9 * p, 0.6 + 0.9 * p, 1.0 - 0.7 * p)
                    puff.location = (sx, sy, 0.06 + p * 0.16)
                    rip.scale = (0.5 + 1.1 * p, 0.5 + 1.1 * p, 1.0)
                else:
                    puff.scale = (0.001, 0.001, 0.001)
                    rip.scale = (0.001, 0.001, 0.001)
                puff.keyframe_insert(data_path="scale", frame=f)
                puff.keyframe_insert(data_path="location", frame=f)
                rip.keyframe_insert(data_path="scale", frame=f)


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
    screen_shake: bool = False,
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
        "establishing_wide": (24.0, (0.0, -13.5, 4.9)),
        "medium_action": (32.0, (1.0, -9.2, 2.75)),
        "closeup_face": (36.0, (target_point[0] * 0.85, -5.85, 2.15)),
        "low_angle_dramatic": (24.0, (-0.75, -8.2, 1.25)),
        "over_shoulder": (35.0, (-1.6, -8.0, 2.60)),
        "top_down_clue": (30.0, (0.2, -5.6, 6.4)),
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
    tx0, ty0, tz0 = target_point
    end_loc = start_loc
    if movement in ("slow_push_in", "dolly_in"):
        end_loc = (sx * 0.72, sy * 0.68, sz - 0.12)
    elif movement in ("pull_back", "dolly_out"):
        end_loc = (sx * 1.22, sy * 1.28, sz + 0.50)
    elif movement in ("pan_across", "pan_follow"):
        end_loc = (sx + 1.8, sy, sz)
    elif movement == "whip_tilt":
        end_loc = (sx, sy * 0.80, sz + 0.85)
    elif movement == "whip_pan":
        end_loc = (sx + 3.1, sy * 0.92, sz)
    elif movement == "snap_zoom":
        end_loc = (sx * 0.55, sy * 0.52, sz - 0.10)
    elif movement == "crash_zoom":
        end_loc = (sx * 0.68, sy * 0.64, sz - 0.06)
    elif movement == "dolly_zoom":
        sx, sy, sz = (sx * 1.10, min(-6.5, sy * 1.20), sz)
        end_loc = (sx * 0.52, max(-3.8, sy * 0.52), max(1.35, tz0 + 0.25))
    elif movement == "crane_down":
        sx, sy, sz = (sx * 1.15, sy * 1.25, sz + 3.6)
        end_loc = (sx * 0.85, sy * 0.82, max(1.6, sz - 3.4))
    elif movement == "crane_up":
        end_loc = (sx * 1.14, sy * 1.22, sz + 2.8)
    elif movement in ("handheld_tense", "snorricam"):
        end_loc = (sx * 0.88, sy * 0.85, sz + 0.08)

    occupied = list(char_positions or [])
    cx, cy, cz = sx, sy, sz
    drift_x = (end_loc[0] - sx) * 0.012
    drift_y = (end_loc[1] - sy) * 0.012
    drift_z = (end_loc[2] - sz) * 0.010

    d0_vertigo = max(1.0, math.hypot(sx - tx0, sy - ty0))
    vertigo_start_lens = max(44.0, lens_mm * 1.45)

    total = max(1, frame_end - frame_start)
    for i, frame in enumerate(range(frame_start, frame_end + 1)):
        u = i / total
        smooth_u = u * u * (3.0 - 2.0 * u)

        if movement in ("orbit_left", "orbit_right", "drone_orbit"):
            # True curved trigonometric orbital arc around target_point (Cinema Studio style)
            max_ang = math.radians(24.0 if movement == "drone_orbit" else 20.0)
            theta = (-max_ang if movement == "orbit_left" else max_ang) * smooth_u
            dx0, dy0 = sx - tx0, sy - ty0
            cos_t, sin_t = math.cos(theta), math.sin(theta)
            cx = tx0 + dx0 * cos_t - dy0 * sin_t
            cy = ty0 + dx0 * sin_t + dy0 * cos_t
            cz = sz + (1.85 * smooth_u if movement == "drone_orbit" else 0.14 * math.sin(u * math.pi))
        elif movement == "dolly_zoom":
            # Hitchcock Vertigo: dolly closer while widening lens to lock foreground scale
            cx = sx + (end_loc[0] - sx) * smooth_u
            cy = sy + (end_loc[1] - sy) * smooth_u
            cz = sz + (end_loc[2] - sz) * smooth_u
            d_curr = max(1.0, math.hypot(cx - tx0, cy - ty0))
            cam_data.lens = max(18.0, min(72.0, vertigo_start_lens * (d_curr / d0_vertigo)))
            cam_data.keyframe_insert(data_path="lens", frame=frame)
        else:
            rate = 0.28 if movement in ("snap_zoom", "crash_zoom", "whip_pan") else 0.16
            cx = cx + (end_loc[0] - cx) * rate + drift_x
            cy = cy + (end_loc[1] - cy) * rate + drift_y
            cz = cz + (end_loc[2] - cz) * rate + drift_z

        if movement == "crash_zoom":
            punch = 1.0 - (1.0 - min(1.0, u / 0.45)) ** 3
            cam_data.lens = max(22.0, lens_mm * (1.0 + 0.68 * punch))
            cam_data.keyframe_insert(data_path="lens", frame=frame)

        # Subtle handheld / snorricam organic camera movement + shock/dissolve shakes
        if movement == "snorricam":
            hh_x = math.sin(i * 0.95) * 0.055
            hh_z = math.cos(i * 1.45) * 0.042
            cam_data.shift_x = math.sin(i * 1.2) * 0.012
            cam_data.shift_y = math.cos(i * 1.6) * 0.010
            cam_data.keyframe_insert(data_path="shift_x", frame=frame)
            cam_data.keyframe_insert(data_path="shift_y", frame=frame)
        elif movement == "handheld_tense":
            hh_x = math.sin(i * 0.85) * 0.035
            hh_z = math.cos(i * 1.15) * 0.025
        else:
            hh_x = 0.0
            hh_z = 0.0

        mid_shake = screen_shake and (0.34 <= u <= 0.68)
        crash_hit = (movement == "crash_zoom") and (0.28 <= u <= 0.52)
        shake_active = (has_shock and i < 8) or mid_shake or crash_hit
        shake_amp = 0.085 if mid_shake else (0.045 if crash_hit else 0.065)
        shake_x = math.sin(i * 2.1) * shake_amp if shake_active else 0.0
        shake_z = math.cos(i * 2.5) * (shake_amp * 0.8) if shake_active else 0.0

        safe_x, safe_y, safe_z = _push_camera_clear((cx + hh_x + shake_x, cy, cz + hh_z + shake_z), occupied)
        cam_obj.location = (safe_x, safe_y, safe_z)
        cam_obj.keyframe_insert(data_path="location", frame=frame)

        if movement in ("pan_across", "pan_follow", "whip_pan"):
            span = 1.85 if movement == "whip_pan" else 1.10
            curve_p = smooth_u if movement == "whip_pan" else (1.0 - (1.0 - u) ** 2)
            tx = tx0 - (span * 0.5) + span * curve_p
            target.location = (tx, ty0, tz0)
            target.keyframe_insert(data_path="location", frame=frame)

    return cam_obj
