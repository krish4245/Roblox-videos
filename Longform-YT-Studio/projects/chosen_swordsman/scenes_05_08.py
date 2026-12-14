"""Blender 5.3 Eevee scene builders for Scenes 5-8 of THE CHOSEN SWORDSMAN (Summit Trials, 7-Stage Armor Transformation, Cliffhanger)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

STUDIO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = STUDIO_ROOT / "cinema_engine" / "blender_scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from roblox_fantasy_kit import (
    add_box,
    add_cone,
    add_cyl,
    animate_speech_and_blink,
    build_character,
    build_legendary_sword,
    build_summit_platform,
    clear_scene,
    create_cinema_camera,
    hand_world,
    make_mat,
    mark_cut_interpolation,
    render_and_stills,
    rgba,
    set_camera_shot,
    set_lighting_rig,
    setup_scene_base,
    smoothstep,
)


def _walk_pose(rig: dict[str, Any], frame: int, loc: tuple[float, float, float], yaw_deg: float, phase: float, speed_amp: float = 32.0, lean_deg: float = 4.0) -> None:
    bob = abs(math.sin(phase)) * 0.06
    rig["root"].location = (loc[0], loc[1], loc[2] + bob)
    rig["root"].rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    rig["root"].keyframe_insert(data_path="location", frame=frame)
    rig["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
    rig["torso"].rotation_euler = (math.radians(lean_deg), 0.0, 0.0)
    rig["torso"].keyframe_insert(data_path="rotation_euler", frame=frame)
    sw = math.sin(phase) * speed_amp
    rig["leg_l"].rotation_euler = (math.radians(sw), 0.0, 0.0)
    rig["leg_r"].rotation_euler = (math.radians(-sw), 0.0, 0.0)
    rig["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
    rig["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
    rig["arm_l"].rotation_euler = (math.radians(-sw * 0.8), 0.0, 0.0)
    rig["arm_r"].rotation_euler = (math.radians(sw * 0.8), 0.0, 0.0)
    rig["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
    rig["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)


def _animate_fogs(summit: dict[str, Any], frame: int, u: float, speed: float = 1.0) -> None:
    for fg, fx, fy, i in summit["fogs"]:
        ang = i * (math.pi / 3.0) + u * 0.8 * speed
        fg.location = (math.cos(ang) * 14.0, math.sin(ang) * 14.0, -0.6 + (i % 2) * 1.2 + math.sin(u * 6.0 + i) * 0.25)
        fg.rotation_euler = (0.0, 0.0, ang)
        fg.keyframe_insert(data_path="location", frame=frame)
        fg.keyframe_insert(data_path="rotation_euler", frame=frame)


def build_scene_05(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 5 (2:34-3:15): Golden sunlight, sword hero orbit, Darius red-faced strains, kick rock, leaves Alex behind."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.14, 0.22, 0.34), horizon_strength=0.80)
    set_lighting_rig(scene, sun_energy=2.8, sun_color=(1.0, 0.88, 0.62), sun_rot_deg=(40.0, 20.0, -35.0), rim_energy=320.0)
    summit = build_summit_platform(scene)
    sword = build_legendary_sword(scene, (0.0, 0.0, 2.58))
    cam, tgt, cam_d = create_cinema_camera(scene)

    # Golden sunlight god-ray shaft breaking through clouds onto sword (subtle crisp sheen)
    ray_m = make_mat("GoldenRay", (1.0, 0.86, 0.45), rough=0.5, emit=0.9, alpha=0.045)
    add_cone("SunShaftBeam", 1.35, 0.4, 8.8, (0.0, 0.0, 5.2), ray_m, verts=16)

    darius = build_character(scene, "Darius", "darius")
    marcus = build_character(scene, "Marcus", "marcus")
    alex = build_character(scene, "Alex", "alex_servant")
    skin_bsdf = darius["skin_mat"].node_tree.nodes.get("Principled BSDF")

    b_map = {b["id"]: b["start_sec"] - t0 for b in beats}
    kick_t = b_map["s5_04"] - 0.55
    leave_t = b_map["s5_06"] + 2.2
    cut_frames = {
        max(2, int(round((b_map["s5_01"] + 0.5) * fps))),
        max(2, int(round((b_map["s5_02"] - 0.5) * fps))),
        max(2, int(round(kick_t * fps))),
        max(2, int(round((b_map["s5_06"] - 0.3) * fps))),
    }

    for idx, frame in enumerate(range(1, total_frames + 1)):
        t_loc = idx / fps
        t_global = t0 + t_loc
        u = idx / max(1, total_frames - 1)
        _animate_fogs(summit, frame, u, 0.9)

        for rig, roles in ((darius, {"DARIUS"}), (marcus, {"MARCUS"}), (alex, {"ALEX"})):
            animate_speech_and_blink(rig, frame, t_global, beats, roles)

        # Marcus stands observing near edge
        marcus["root"].location = (2.4, 2.2, 0.68)
        marcus["root"].rotation_euler = (0.0, 0.0, math.radians(-128.0))
        marcus["root"].keyframe_insert(data_path="location", frame=frame)
        marcus["root"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Alex patiently holds pack near rear steps until ordered to stay
        alex["root"].location = (-3.8, -1.8, 0.38)
        alex["root"].rotation_euler = (0.0, 0.0, math.radians(105.0))
        alex["root"].keyframe_insert(data_path="location", frame=frame)
        alex["root"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Darius action beats: approach -> pull 1 -> pull 2 (red face!) -> pull 3 scream -> kick rock -> point at Alex -> walk down
        redness = 0.0
        if t_loc < b_map["s5_01"]:
            # Approaches excitedly
            ap = smoothstep(t_loc / max(0.5, b_map["s5_01"]))
            _walk_pose(darius, frame, (-3.4 + 2.25 * ap, 0.0, 0.68), 90.0, t_loc * 6.0)
        elif t_loc < kick_t - 0.3:
            # Gripping & straining! 3 failed heave pulses; face turns red
            pu = (t_loc - b_map["s5_01"]) / max(1.0, kick_t - 0.3 - b_map["s5_01"])
            heave = math.sin(pu * math.pi * 5.0)
            tremble = math.sin(t_loc * 34.0) * 2.5 if heave > 0.1 else 0.0
            redness = smoothstep(min(1.0, pu * 1.4))
            darius["root"].location = (-1.15, 0.0, 0.68)
            darius["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))
            darius["root"].keyframe_insert(data_path="location", frame=frame)
            darius["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["torso"].rotation_euler = (math.radians(18.0 - 24.0 * max(0.0, heave) + tremble), 0.0, 0.0)
            darius["torso"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["leg_l"].rotation_euler = (math.radians(16.0), 0.0, 0.0)
            darius["leg_r"].rotation_euler = (math.radians(-16.0), 0.0, 0.0)
            darius["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["arm_l"].rotation_euler = (math.radians(-92.0 + tremble), math.radians(12.0), 0.0)
            darius["arm_r"].rotation_euler = (math.radians(-92.0 - tremble), math.radians(-12.0), 0.0)
            darius["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        elif t_loc < b_map["s5_05"]:
            # Kicks rock in frustration!
            ku = min(1.0, (t_loc - (kick_t - 0.3)) / 0.8)
            kick_ang = -68.0 * math.sin(ku * math.pi)
            darius["root"].location = (-1.28, 0.0, 0.68)
            darius["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))
            darius["root"].keyframe_insert(data_path="location", frame=frame)
            darius["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["leg_r"].rotation_euler = (math.radians(kick_ang), 0.0, 0.0)
            darius["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["arm_l"].rotation_euler = (math.radians(-35.0), 0.0, 0.0)
            darius["arm_r"].rotation_euler = (math.radians(-42.0), 0.0, 0.0)
            darius["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            redness = 0.65
        elif t_loc < leave_t:
            # Turns toward Marcus / points fiercely at Alex
            pt = smoothstep(min(1.0, max(0.0, (t_loc - b_map["s5_06"]) / 0.6)))
            darius["root"].location = (-1.45, -0.35, 0.68)
            darius["root"].rotation_euler = (0.0, 0.0, math.radians(-20.0 - 45.0 * pt))
            darius["root"].keyframe_insert(data_path="location", frame=frame)
            darius["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["arm_r"].rotation_euler = (math.radians(-85.0 * pt), 0.0, 0.0)
            darius["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            darius["leg_r"].rotation_euler = (0.0, 0.0, 0.0)
            darius["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        else:
            # Darius & Marcus descend down steps away from Alex
            du = (t_loc - leave_t) / max(0.5, dur - leave_t)
            _walk_pose(darius, frame, (-1.45 - 4.2 * smoothstep(du), -0.35 - 3.6 * smoothstep(du), 0.68 - 0.65 * smoothstep(du)), -140.0, t_loc * 6.0)
            _walk_pose(marcus, frame, (2.4 - 4.8 * smoothstep(du), 2.2 - 5.2 * smoothstep(du), 0.68 - 0.65 * smoothstep(du)), -145.0, t_loc * 6.0 + 1.0)

        if skin_bsdf:
            base_skin = (0.88 * (1.0 - 0.08 * redness) + 0.96 * 0.08 * redness, 0.68 * (1.0 - 0.55 * redness), 0.52 * (1.0 - 0.65 * redness))
            skin_bsdf.inputs["Base Color"].default_value = rgba(base_skin)
            skin_bsdf.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=frame)

        # Camera sequence
        if t_loc < b_map["s5_01"] + 0.5:
            # Slow circle around legendary sword
            ang = math.radians(-30.0 + 90.0 * (t_loc / max(1.0, b_map["s5_01"] + 0.5)))
            set_camera_shot(cam, tgt, cam_d, frame, (math.sin(ang) * 4.8, -math.cos(ang) * 4.8, 2.7), (0.0, 0.0, 2.1), lens=42.0)
        elif t_loc < b_map["s5_02"] - 0.5:
            set_camera_shot(cam, tgt, cam_d, frame, (-0.2, -4.6, 2.2), (-0.5, 0.0, 2.0), lens=44.0)
        elif t_loc < kick_t:
            # Dramatic face-strain close-up!
            set_camera_shot(cam, tgt, cam_d, frame, (0.45, -2.8, 2.92), (-0.95, 0.0, 2.75), lens=54.0)
        elif t_loc < b_map["s5_06"] - 0.3:
            set_camera_shot(cam, tgt, cam_d, frame, (-0.5, -5.2, 2.2), (-0.6, 0.0, 1.8), lens=38.0)
        else:
            set_camera_shot(cam, tgt, cam_d, frame, (-5.4, 2.2, 2.5), (-2.4, -1.2, 1.6), lens=36.0)

    mark_cut_interpolation(cam, tgt, cam_d, {cf - 1 for cf in cut_frames})
    stills = [
        (str(stills_dir / "s5_sword_sunlight.png"), 2.0),
        (str(stills_dir / "s5_darius_strain_red.png"), b_map["s5_02"] + 0.5),
        (str(stills_dir / "s5_darius_kicks.png"), b_map["s5_04"] + 0.4),
    ]
    render_and_stills(scene, stills, fps)


def build_scene_06(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 6 (3:15-3:51): Wind builds, runes glow on approach, eye close-up, mountain trembles, stone cracks & huge energy burst."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.05, 0.09, 0.16), horizon_strength=0.62)
    sun_d, rim_d = set_lighting_rig(scene, sun_energy=1.5, sun_color=(0.75, 0.85, 1.0), sun_rot_deg=(45.0, 18.0, -30.0), rim_energy=280.0, rim_color=(0.30, 0.86, 1.0))
    summit = build_summit_platform(scene)
    sword = build_legendary_sword(scene, (0.0, 0.0, 2.58))
    cam, tgt, cam_d = create_cinema_camera(scene)

    alex = build_character(scene, "Alex", "alex_servant")
    floor_bsdf = summit["floor_rune_mat"].node_tree.nodes.get("Principled BSDF")
    sword_rune_bsdf = sword["rune_mat"].node_tree.nodes.get("Principled BSDF")

    # Energy burst dome & light pillar (scaled zero until sword comes free!)
    burst_gold_m = make_mat("BurstGold", (1.0, 0.84, 0.28), rough=0.1, emit=6.0, alpha=0.45)
    burst_blue_m = make_mat("BurstBlue", (0.28, 0.88, 1.0), rough=0.1, emit=5.5, alpha=0.38)
    energy_pillar = add_cyl("AwakeningPillar", 1.35, 18.0, (0.0, 0.0, 9.0), burst_blue_m, verts=20)
    energy_wave = add_cyl("AwakeningShockwave", 1.0, 0.25, (0.0, 0.0, 1.2), burst_gold_m, verts=24)
    burst_pt = bpy.data.lights.new("SummitBurstLight", type="POINT")
    burst_pt.energy = 60.0
    burst_pt.color = (0.95, 0.88, 0.50)
    bpo = bpy.data.objects.new("SummitBurstLight", burst_pt)
    scene.collection.objects.link(bpo)
    bpo.location = (0.0, 0.0, 2.4)

    b_map = {b["id"]: b["start_sec"] - t0 for b in beats}
    touch_t = b_map["s6_03"] - 0.8
    pull_start = b_map["s6_06"] + 0.3
    crack_t = pull_start + 3.2
    erupt_t = crack_t + 0.8

    cut_frames = {
        max(2, int(round((b_map["s6_02"] - 0.6) * fps))),
        max(2, int(round(touch_t * fps))),
        max(2, int(round(pull_start * fps))),
        max(2, int(round(erupt_t * fps))),
    }

    for idx, frame in enumerate(range(1, total_frames + 1)):
        t_loc = idx / fps
        t_global = t0 + t_loc
        u = idx / max(1, total_frames - 1)
        _animate_fogs(summit, frame, u, speed=2.6)
        animate_speech_and_blink(alex, frame, t_global, beats, {"ALEX"})

        floor_e = 0.25
        sword_e = 0.45
        pill_s = 0.001
        wave_s = 0.001
        burst_e = 60.0
        sword_loc = (0.0, 0.0, 2.58)
        sword_rot = (0.0, 0.0, 0.0)
        shake = 0.0

        if t_loc < b_map["s6_02"] - 0.6:
            # Slowly approaches the sword; symbols begin glowing softly
            au = smoothstep(t_loc / max(1.0, b_map["s6_02"] - 0.6))
            _walk_pose(alex, frame, (-4.2 + 2.85 * au, 0.0, 0.68), 90.0, t_loc * 3.8, speed_amp=22.0)
            sword_e = 0.6 + 1.8 * au
        elif t_loc < touch_t:
            # Steps back surprised ("Wait... is it reacting to me?"), then reaches slowly
            ru = (t_loc - (b_map["s6_02"] - 0.6)) / max(0.5, touch_t - (b_map["s6_02"] - 0.6))
            ax = -1.35 - 0.25 * math.sin(min(1.0, ru * 1.4) * math.pi)
            _walk_pose(alex, frame, (ax, 0.0, 0.68), 90.0, 0.0, speed_amp=0.0, lean_deg=4.0)
            reach = smoothstep(max(0.0, (ru - 0.55) / 0.45))
            alex["arm_r"].rotation_euler = (math.radians(-86.0 * reach), 0.0, 0.0)
            alex["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            sword_e = 2.4 + 0.8 * math.sin(t_loc * 6.0)
        elif t_loc < pull_start:
            # Hand touches hilt -> mountain trembles & ancient runes light across stone platform!
            tu = (t_loc - touch_t) / max(0.5, pull_start - touch_t)
            shake = 0.05 if tu < 0.35 else 0.015
            _walk_pose(alex, frame, (-1.35, 0.0, 0.68), 90.0, 0.0, speed_amp=0.0, lean_deg=2.0)
            if tu < 0.55:
                alex["head"].rotation_euler = (math.radians(6.0), 0.0, math.radians(math.sin(t_loc * 3.2) * 32.0))
            else:
                alex["head"].rotation_euler = (math.radians(0.0), 0.0, 0.0)
            alex["head"].keyframe_insert(data_path="rotation_euler", frame=frame)
            floor_e = 0.4 + 3.2 * smoothstep(min(1.0, tu * 2.0))
            sword_e = 3.2
            burst_e = 180.0
        elif t_loc < erupt_t:
            # Alex grabs handle & strains twice; rock begins cracking!
            pu = (t_loc - pull_start) / max(0.5, erupt_t - pull_start)
            ax = -1.16
            alex["root"].location = (ax, 0.0, 0.68)
            alex["root"].rotation_euler = (0.0, 0.0, math.radians(90.0))
            alex["root"].keyframe_insert(data_path="location", frame=frame)
            alex["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
            strain = math.sin(pu * math.pi * 2.5) if pu > 0.25 else 0.0
            trem = math.sin(t_loc * 38.0) * 2.8 if pu > 0.35 else 0.0
            torso_p = 18.0 - 24.0 * max(0.0, strain) + trem
            arm_sw = -92.0 - 28.0 * smoothstep(max(0.0, (pu - 0.68) / 0.32))
            alex["torso"].rotation_euler = (math.radians(torso_p), 0.0, 0.0)
            alex["torso"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["leg_l"].rotation_euler = (math.radians(16.0), 0.0, 0.0)
            alex["leg_r"].rotation_euler = (math.radians(-16.0), 0.0, 0.0)
            alex["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["arm_l"].rotation_euler = (math.radians(arm_sw), math.radians(12.0), 0.0)
            alex["arm_r"].rotation_euler = (math.radians(arm_sw), math.radians(-12.0), 0.0)
            alex["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)

            # Rock crack chunks shudder & fly outward after crack_t
            crack_p = smoothstep(max(0.0, (t_loc - crack_t) / max(0.2, erupt_t - crack_t)))
            for ch, ang, (bx, by, bz) in summit["crack_chunks"]:
                vib = math.sin(t_loc * 48.0) * 0.04 if t_loc > crack_t - 0.8 else 0.0
                ch.location = (bx + math.cos(ang) * (2.6 * crack_p + vib), by + math.sin(ang) * (2.6 * crack_p + vib), bz + 1.1 * crack_p)
                ch.rotation_euler = (crack_p * 3.0, crack_p * 2.4, 0.0)
                ch.keyframe_insert(data_path="location", frame=frame)
                ch.keyframe_insert(data_path="rotation_euler", frame=frame)

            hr = hand_world(ax, 0.0, 0.68, 90.0, torso_p, arm_sw, -12.0, True)
            hl = hand_world(ax, 0.0, 0.68, 90.0, torso_p, arm_sw, 12.0, False)
            mid = (hr + hl) * 0.5
            sword_loc = (
                0.0 + (mid.x - 0.0) * crack_p,
                0.0 + (mid.y - 0.0) * crack_p,
                2.58 + max(0.0, mid.z - 2.58) * crack_p + 0.65 * crack_p,
            )
            sword_rot = (math.radians(trem * 0.5), 0.0, math.radians(90.0))
            floor_e = 3.5 + 3.0 * crack_p
            sword_e = 3.5 + 3.0 * crack_p
            burst_e = 260.0 + 1800.0 * crack_p
            shake = 0.07 * crack_p
        else:
            # SLOW-MOTION GIGANTIC GOLDEN & BLUE ENERGY ERUPTION!
            eu = (t_loc - erupt_t) / max(0.5, dur - erupt_t)
            se = smoothstep(eu)
            ax = -1.16
            alex["root"].location = (ax, 0.0, 0.68 + 0.18 * se)
            alex["root"].rotation_euler = (0.0, 0.0, math.radians(90.0 - 35.0 * se))
            alex["root"].keyframe_insert(data_path="location", frame=frame)
            alex["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
            torso_p = -8.0
            arm_r_sw = -142.0 - 16.0 * se
            alex["torso"].rotation_euler = (math.radians(torso_p), 0.0, 0.0)
            alex["arm_r"].rotation_euler = (math.radians(arm_r_sw), math.radians(-16.0), 0.0)
            alex["arm_l"].rotation_euler = (math.radians(-115.0 + 75.0 * se), math.radians(14.0), 0.0)
            alex["torso"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)

            hr = hand_world(ax, 0.0, 0.68 + 0.18 * se, 90.0 - 35.0 * se, torso_p, arm_r_sw, -16.0, True)
            sword_loc = (hr.x, hr.y, hr.z)
            flip_p = smoothstep(min(1.0, eu * 1.4))
            sword_rot = (math.radians(-172.0 * flip_p), 0.0, math.radians(90.0 - 35.0 * se))
            pill_s = 0.2 + 1.8 * se
            wave_s = 0.5 + 14.0 * se
            floor_e = 6.5
            sword_e = 6.5
            burst_e = 2600.0 * (1.0 - 0.4 * se)
            sun_d.energy = 1.5 + 3.2 * se
            sun_d.keyframe_insert(data_path="energy", frame=frame)

        sword["pivot"].location = sword_loc
        sword["pivot"].rotation_euler = sword_rot
        sword["pivot"].keyframe_insert(data_path="location", frame=frame)
        sword["pivot"].keyframe_insert(data_path="rotation_euler", frame=frame)
        energy_pillar.scale = (pill_s, pill_s, 1.0 if pill_s > 0.05 else 0.001)
        energy_wave.scale = (wave_s, wave_s, 1.0 if wave_s > 0.05 else 0.001)
        energy_pillar.keyframe_insert(data_path="scale", frame=frame)
        energy_wave.keyframe_insert(data_path="scale", frame=frame)
        burst_pt.energy = burst_e
        burst_pt.keyframe_insert(data_path="energy", frame=frame)
        if floor_bsdf:
            floor_bsdf.inputs["Emission Strength"].default_value = floor_e
            floor_bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=frame)
        if sword_rune_bsdf:
            sword_rune_bsdf.inputs["Emission Strength"].default_value = sword_e
            sword_rune_bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=frame)

        # Camera sequence
        if t_loc < b_map["s6_02"] - 0.6:
            set_camera_shot(cam, tgt, cam_d, frame, (-2.8, -4.6, 2.3), (-0.8, 0.0, 2.0), lens=36.0)
        elif t_loc < touch_t:
            # Close-up of Alex's eyes reacting (front +X side facing Alex at yaw=90!)
            set_camera_shot(cam, tgt, cam_d, frame, (alex["root"].location.x + 2.35, -0.45, 3.00), (alex["root"].location.x, 0.0, 2.96), lens=50.0)
        elif t_loc < pull_start:
            set_camera_shot(cam, tgt, cam_d, frame, (-3.4 + shake, -5.6, 2.6 + shake), (0.0, 0.0, 2.1), lens=32.0)
        elif t_loc < erupt_t:
            set_camera_shot(cam, tgt, cam_d, frame, (0.8 + shake, -3.4, 2.3 + shake), (-0.4, 0.0, 2.2), lens=48.0)
        else:
            eu = (t_loc - erupt_t) / max(0.5, dur - erupt_t)
            ang = math.radians(-20.0 + 65.0 * smoothstep(eu))
            set_camera_shot(cam, tgt, cam_d, frame, (math.sin(ang) * 7.8, -math.cos(ang) * 7.8, 2.6 + 1.2 * eu), (-0.5, 0.0, 2.4), lens=28.0)

    mark_cut_interpolation(cam, tgt, cam_d, {cf - 1 for cf in cut_frames})
    stills = [
        (str(stills_dir / "s6_eye_closeup.png"), b_map["s6_02"] + 0.1),
        (str(stills_dir / "s6_rock_crack.png"), crack_t + 0.35),
        (str(stills_dir / "s6_energy_burst.png"), dur * 0.92),
    ]
    render_and_stills(scene, stills, fps)


def build_scene_07(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 7 (3:51-4:17): Floating transformation, orbiting sword & runes, ALL 7 stone armor stages, glowing golden eyes, hero lands."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.08, 0.14, 0.26), horizon_strength=0.78)
    set_lighting_rig(scene, sun_energy=2.8, sun_color=(1.0, 0.86, 0.56), sun_rot_deg=(38.0, 18.0, -28.0), rim_energy=420.0, rim_color=(1.0, 0.84, 0.36))
    summit = build_summit_platform(scene)
    sword = build_legendary_sword(scene, (1.4, -0.4, 2.8))
    cam, tgt, cam_d = create_cinema_camera(scene)

    alex = build_character(scene, "Alex", "alex_warrior", with_armor=True)
    tunic_bsdf = alex["tunic_mat"].node_tree.nodes.get("Principled BSDF")
    iris_bsdf = alex["iris_mat"].node_tree.nodes.get("Principled BSDF")
    floor_bsdf = summit["floor_rune_mat"].node_tree.nodes.get("Principled BSDF")
    if floor_bsdf:
        floor_bsdf.inputs["Emission Strength"].default_value = 3.8

    # Orbiting glowing golden rune shards (hollow constellation, never solid pancakes!)
    gold_aura_m = make_mat("TransfRingGold", (1.0, 0.82, 0.25), rough=0.1, emit=4.2)
    magic_shards = []
    for mi in range(12):
        sh = add_box(f"MagicShard_{mi}", (0.16, 0.16, 0.16), (0.0, 0.0, 2.0), gold_aura_m, 0.02, rot=(0.4, 0.7, 0.2))
        magic_shards.append((sh, mi * (math.pi * 2.0 / 12.0), 1.45 + (mi % 2) * 0.35, -0.3 + (mi % 3) * 0.8))

    # Shift HeroBoulder cleanly behind Alex so full 7-stage armor (boots -> helmet) is unobstructed!
    for o in bpy.data.objects:
        if o.name in ("HeroBoulder", "RockSocketGlow") or o.name.startswith("CrackChunk_"):
            o.location = (o.location.x, o.location.y + 1.85, o.location.z)

    # 7 exact armor stages aligned to 1.2s + idx * 1.85s (matching orchestra_foley.py snap chimes!)
    stage_keys = [
        ("stage1_boots", 1.20),
        ("stage2_legs", 3.05),
        ("stage3_chest", 4.90),
        ("stage4_shoulders", 6.75),
        ("stage5_arms", 8.60),
        ("stage6_rune", 10.45),
        ("stage7_helmet", 12.30),
    ]
    land_t = 14.20

    for idx, frame in enumerate(range(1, total_frames + 1)):
        t_loc = idx / fps
        t_global = t0 + t_loc
        u = idx / max(1, total_frames - 1)
        _animate_fogs(summit, frame, u, 1.8)
        animate_speech_and_blink(alex, frame, t_global, beats, {"ALEX_NAR", "ALEX"})

        ay_hero = -1.25
        if t_loc < 13.6:
            # Floating serenely while runes & sword orbit around him
            fl = smoothstep(min(1.0, t_loc / 1.4))
            hz = 0.68 + 1.15 * fl + math.sin(t_loc * 2.5) * 0.06
            alex["root"].location = (0.0, ay_hero, hz)
            alex["root"].rotation_euler = (0.0, 0.0, math.radians(12.0 * math.sin(t_loc * 0.8)))
            alex["torso"].rotation_euler = (math.radians(-6.0), 0.0, 0.0)
            alex["arm_l"].rotation_euler = (math.radians(-18.0), math.radians(28.0), 0.0)
            alex["arm_r"].rotation_euler = (math.radians(-18.0), math.radians(-28.0), 0.0)
            alex["head"].rotation_euler = (math.radians(-8.0 if t_loc < 12.5 else 10.0), 0.0, 0.0)

            ang_sw = t_loc * 1.4
            sword["pivot"].location = (math.cos(ang_sw) * 1.65, ay_hero + math.sin(ang_sw) * 1.65, hz + 1.45)
            sword["pivot"].rotation_euler = (math.radians(-172.0), 0.0, ang_sw)
        else:
            # Sword flies smoothly into Alex's right hand; Alex lands firmly on platform!
            lu = smoothstep(min(1.0, (t_loc - 13.6) / 0.9))
            hz = 1.83 * (1.0 - lu) + 0.68 * lu
            alex["root"].location = (0.0, ay_hero, hz)
            alex["root"].rotation_euler = (0.0, 0.0, math.radians(12.0))
            alex["torso"].rotation_euler = (math.radians(4.0 * (1.0 - lu)), 0.0, 0.0)
            arm_r_sw = -18.0 - 118.0 * smoothstep(min(1.0, (t_loc - 13.6) / 1.4))
            arm_l_sw = -18.0 - 12.0 * lu
            alex["arm_r"].rotation_euler = (math.radians(arm_r_sw), math.radians(-16.0), 0.0)
            alex["arm_l"].rotation_euler = (math.radians(arm_l_sw), math.radians(10.0), 0.0)
            alex["head"].rotation_euler = (math.radians(6.0), 0.0, 0.0)

            hr = hand_world(0.0, ay_hero, hz, 12.0, 4.0 * (1.0 - lu), arm_r_sw, -16.0, True)
            fly = smoothstep(min(1.0, (t_loc - 13.6) / 0.8))
            ang_end = 13.6 * 1.4
            sx = math.cos(ang_end) * 1.65 * (1.0 - fly) + hr.x * fly
            sy = (ay_hero + math.sin(ang_end) * 1.65) * (1.0 - fly) + hr.y * fly
            sz = (1.83 + 1.45) * (1.0 - fly) + hr.z * fly
            sword["pivot"].location = (sx, sy, sz)
            sword["pivot"].rotation_euler = (math.radians(-172.0), math.radians(-8.0), math.radians(12.0))

        for k in ("root", "torso", "arm_l", "arm_r", "head"):
            alex[k].keyframe_insert(data_path="location" if k == "root" else "rotation_euler", frame=frame)
            if k == "root":
                alex[k].keyframe_insert(data_path="rotation_euler", frame=frame)
        sword["pivot"].keyframe_insert(data_path="location", frame=frame)
        sword["pivot"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Animate 7 sequential Armor Stages snapping in cleanly
        for st_key, trig_t in stage_keys:
            su = smoothstep(min(1.0, max(0.0, (t_loc - trig_t) / 0.55)))
            sc = max(0.001, su * (1.0 + 0.14 * math.sin(su * math.pi)))
            for o in alex["armor"][st_key]:
                o.scale = (sc, sc, sc)
                o.keyframe_insert(data_path="scale", frame=frame)

        # Morph tunic color from tattered earth-brown -> royal dark indigo-blue at stage 3
        if tunic_bsdf:
            tm = smoothstep(min(1.0, max(0.0, (t_loc - 4.5) / 1.5)))
            tc = (0.44 * (1.0 - tm) + 0.12 * tm, 0.36 * (1.0 - tm) + 0.24 * tm, 0.28 * (1.0 - tm) + 0.56 * tm)
            tunic_bsdf.inputs["Base Color"].default_value = rgba(tc)
            tunic_bsdf.inputs["Base Color"].keyframe_insert(data_path="default_value", frame=frame)

        # Eyes slowly open & ignite with golden glow around 12.6s!
        if iris_bsdf:
            eg = smoothstep(min(1.0, max(0.0, (t_loc - 12.6) / 1.1)))
            iris_bsdf.inputs["Emission Strength"].default_value = 4.6 * eg
            iris_bsdf.inputs["Emission Strength"].keyframe_insert(data_path="default_value", frame=frame)

        # Orbit glowing transformation rune shards (shrink cleanly after landing)
        ring_fade = 1.0 - smoothstep(max(0.0, (t_loc - land_t) / 1.5))
        rs = max(0.001, ring_fade)
        for sh, base_a, rad_s, dz_s in magic_shards:
            ang_s = base_a + t_loc * 2.4
            sh.location = (math.cos(ang_s) * rad_s, ay_hero + math.sin(ang_s) * rad_s, hz + 1.1 + dz_s + math.sin(t_loc * 4.0 + base_a) * 0.18)
            sh.rotation_euler = (t_loc * 2.5, base_a, t_loc * 1.8)
            sh.scale = (rs, rs, rs)
            sh.keyframe_insert(data_path="location", frame=frame)
            sh.keyframe_insert(data_path="rotation_euler", frame=frame)
            sh.keyframe_insert(data_path="scale", frame=frame)

        # Cinema Camera framing: full floating armor -> glowing eyes close-up -> full boots-to-sword-tip hero reveal!
        if t_loc < 11.8:
            ang = math.radians(-35.0 + 75.0 * (t_loc / 11.8))
            set_camera_shot(cam, tgt, cam_d, frame, (math.sin(ang) * 6.4, ay_hero - math.cos(ang) * 6.4, 2.6), (0.0, ay_hero, 2.65), lens=32.0)
        elif t_loc < 14.0:
            set_camera_shot(cam, tgt, cam_d, frame, (0.4, ay_hero - 2.8, 4.10), (0.0, ay_hero, 4.02), lens=54.0)
        else:
            lu = (t_loc - 14.0) / max(0.5, dur - 14.0)
            set_camera_shot(cam, tgt, cam_d, frame, (0.8 - 0.3 * lu, ay_hero - 7.8 + 0.8 * lu, 2.35), (0.0, ay_hero, 2.65), lens=31.0 + 5.0 * lu)

    mark_cut_interpolation(cam, tgt, cam_d, {max(2, int(round(11.8 * fps))) - 1, max(2, int(round(14.0 * fps))) - 1})
    stills = [
        (str(stills_dir / "s7_armor_mid.png"), 7.2),
        (str(stills_dir / "s7_golden_eyes.png"), 13.4),
        (str(stills_dir / "s7_armored_hero.png"), dur * 0.88),
    ]
    render_and_stills(scene, stills, fps)


def build_scene_08(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 8 (4:17-4:29): Darius & Marcus stop at golden sky flash, turn ('What... was that?'), cut back to armored Alex looking at horizon."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.06, 0.10, 0.18), horizon_strength=0.72)
    sun_d, rim_d = set_lighting_rig(scene, sun_energy=2.2, sun_color=(1.0, 0.84, 0.44), sun_rot_deg=(30.0, 14.0, -25.0), rim_energy=380.0, rim_color=(1.0, 0.82, 0.34))
    cam, tgt, cam_d = create_cinema_camera(scene)

    # Zone A: Rocky lower trail at (0, 0, 0) for Darius & Marcus
    rock_m = make_mat("TrailRock", (0.20, 0.22, 0.26), rough=0.88)
    add_box("DescendPath", (24.0, 14.0, 2.0), (0.0, 0.0, -1.0), rock_m, 0.12)
    add_cone("TrailRidge", 12.0, 1.5, 16.0, (-8.0, 18.0, 7.0), rock_m, verts=7)
    sky_flash_orb = add_cyl("GoldenSkyBeacon", 3.5, 0.2, (0.0, 28.0, 16.0), make_mat("SkyFlash", (1.0, 0.84, 0.28), emit=8.0), verts=16, rot=(math.radians(90), 0.0, 0.0))

    darius = build_character(scene, "Darius", "darius")
    marcus = build_character(scene, "Marcus", "marcus")

    # Zone B: Summit Silhouette at (80, 0, 0) for Armored Alex looking at horizon!
    summit = build_summit_platform(scene)
    for o in list(scene.collection.objects):
        if any(o.name.startswith(p) for p in ("MountSummitCliff", "Altar", "HeroBoulder", "RockSocketGlow", "CrackChunk", "RuinPillar", "FogBank")):
            o.location = (o.location.x + 80.0, o.location.y, o.location.z)
    floor_bsdf = summit["floor_rune_mat"].node_tree.nodes.get("Principled BSDF")
    if floor_bsdf:
        floor_bsdf.inputs["Emission Strength"].default_value = 3.2

    alex = build_character(scene, "Alex", "alex_warrior", with_armor=True)
    for st_objs in alex["armor"].values():
        for o in st_objs:
            o.scale = (1.0, 1.0, 1.0)
    iris_bsdf = alex["iris_mat"].node_tree.nodes.get("Principled BSDF")
    if iris_bsdf:
        iris_bsdf.inputs["Emission Strength"].default_value = 4.6
    sword = build_legendary_sword(scene, (80.0, 0.0, 2.2))

    b_map = {b["id"]: b["start_sec"] - t0 for b in beats}
    flash_t = 1.4
    cut_summit_t = b_map["s8_01"] + 2.2
    cut_frames = {max(2, int(round(cut_summit_t * fps)))}

    bg_node = scene.world.node_tree.nodes.get("Background")

    for idx, frame in enumerate(range(1, total_frames + 1)):
        t_loc = idx / fps
        t_global = t0 + t_loc
        u = idx / max(1, total_frames - 1)
        animate_speech_and_blink(darius, frame, t_global, beats, {"DARIUS"})
        animate_speech_and_blink(alex, frame, t_global, beats, {"ALEX"})

        # Golden sky flash pulse around flash_t = 1.4s
        flash_pulse = math.exp(-((t_loc - flash_t) ** 2) / 0.45) if t_loc < cut_summit_t else 0.0
        if bg_node:
            sc = (0.06 + 0.72 * flash_pulse, 0.10 + 0.56 * flash_pulse, 0.18 + 0.12 * flash_pulse)
            bg_node.inputs["Color"].default_value = rgba(sc)
            bg_node.inputs["Color"].keyframe_insert(data_path="default_value", frame=frame)
        orb_s = max(0.001, flash_pulse * 2.2)
        sky_flash_orb.scale = (orb_s, orb_s, orb_s)
        sky_flash_orb.keyframe_insert(data_path="scale", frame=frame)

        if t_loc < flash_t:
            _walk_pose(darius, frame, (-0.4 + t_loc * 1.4, 0.0, 0.0), -85.0, t_loc * 5.2)
            _walk_pose(marcus, frame, (-1.8 + t_loc * 1.4, -0.7, 0.0), -85.0, t_loc * 5.2 + 1.0)
        else:
            # Freeze & Darius slowly turns back toward mountain peak
            tu = smoothstep(min(1.0, (t_loc - flash_t) / 1.2))
            _walk_pose(darius, frame, (1.56, 0.0, 0.0), -85.0 + 165.0 * tu, 0.0, speed_amp=0.0)
            _walk_pose(marcus, frame, (0.16, -0.7, 0.0), -85.0 + 145.0 * tu, 0.0, speed_amp=0.0)

        # Armored Alex standing heroically in front of boulder on summit looking out at horizon
        alex["root"].location = (80.0, -1.25, 0.68)
        alex["root"].rotation_euler = (0.0, 0.0, math.radians(-18.0))
        alex["arm_r"].rotation_euler = (math.radians(-136.0), math.radians(-14.0), 0.0)
        alex["arm_l"].rotation_euler = (math.radians(-22.0), math.radians(10.0), 0.0)
        alex["head"].rotation_euler = (math.radians(4.0), 0.0, math.radians(8.0))
        for k in ("root", "arm_r", "arm_l", "head"):
            alex[k].keyframe_insert(data_path="location" if k == "root" else "rotation_euler", frame=frame)
            if k == "root":
                alex[k].keyframe_insert(data_path="rotation_euler", frame=frame)
        hr = hand_world(80.0, -1.25, 0.68, -18.0, 0.0, -136.0, -14.0, True)
        sword["pivot"].location = (hr.x, hr.y, hr.z)
        sword["pivot"].rotation_euler = (math.radians(-170.0), math.radians(-6.0), math.radians(-18.0))
        sword["pivot"].keyframe_insert(data_path="location", frame=frame)
        sword["pivot"].keyframe_insert(data_path="rotation_euler", frame=frame)

        if t_loc < cut_summit_t:
            set_camera_shot(cam, tgt, cam_d, frame, (4.2, -4.8, 2.25), (0.8, 0.0, 1.95), lens=38.0)
        else:
            zu = (t_loc - cut_summit_t) / max(0.5, dur - cut_summit_t)
            set_camera_shot(cam, tgt, cam_d, frame, (81.6 - 0.6 * zu, -9.2 + 1.8 * zu, 2.30 + 0.35 * zu), (80.0, -1.25, 2.65), lens=31.0 + 14.0 * smoothstep(zu))

    mark_cut_interpolation(cam, tgt, cam_d, {cf - 1 for cf in cut_frames})
    stills = [
        (str(stills_dir / "s8_darius_turns.png"), b_map["s8_01"] + 0.5),
        (str(stills_dir / "s8_chosen_silhouette.png"), dur * 0.85),
    ]
    render_and_stills(scene, stills, fps)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--job", required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    job = json.loads(Path(args.job).read_text(encoding="utf-8"))
    sc = int(job["scene_num"])
    builders = {5: build_scene_05, 6: build_scene_06, 7: build_scene_07, 8: build_scene_08}
    builders[sc](job["scene_info"], job["out_mp4"], Path(job["stills_dir"]), job["width"], job["height"], job["fps"], job["samples"])


if __name__ == "__main__":
    main()
