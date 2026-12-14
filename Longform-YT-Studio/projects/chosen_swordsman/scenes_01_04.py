"""Blender 5.3 Eevee scene builders for Scenes 1-4 of THE CHOSEN SWORDSMAN."""

from __future__ import annotations

import argparse
import json
import math
import random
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
    animate_village_environment,
    build_character,
    build_legendary_sword,
    build_summit_platform,
    build_village_environment,
    clear_scene,
    create_cinema_camera,
    hand_world,
    make_mat,
    mark_cut_interpolation,
    render_and_stills,
    set_camera_shot,
    set_lighting_rig,
    setup_scene_base,
    smoothstep,
)


def _walk_pose(rig: dict[str, Any], frame: int, loc: tuple[float, float, float], yaw_deg: float, phase: float, speed_amp: float = 34.0, lean_deg: float = 4.0, carrying: bool = False) -> None:
    bob = abs(math.sin(phase)) * 0.065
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

    if carrying:
        rig["arm_l"].rotation_euler = (math.radians(-68.0 - lean_deg), math.radians(12.0), 0.0)
        rig["arm_r"].rotation_euler = (math.radians(-68.0 - lean_deg), math.radians(-12.0), 0.0)
    else:
        rig["arm_l"].rotation_euler = (math.radians(-sw * 0.8), 0.0, 0.0)
        rig["arm_r"].rotation_euler = (math.radians(sw * 0.8), 0.0, 0.0)
    rig["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
    rig["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)


def build_scene_01(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 1 (0:00-0:30): Aerial prehistoric world, bustling Stone Age village, cut to servant Alex."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.36, 0.56, 0.82), horizon_strength=0.95)
    set_lighting_rig(scene, sun_energy=3.2, sun_color=(1.0, 0.88, 0.66), sun_rot_deg=(42.0, 20.0, -38.0), rim_energy=220.0)
    env = build_village_environment(scene, night=False)
    cam, tgt, cam_d = create_cinema_camera(scene)

    # Living Village Cast
    alex = build_character(scene, "Alex", "alex_servant")
    basket_m = make_mat("WovenBasket", (0.62, 0.44, 0.22), rough=0.88)
    stone_m = make_mat("HeavyStone", (0.36, 0.36, 0.38), rough=0.9)
    basket = add_box("AlexBasket", (0.72, 0.52, 0.46), (0.0, 0.0, 1.0), basket_m, 0.04)
    add_box("BasketLoad", (0.58, 0.40, 0.22), (0.0, 0.0, 0.22), stone_m, 0.05, basket)

    villagers = [build_character(scene, f"Villager_{i}", "villager") for i in range(4)]
    hunters = [build_character(scene, f"Hunter_{i}", "hunter") for i in range(2)]
    children = [build_character(scene, f"Child_{i}", "child", scale=0.68) for i in range(2)]
    # Spears for hunters & wood bundles for villagers
    wood_m = make_mat("PropsWood", (0.38, 0.24, 0.12), rough=0.82)
    spear_m = make_mat("SpearTip", (0.65, 0.68, 0.72), rough=0.35, metal=0.6)
    for h_rig in hunters:
        sp = add_cyl(f"{h_rig['name']}_Spear", 0.035, 2.3, (0.20, -0.04, -0.78), wood_m, h_rig["arm_r"], rot=(math.radians(82), 0.0, 0.0))
        add_cone(f"{h_rig['name']}_Tip", 0.07, 0.005, 0.22, (0.0, 0.0, 1.22), spear_m, sp)

    # Animals (2 deer + 4 high-flying birds)
    deer_m = make_mat("DeerCoat", (0.56, 0.38, 0.22), rough=0.85)
    deers = []
    for i in range(2):
        d_root = bpy.data.objects.new(f"Deer_{i}", None)
        scene.collection.objects.link(d_root)
        add_box(f"DeerBody_{i}", (0.48, 0.95, 0.46), (0.0, 0.0, 0.72), deer_m, 0.06, d_root)
        add_box(f"DeerNeck_{i}", (0.24, 0.24, 0.52), (0.0, -0.44, 1.04), deer_m, 0.04, d_root)
        deers.append(d_root)

    bird_m = make_mat("BirdDark", (0.14, 0.16, 0.20), rough=0.7)
    birds = []
    for i in range(4):
        b_piv = bpy.data.objects.new(f"Bird_{i}", None)
        scene.collection.objects.link(b_piv)
        wl = add_box(f"WingL_{i}", (0.55, 0.18, 0.04), (-0.28, 0.0, 0.0), bird_m, 0.01, b_piv)
        wr = add_box(f"WingR_{i}", (0.55, 0.18, 0.04), (0.28, 0.0, 0.0), bird_m, 0.01, b_piv)
        birds.append((b_piv, wl, wr, i))

    # Cooking pot over fire
    pot_m = make_mat("ClayPot", (0.48, 0.28, 0.18), rough=0.78)
    add_cyl("VillagePot", 0.44, 0.42, (0.0, 0.0, 0.42), pot_m, verts=12)

    cut_frame = int(round(total_frames * 0.56))

    for idx, frame in enumerate(range(1, total_frames + 1)):
        u = idx / max(1, total_frames - 1)
        t_global = t0 + u * dur
        animate_village_environment(env, frame, u, night=False)

        # Villagers carrying, chopping & cooking
        _walk_pose(villagers[0], frame, (-4.5 + u * 6.0, 3.2, 0.0), -85.0, u * 26.0, carrying=True)
        _walk_pose(villagers[1], frame, (5.5 - u * 4.5, -2.6, 0.0), 95.0, u * 24.0 + 1.2, carrying=True)
        # People tending campfire
        for ci, v_cook in enumerate(villagers[2:]):
            ang = 1.6 + ci * 2.1
            _walk_pose(v_cook, frame, (math.cos(ang) * 1.9, math.sin(ang) * 1.9, 0.0), math.degrees(ang) + 90.0, 0.0, speed_amp=0.0, lean_deg=18.0)
        # Returning hunters
        _walk_pose(hunters[0], frame, (-3.0 + u * 4.5, 16.5 - u * 9.0, 0.0), -20.0, u * 28.0)
        _walk_pose(hunters[1], frame, (-1.8 + u * 4.2, 17.5 - u * 9.0, 0.0), -18.0, u * 28.0 + 1.5)
        # Running children
        for ci, ch in enumerate(children):
            ang = u * 9.0 + ci * 3.14
            cx, cy = math.cos(ang) * 4.2, math.sin(ang) * 4.2
            _walk_pose(ch, frame, (cx, cy, 0.0), math.degrees(ang), u * 42.0 + ci, speed_amp=46.0, lean_deg=12.0)

        # Animals & soaring birds
        for di, d_obj in enumerate(deers):
            d_obj.location = (-13.0 + u * 5.0 + di * 2.5, 16.0 - di * 1.6, 0.0)
            d_obj.rotation_euler = (0.0, 0.0, math.radians(-88.0))
            d_obj.keyframe_insert(data_path="location", frame=frame)
        for bp, wl, wr, bi in birds:
            bp.location = (-22.0 + u * 46.0 + bi * 2.2, 26.0 + bi * 3.0, 11.0 + math.sin(u * 8.0 + bi) * 1.2)
            flap = math.sin(u * 48.0 + bi * 1.1) * 28.0
            wl.rotation_euler = (0.0, math.radians(flap), 0.0)
            wr.rotation_euler = (0.0, math.radians(-flap), 0.0)
            bp.keyframe_insert(data_path="location", frame=frame)
            wl.keyframe_insert(data_path="rotation_euler", frame=frame)
            wr.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Alex heavy basket carry (highlighted sharply after cut_frame; path away from villagers)
        ax = -7.5 + u * 5.2
        ay = -6.8 + u * 1.4
        _walk_pose(alex, frame, (ax, ay, 0.0), -72.0, u * 24.0, speed_amp=26.0, lean_deg=14.0, carrying=True)
        animate_speech_and_blink(alex, frame, t_global, beats, {"ALEX"})
        hr = hand_world(ax, ay, 0.0, -72.0, 14.0, -82.0, -12.0, True)
        hl = hand_world(ax, ay, 0.0, -72.0, 14.0, -82.0, 12.0, False)
        b_pos = (hr + hl) * 0.5
        basket.location = (b_pos.x, b_pos.y, b_pos.z + 0.06)
        basket.rotation_euler = (0.0, 0.0, math.radians(-72.0))
        basket.keyframe_insert(data_path="location", frame=frame)
        basket.keyframe_insert(data_path="rotation_euler", frame=frame)

        if frame < cut_frame:
            wu = idx / max(1, cut_frame - 1)
            sw = smoothstep(wu)
            set_camera_shot(
                cam, tgt, cam_d, frame,
                (-16.0 * (1.0 - sw) - 4.5 * sw, -26.0 * (1.0 - sw) - 11.5 * sw, 17.5 * (1.0 - sw) + 6.8 * sw),
                (0.0, 14.0 * (1.0 - sw) + 2.0 * sw, 3.2 * (1.0 - sw) + 1.5 * sw),
                lens=24.0 + 5.0 * sw,
            )
        else:
            cu = (frame - cut_frame) / max(1, total_frames - cut_frame)
            sc = smoothstep(cu)
            set_camera_shot(
                cam, tgt, cam_d, frame,
                (ax + 4.4 - 0.6 * sc, ay - 5.2 + 0.4 * sc, 2.35),
                (ax + 0.1, ay, 1.72),
                lens=34.0 + 4.0 * sc,
            )

    mark_cut_interpolation(cam, tgt, cam_d, {cut_frame - 1})
    stills = [
        (str(stills_dir / "s1_aerial.png"), dur * 0.25),
        (str(stills_dir / "s1_village.png"), dur * 0.48),
        (str(stills_dir / "s1_alex_servant.png"), dur * 0.84),
    ]
    render_and_stills(scene, stills, fps)


def build_scene_02(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 2 (0:30-1:00): Alex struggles with heavy stones/basket under arrogant Darius & Marcus."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.32, 0.50, 0.74), horizon_strength=0.88)
    set_lighting_rig(scene, sun_energy=2.9, sun_color=(1.0, 0.86, 0.62), sun_rot_deg=(48.0, 24.0, -32.0), rim_energy=240.0)
    env = build_village_environment(scene, night=False)
    cam, tgt, cam_d = create_cinema_camera(scene)

    darius = build_character(scene, "Darius", "darius")
    marcus = build_character(scene, "Marcus", "marcus")
    alex = build_character(scene, "Alex", "alex_servant")
    bg_chop = build_character(scene, "Woodcutter", "villager")

    wood_m = make_mat("LogBench", (0.34, 0.20, 0.10), rough=0.85)
    stone_m = make_mat("HeavyStone", (0.34, 0.34, 0.36), rough=0.90)
    basket_m = make_mat("FoodBasket", (0.64, 0.46, 0.24), rough=0.86)
    add_box("DariusSeat", (2.4, 0.9, 0.58), (1.8, 1.2, 0.29), wood_m, 0.06, rot=(0.0, 0.0, math.radians(-20)))
    add_box("MarcusSeat", (1.6, 0.8, 0.54), (2.4, -1.6, 0.27), wood_m, 0.06, rot=(0.0, 0.0, math.radians(35)))
    # Heavy Darius Club leaning beside his log seat
    club = add_cyl("DariusClub", 0.14, 1.55, (2.75, 1.35, 0.75), wood_m, rot=(math.radians(15), math.radians(-18), 0.0))
    add_cyl("ClubCollar", 0.18, 0.25, (0.0, 0.0, 0.55), stone_m, club)

    food_basket = add_box("HeavyFoodBasket", (0.76, 0.56, 0.48), (-3.8, -0.5, 1.0), basket_m, 0.05)
    add_box("RoastLoaf", (0.50, 0.36, 0.20), (0.0, 0.0, 0.22), make_mat("Roast", (0.68, 0.34, 0.18), rough=0.7), 0.04, food_basket)

    # Beat cut timestamps relative to scene start
    b_map = {b["id"]: b["start_sec"] - t0 for b in beats}
    cut_frames: set[int] = set()
    shot_marks = [0.0, b_map["s2_02"] - 0.3, b_map["s2_03"] - 0.2, b_map["s2_04"] - 0.2, b_map["s2_05"] + 1.8]
    for sm in shot_marks[1:]:
        cut_frames.add(max(2, int(round(sm * fps))))

    for idx, frame in enumerate(range(1, total_frames + 1)):
        t_loc = idx / fps
        t_global = t0 + t_loc
        u = idx / max(1, total_frames - 1)
        animate_village_environment(env, frame, u, night=False)

        # Background woodcutter chopping animation
        _walk_pose(bg_chop, frame, (-5.8, 5.2, 0.0), -110.0, 0.0, speed_amp=0.0, lean_deg=12.0)
        bg_chop["arm_r"].rotation_euler = (math.radians(-65.0 + math.sin(t_loc * 5.2) * 35.0), 0.0, 0.0)
        bg_chop["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Darius lounging comfortably on log seat, gesturing down at Alex
        d_speak = animate_speech_and_blink(darius, frame, t_global, beats, {"DARIUS"})
        darius["root"].location = (1.8, 1.2, 0.16)
        darius["root"].rotation_euler = (0.0, 0.0, math.radians(82.0))
        darius["root"].keyframe_insert(data_path="location", frame=frame)
        darius["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
        darius["leg_l"].rotation_euler = (math.radians(-65.0), 0.0, 0.0)
        darius["leg_r"].rotation_euler = (math.radians(-62.0), 0.0, 0.0)
        darius["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
        darius["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        darius["head"].rotation_euler = (math.radians(-8.0), 0.0, math.radians(10.0 if t_loc < b_map["s2_04"] else -18.0))
        darius["head"].keyframe_insert(data_path="rotation_euler", frame=frame)
        arm_g = -58.0 + math.sin(t_loc * 6.0) * 14.0 if d_speak else -18.0
        darius["arm_r"].rotation_euler = (math.radians(arm_g), math.radians(-12.0), 0.0)
        darius["arm_l"].rotation_euler = (math.radians(-22.0), 0.0, 0.0)
        darius["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        darius["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Marcus seated nearby laughing & talking
        m_speak = animate_speech_and_blink(marcus, frame, t_global, beats, {"MARCUS"})
        marcus["root"].location = (2.4, -1.6, 0.14)
        marcus["root"].rotation_euler = (0.0, 0.0, math.radians(48.0))
        marcus["root"].keyframe_insert(data_path="location", frame=frame)
        marcus["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
        marcus["leg_l"].rotation_euler = (math.radians(-62.0), 0.0, 0.0)
        marcus["leg_r"].rotation_euler = (math.radians(-60.0), 0.0, 0.0)
        marcus["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
        marcus["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        laugh_nod = math.sin(t_loc * 14.0) * 8.0 if m_speak else 0.0
        marcus["head"].rotation_euler = (math.radians(laugh_nod), 0.0, math.radians(15.0))
        marcus["head"].keyframe_insert(data_path="rotation_euler", frame=frame)

        # Alex: heavy struggle walk in [0..s2_02+1], sets basket down [..s2_05], lowers head & walks away
        set_down_t = b_map["s2_02"] + 1.6
        leave_t = b_map["s2_05"] + 1.6
        animate_speech_and_blink(alex, frame, t_global, beats, {"ALEX"})
        if t_loc < set_down_t:
            wu = t_loc / max(0.1, set_down_t)
            ax = -4.2 + 4.4 * smoothstep(wu)
            ay = -0.3 + 0.9 * smoothstep(wu)
            _walk_pose(alex, frame, (ax, ay, 0.0), -80.0, t_loc * 4.5, speed_amp=26.0, lean_deg=16.0, carrying=True)
            hr = hand_world(ax, ay, 0.0, -80.0, 16.0, -84.0, -12.0, True)
            hl = hand_world(ax, ay, 0.0, -80.0, 16.0, -84.0, 12.0, False)
            mid = (hr + hl) * 0.5
            food_basket.location = (mid.x, mid.y, mid.z + 0.05)
        elif t_loc < leave_t:
            ax, ay = 0.2, 0.6
            du = smoothstep(min(1.0, (t_loc - set_down_t) / 1.2))
            _walk_pose(alex, frame, (ax, ay, -0.05 * (1.0 - du)), -80.0, 0.0, speed_amp=0.0, lean_deg=24.0 * (1.0 - 0.6 * du), carrying=False)
            alex["head"].rotation_euler = (math.radians(-18.0), 0.0, 0.0)
            alex["head"].keyframe_insert(data_path="rotation_euler", frame=frame)
            food_basket.location = (0.85, 0.80, 0.24)
        else:
            lu = (t_loc - leave_t) / max(0.5, dur - leave_t)
            ax = 0.2 - 5.0 * smoothstep(lu)
            ay = 0.6 - 2.2 * smoothstep(lu)
            _walk_pose(alex, frame, (ax, ay, 0.0), 115.0, t_loc * 5.0, speed_amp=24.0, lean_deg=14.0, carrying=False)
            alex["head"].rotation_euler = (math.radians(-22.0), 0.0, 0.0)
            alex["head"].keyframe_insert(data_path="rotation_euler", frame=frame)
            food_basket.location = (0.85, 0.80, 0.24)
        food_basket.keyframe_insert(data_path="location", frame=frame)

        # Multi-angle cinema camera cuts (clean sightlines & head-safe headroom)
        if t_loc < shot_marks[1]:
            set_camera_shot(cam, tgt, cam_d, frame, (-2.8, -5.8, 2.55), (0.8, 0.5, 1.65), lens=32.0)
        elif t_loc < shot_marks[2]:
            # Medium shot on struggling Alex from front-left (clean headroom + zero edge crop)
            set_camera_shot(cam, tgt, cam_d, frame, (alex["root"].location.x - 1.6, alex["root"].location.y - 5.4, 2.25), (alex["root"].location.x + 0.2, alex["root"].location.y, 1.78), lens=35.0)
        elif t_loc < shot_marks[3]:
            # Unobstructed close-up on Darius looking down & scoffing (front-right clear of Alex!)
            set_camera_shot(cam, tgt, cam_d, frame, (0.7, -1.9, 2.25), (1.8, 1.2, 1.92), lens=40.0)
        elif t_loc < shot_marks[4]:
            # Two-shot framing Darius & laughing Marcus cleanly
            set_camera_shot(cam, tgt, cam_d, frame, (-1.2, -4.6, 2.25), (2.0, -0.3, 1.65), lens=38.0)
        else:
            su = (t_loc - shot_marks[4]) / max(0.5, dur - shot_marks[4])
            set_camera_shot(cam, tgt, cam_d, frame, (0.2, -5.2, 2.2), (alex["root"].location.x, alex["root"].location.y, 1.58), lens=38.0 + 5.0 * smoothstep(su))

    mark_cut_interpolation(cam, tgt, cam_d, {cf - 1 for cf in cut_frames})
    stills = [
        (str(stills_dir / "s2_struggle.png"), b_map["s2_02"] + 0.4),
        (str(stills_dir / "s2_darius_insult.png"), b_map["s2_03"] + 0.8),
        (str(stills_dir / "s2_alex_walks_away.png"), dur * 0.90),
    ]
    render_and_stills(scene, stills, fps)


def build_scene_03(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 3 (1:00-1:54): Night campfire, stone tablet discovery, sword flashback, Darius stands & commands."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.015, 0.025, 0.055), horizon_strength=0.42)
    set_lighting_rig(scene, sun_energy=0.65, sun_color=(0.55, 0.72, 1.0), sun_rot_deg=(35.0, 20.0, -30.0), rim_energy=180.0, rim_color=(0.35, 0.65, 1.0))
    env = build_village_environment(scene, night=True)
    cam, tgt, cam_d = create_cinema_camera(scene)

    darius = build_character(scene, "Darius", "darius")
    marcus = build_character(scene, "Marcus", "marcus")
    alex = build_character(scene, "Alex", "alex_servant")

    wood_m = make_mat("NightLog", (0.28, 0.16, 0.09), rough=0.85)
    cup_m = make_mat("WoodCup", (0.44, 0.28, 0.14), rough=0.75)
    tab_m = make_mat("TabletStone", (0.38, 0.40, 0.44), rough=0.80)
    rune_m = make_mat("TabletRune", (0.35, 0.88, 1.0), rough=0.1, emit=2.2)

    add_box("DariusNightLog", (2.0, 0.8, 0.54), (-2.1, 0.8, 0.27), wood_m, 0.05, rot=(0.0, 0.0, math.radians(25)))
    add_box("MarcusNightLog", (1.8, 0.8, 0.54), (2.1, 0.6, 0.27), wood_m, 0.05, rot=(0.0, 0.0, math.radians(-22)))

    cup_d = add_cyl("DariusCup", 0.11, 0.22, (0.0, 0.0, 0.0), cup_m)
    tablet = add_box("AncientTablet", (0.58, 0.08, 0.72), (1.4, 1.2, 0.06), tab_m, 0.02)
    add_box("TabletCarvedSword", (0.14, 0.09, 0.44), (0.0, -0.01, 0.02), rune_m, 0.005, tablet)
    add_box("TabletCarvedGuard", (0.32, 0.09, 0.08), (0.0, -0.01, 0.14), rune_m, 0.005, tablet)
    broom = add_cyl("AlexBroom", 0.04, 2.0, (0.0, 0.0, 0.0), wood_m)

    # Dedicated Flashback Vision Stage placed smoothly off at (80, 80, 20)
    fb_root = bpy.data.objects.new("FlashbackStage", None)
    scene.collection.objects.link(fb_root)
    fb_root.location = (80.0, 80.0, 20.0)
    fb_rock_m = make_mat("FBRock", (0.16, 0.18, 0.24), rough=0.85)
    fb_gold_m = make_mat("FBGold", (1.0, 0.80, 0.24), rough=0.2, metal=0.9, emit=1.6)
    add_box("FBMountPeak", (12.0, 10.0, 3.0), (80.0, 80.0, 18.4), fb_rock_m, 0.14)
    add_cone("FBMtnBackL", 6.0, 0.8, 11.0, (75.0, 86.5, 22.0), fb_rock_m, verts=7)
    add_cone("FBMtnBackR", 6.5, 0.8, 12.0, (85.5, 86.0, 22.5), fb_rock_m, verts=7)
    fb_ring = add_cyl("FBAuraRing", 2.1, 0.04, (80.0, 80.0, 19.95), fb_gold_m, verts=24)
    add_cyl("FBAuraCap", 1.82, 0.05, (80.0, 80.0, 19.96), fb_rock_m, verts=24)
    add_box("FBSwordBoulder", (1.9, 1.6, 1.3), (80.0, 80.0, 20.65), fb_rock_m, 0.20)
    fb_sword = build_legendary_sword(scene, (80.0, 80.0, 22.15))
    fb_spot = bpy.data.lights.new("FBSpot", type="POINT")
    fb_spot.energy = 680.0
    fb_spot.color = (1.0, 0.82, 0.35)
    fso = bpy.data.objects.new("FBSpot", fb_spot)
    scene.collection.objects.link(fso)
    fso.location = (80.0, 77.5, 23.2)

    b_map = {b["id"]: b["start_sec"] - t0 for b in beats}
    fb_start = b_map["s3_03"]
    fb_end = b_map["s3_05"] - 0.3
    stand_t = b_map["s3_05"]
    cut_frames = {
        max(2, int(round(fb_start * fps))),
        max(2, int(round(fb_end * fps))),
        max(2, int(round(b_map["s3_09"] * fps))),
        max(2, int(round(b_map["s3_10"] * fps))),
    }

    for idx, frame in enumerate(range(1, total_frames + 1)):
        t_loc = idx / fps
        t_global = t0 + t_loc
        u = idx / max(1, total_frames - 1)
        animate_village_environment(env, frame, u, night=True)

        # Marcus seated examining stone tablet
        m_speak = animate_speech_and_blink(marcus, frame, t_global, beats, {"MARCUS"})
        marcus["root"].location = (2.1, 0.6, 0.14)
        marcus["root"].rotation_euler = (0.0, 0.0, math.radians(-68.0))
        marcus["root"].keyframe_insert(data_path="location", frame=frame)
        marcus["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
        marcus["leg_l"].rotation_euler = (math.radians(-62.0), 0.0, 0.0)
        marcus["leg_r"].rotation_euler = (math.radians(-62.0), 0.0, 0.0)
        marcus["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
        marcus["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        lift_tab = smoothstep(min(1.0, max(0.0, (t_loc - 1.5) / 1.5)))
        marcus["arm_l"].rotation_euler = (math.radians(-30.0 - 42.0 * lift_tab), math.radians(15.0 * lift_tab), 0.0)
        marcus["arm_r"].rotation_euler = (math.radians(-30.0 - 42.0 * lift_tab), math.radians(-15.0 * lift_tab), 0.0)
        marcus["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
        marcus["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        marcus["head"].rotation_euler = (math.radians(-10.0 * lift_tab if not m_speak else 4.0), 0.0, math.radians(12.0))
        marcus["head"].keyframe_insert(data_path="rotation_euler", frame=frame)
        mh_r = hand_world(2.1, 0.6, 0.14, -68.0, 0.0, -30.0 - 42.0 * lift_tab, -15.0 * lift_tab, True)
        mh_l = hand_world(2.1, 0.6, 0.14, -68.0, 0.0, -30.0 - 42.0 * lift_tab, 15.0 * lift_tab, False)
        tab_p = (mh_r + mh_l) * 0.5
        tablet.location = (tab_p.x, tab_p.y, tab_p.z)
        tablet.rotation_euler = (math.radians(35.0), 0.0, math.radians(-68.0))
        tablet.keyframe_insert(data_path="location", frame=frame)
        tablet.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Darius sitting -> stands up fiercely at stand_t -> points at Alex at s3_07
        animate_speech_and_blink(darius, frame, t_global, beats, {"DARIUS"})
        st_u = smoothstep(min(1.0, max(0.0, (t_loc - stand_t) / 1.1)))
        darius["root"].location = (-2.1 + 0.3 * st_u, 0.8, 0.14 * (1.0 - st_u))
        turn_to_alex = smoothstep(min(1.0, max(0.0, (t_loc - b_map["s3_07"]) / 0.8)))
        d_yaw = 65.0 - 95.0 * turn_to_alex
        darius["root"].rotation_euler = (0.0, 0.0, math.radians(d_yaw))
        darius["root"].keyframe_insert(data_path="location", frame=frame)
        darius["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
        d_leg = -64.0 * (1.0 - st_u)
        darius["leg_l"].rotation_euler = (math.radians(d_leg), 0.0, 0.0)
        darius["leg_r"].rotation_euler = (math.radians(d_leg), 0.0, 0.0)
        darius["leg_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
        darius["leg_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        # Right arm drinks cup early, points aggressively at Alex later
        drink_sip = math.sin(min(1.0, max(0.0, (t_loc - b_map["s3_02"]) / 1.8)) * math.pi)
        arm_r_x = -40.0 - 45.0 * drink_sip - 55.0 * turn_to_alex
        darius["arm_r"].rotation_euler = (math.radians(arm_r_x), 0.0, 0.0)
        darius["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        dh = hand_world(-2.1 + 0.3 * st_u, 0.8, 0.14 * (1.0 - st_u), d_yaw, 0.0, arm_r_x, 0.0, True)
        if turn_to_alex < 0.2:
            cup_d.location = (dh.x, dh.y, dh.z)
        else:
            cup_d.location = (-1.9, 1.0, 0.65)
        cup_d.keyframe_insert(data_path="location", frame=frame)

        # Alex cleaning in background, then turning nervously when yelled at
        animate_speech_and_blink(alex, frame, t_global, beats, {"ALEX"})
        alex["root"].location = (-3.8, 3.8, 0.0)
        alex["root"].rotation_euler = (0.0, 0.0, math.radians(18.0))
        alex["root"].keyframe_insert(data_path="location", frame=frame)
        alex["root"].keyframe_insert(data_path="rotation_euler", frame=frame)
        swp = math.sin(t_loc * 4.5) * 18.0 if t_loc < b_map["s3_07"] else 0.0
        alex["arm_r"].rotation_euler = (math.radians(-45.0), 0.0, math.radians(swp))
        alex["arm_l"].rotation_euler = (math.radians(-38.0), 0.0, math.radians(-swp))
        alex["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
        alex["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
        ah = hand_world(-3.8, 3.8, 0.0, 18.0, 0.0, -45.0, 0.0, True)
        broom.location = (ah.x, ah.y - 0.15, 1.0)
        broom.rotation_euler = (math.radians(24.0), math.radians(swp), 0.0)
        broom.keyframe_insert(data_path="location", frame=frame)
        broom.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Orbit Flashback sword ring
        fb_ring.rotation_euler = (0.0, 0.0, u * 12.0)
        fb_ring.keyframe_insert(data_path="rotation_euler", frame=frame)
        fb_sword["pivot"].rotation_euler = (0.0, 0.0, u * 4.0)
        fb_sword["pivot"].keyframe_insert(data_path="rotation_euler", frame=frame)

        if fb_start <= t_loc < fb_end:
            fbu = (t_loc - fb_start) / max(0.2, fb_end - fb_start)
            ang = math.radians(-25.0 + 55.0 * fbu)
            set_camera_shot(cam, tgt, cam_d, frame, (80.0 + math.sin(ang) * 5.2, 80.0 - math.cos(ang) * 5.2, 22.8), (80.0, 80.0, 21.6), lens=42.0)
        elif t_loc >= b_map["s3_10"]:
            set_camera_shot(cam, tgt, cam_d, frame, (-3.4, -2.0, 2.22), (-1.8, 0.8, 2.08), lens=50.0)
        elif t_loc >= b_map["s3_09"]:
            set_camera_shot(cam, tgt, cam_d, frame, (-2.2, 1.0, 2.15), (-3.8, 3.8, 2.02), lens=50.0)
        else:
            su = smoothstep(min(1.0, t_loc / max(1.0, fb_start)))
            set_camera_shot(cam, tgt, cam_d, frame, (-0.4 + 0.6 * su, -5.2 + 0.5 * su, 2.35 - 0.15 * st_u), (0.2 - 0.6 * st_u, 0.7, 1.55 + 0.35 * st_u), lens=34.0 + 5.0 * st_u)

    mark_cut_interpolation(cam, tgt, cam_d, {cf - 1 for cf in cut_frames})
    stills = [
        (str(stills_dir / "s3_campfire.png"), b_map["s3_01"] + 1.0),
        (str(stills_dir / "s3_flashback.png"), (fb_start + fb_end) * 0.5),
        (str(stills_dir / "s3_darius_command.png"), b_map["s3_08"] + 1.0),
    ]
    render_and_stills(scene, stills, fps)


def build_scene_04(scene_info: dict[str, Any], out_mp4: str, stills_dir: Path, width: int, height: int, fps: int, samples: int) -> None:
    """Scene 4 (1:54-2:34): Animated Mount Veyron journey — fog mountain, forest walk, stepping-stone river, cliff rope assist, summit discovery."""
    clear_scene()
    dur = float(scene_info["duration"])
    t0 = float(scene_info["start_sec"])
    beats = scene_info["beats"]
    scene, total_frames = setup_scene_base(width, height, fps, dur, out_mp4, samples, sky_color=(0.18, 0.26, 0.38), horizon_strength=0.72)
    set_lighting_rig(scene, sun_energy=2.4, sun_color=(0.88, 0.92, 1.0), sun_rot_deg=(46.0, 26.0, -40.0), rim_energy=280.0)
    cam, tgt, cam_d = create_cinema_camera(scene)

    darius = build_character(scene, "Darius", "darius")
    marcus = build_character(scene, "Marcus", "marcus")
    alex = build_character(scene, "Alex", "alex_servant")

    rock_m = make_mat("MtnRock", (0.24, 0.25, 0.29), rough=0.88)
    moss_m = make_mat("ForestGround", (0.14, 0.26, 0.14), rough=0.90)
    wood_m = make_mat("ForestTrunk", (0.30, 0.19, 0.11), rough=0.84)
    leaf_m = make_mat("ForestLeaf", (0.10, 0.24, 0.12), rough=0.80)
    water_m = make_mat("MountainRiver", (0.14, 0.44, 0.64), rough=0.14)
    fog_m = make_mat("MtnFog", (0.72, 0.78, 0.86), rough=0.95, alpha=0.30)
    rope_m = make_mat("ClimbRope", (0.64, 0.50, 0.28), rough=0.88)
    pack_m = make_mat("SupplyPack", (0.52, 0.36, 0.22), rough=0.85)
    alex_pack = add_box("AlexSupplyPack", (0.72, 0.42, 0.82), (0.0, 0.46, 0.48), pack_m, 0.06, alex["torso"])

    # Zone A: Mount Veyron Wide Peak (x=-40, y=50)
    add_cone("MountVeyronPeak", 26.0, 2.5, 42.0, (-40.0, 50.0, 20.0), rock_m, verts=9)
    add_cone("VeyronShoulder", 18.0, 3.0, 24.0, (-56.0, 56.0, 11.0), rock_m, verts=7)
    fog_cards = [add_box(f"VeyronFog_{i}", (18.0, 6.0, 1.8), (-48.0 + i * 7.0, 42.0 + (i % 2) * 5.0, 10.0 + i * 3.5), fog_m, 0.3) for i in range(4)]

    # Zone B: Dense Forest Trail -> River Crossing (x=0..24, y=0)
    add_box("TrailFloor", (60.0, 28.0, 0.4), (10.0, 0.0, -0.2), moss_m, 0.0)
    add_box("ShallowRiver", (8.5, 30.0, 0.14), (13.0, 0.0, 0.02), water_m, 0.0)
    for si, sx in enumerate((10.2, 11.8, 13.4, 15.0, 16.4)):
        add_cyl(f"StepStone_{si}", 0.55, 0.28, (sx, 0.15 if si % 2 == 0 else -0.25, 0.12), rock_m, verts=7)
    rng = random.Random(104)
    for i in range(18):
        tx = rng.uniform(-12.0, 8.0)
        ty = rng.uniform(3.2, 10.5) if i % 2 == 0 else rng.uniform(-11.5, -8.5)
        add_cyl(f"FTrunk_{i}", 0.26, 4.4, (tx, ty, 2.2), wood_m, verts=7)
        add_box(f"FLeaf_{i}", (2.4, 2.4, 2.8), (tx, ty, 4.8), leaf_m, 0.22)

    # Zone C: Steep Cliff Slope & Falling Stones (x=36..44, y=0)
    add_box("CliffLower", (6.0, 10.0, 3.0), (35.0, 0.0, 1.5), rock_m, 0.15)
    add_box("CliffUpper", (8.0, 10.0, 6.0), (42.0, 0.0, 3.0), rock_m, 0.18)
    rope_obj = add_cyl("ClimbRopeMesh", 0.05, 5.2, (38.5, 0.0, 4.6), rope_m, rot=(0.0, math.radians(52), 0.0))
    falling_stones = [add_box(f"FallStone_{i}", (0.34, 0.30, 0.28), (37.0, (i - 1.5) * 0.6, 5.5), rock_m, 0.05) for i in range(4)]

    # Zone D: Summit Platform Reveal (x=80, y=0)
    summit_env = build_summit_platform(scene)
    for o in list(scene.collection.objects):
        if any(o.name.startswith(p) for p in ("MountSummitCliff", "Altar", "HeroBoulder", "RockSocketGlow", "CrackChunk", "RuinPillar", "FogBank")):
            o.location = (o.location.x + 80.0, o.location.y, o.location.z)
    sword = build_legendary_sword(scene, (80.0, 0.0, 2.60))

    # Cuts between Journey segments: Wide Mountain -> Forest -> River -> Cliff -> Summit
    seg_cuts = [0.18, 0.40, 0.60, 0.84]
    cut_frames = {max(2, int(round(sc * dur * fps))) for sc in seg_cuts}

    for idx, frame in enumerate(range(1, total_frames + 1)):
        u = idx / max(1, total_frames - 1)
        t_global = t0 + u * dur
        for rig, roles in ((darius, {"DARIUS"}), (marcus, {"MARCUS"}), (alex, {"ALEX"})):
            animate_speech_and_blink(rig, frame, t_global, beats, roles)

        for fi, fc in enumerate(fog_cards):
            fc.location = (-48.0 + fi * 7.0 + u * 8.0, 42.0 + (fi % 2) * 5.0, 10.0 + fi * 3.5)
            fc.keyframe_insert(data_path="location", frame=frame)

        if u < 0.18:
            # Wide Mount Veyron Establishing
            su = u / 0.18
            _walk_pose(darius, frame, (-5.0, 0.2, 0.0), -88.0, u * 16.0)
            _walk_pose(marcus, frame, (-6.8, -0.5, 0.0), -88.0, u * 16.0 + 1.0)
            _walk_pose(alex, frame, (-8.5, 0.0, 0.0), -88.0, u * 16.0 + 2.0, lean_deg=12.0)
            set_camera_shot(cam, tgt, cam_d, frame, (-20.0, -4.0 - 6.0 * su, 14.0), (-40.0, 50.0, 19.0), lens=24.0 + 4.0 * su)
        elif u < 0.40:
            # Dense forest walk
            fu = (u - 0.18) / 0.22
            px = -4.0 + fu * 12.0
            _walk_pose(darius, frame, (px + 2.4, 0.4, 0.0), -90.0, fu * 22.0)
            _walk_pose(marcus, frame, (px + 0.8, -0.5, 0.0), -90.0, fu * 22.0 + 1.0)
            _walk_pose(alex, frame, (px - 1.2, 0.1, 0.0), -90.0, fu * 22.0 + 2.0, lean_deg=14.0)
            set_camera_shot(cam, tgt, cam_d, frame, (px + 4.5, -5.8, 2.3), (px + 0.8, 0.0, 1.3), lens=36.0)
        elif u < 0.60:
            # River stepping stones
            ru = (u - 0.40) / 0.20
            px = 10.2 + ru * 6.4
            step_hop = abs(math.sin(ru * math.pi * 4.0)) * 0.16
            _walk_pose(darius, frame, (px + 1.6, 0.2, 0.22 + step_hop), -90.0, ru * 20.0)
            _walk_pose(marcus, frame, (px, -0.2, 0.22 + step_hop), -90.0, ru * 20.0 + 1.2)
            _walk_pose(alex, frame, (px - 1.5, 0.1, 0.22 + step_hop), -90.0, ru * 20.0 + 2.2, lean_deg=12.0)
            set_camera_shot(cam, tgt, cam_d, frame, (13.4, -7.2, 2.8), (px, 0.0, 1.3), lens=38.0)
        elif u < 0.84:
            # Cliff struggle, falling stones, Alex secures rope & helps Darius up
            cu = (u - 0.60) / 0.24
            _walk_pose(alex, frame, (38.8, 0.0, 5.95), -90.0, 0.0, speed_amp=0.0, lean_deg=22.0)
            alex["arm_l"].rotation_euler = (math.radians(-78.0), 0.0, 0.0)
            alex["arm_r"].rotation_euler = (math.radians(-78.0), 0.0, 0.0)
            alex["arm_l"].keyframe_insert(data_path="rotation_euler", frame=frame)
            alex["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            dz = 3.05 + 2.85 * smoothstep(cu)
            dx = 36.8 + 1.6 * smoothstep(cu)
            _walk_pose(darius, frame, (dx, 0.3, dz), -90.0, cu * 14.0, lean_deg=20.0)
            darius["arm_r"].rotation_euler = (math.radians(-115.0), 0.0, 0.0)
            darius["arm_r"].keyframe_insert(data_path="rotation_euler", frame=frame)
            _walk_pose(marcus, frame, (36.0, -0.7, 3.05), -80.0, 0.0, speed_amp=0.0, lean_deg=12.0)
            # Falling loose rocks down cliffside!
            for ri, fs in enumerate(falling_stones):
                fy_t = (cu * 2.2 + ri * 0.25) % 1.0
                fs.location = (37.2 - fy_t * 2.4, (ri - 1.5) * 0.7, 5.2 - fy_t * 5.2)
                fs.rotation_euler = (fy_t * 8.0, fy_t * 6.0, 0.0)
                fs.keyframe_insert(data_path="location", frame=frame)
                fs.keyframe_insert(data_path="rotation_euler", frame=frame)
            set_camera_shot(cam, tgt, cam_d, frame, (32.5, -10.2, 5.4), (38.0, 0.0, 5.2), lens=34.0)
        else:
            # Summit Platform Reveal!
            su = (u - 0.84) / 0.16
            ss = smoothstep(su)
            _walk_pose(darius, frame, (75.2 + 1.6 * ss, 0.3, 0.68), -88.0, su * 10.0)
            _walk_pose(marcus, frame, (74.6 + 1.4 * ss, -0.8, 0.68), -82.0, su * 10.0)
            _walk_pose(alex, frame, (73.4 + 1.2 * ss, 0.7, 0.68), -85.0, su * 10.0, lean_deg=12.0)
            set_camera_shot(cam, tgt, cam_d, frame, (73.8 + 1.4 * ss, -6.2 + 1.0 * ss, 3.0 + 0.3 * ss), (79.4, 0.0, 2.2), lens=32.0)

    mark_cut_interpolation(cam, tgt, cam_d, {cf - 1 for cf in cut_frames})
    stills = [
        (str(stills_dir / "s4_river.png"), dur * 0.50),
        (str(stills_dir / "s4_cliff_rope.png"), dur * 0.72),
        (str(stills_dir / "s4_summit_reveal.png"), dur * 0.94),
    ]
    render_and_stills(scene, stills, fps)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--job", required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
    job = json.loads(Path(args.job).read_text(encoding="utf-8"))
    sc = int(job["scene_num"])
    builders = {1: build_scene_01, 2: build_scene_02, 3: build_scene_03, 4: build_scene_04}
    builders[sc](job["scene_info"], job["out_mp4"], Path(job["stills_dir"]), job["width"], job["height"], job["fps"], job["samples"])


if __name__ == "__main__":
    main()
