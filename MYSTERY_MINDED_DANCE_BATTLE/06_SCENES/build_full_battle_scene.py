"""Assemble full 3-minute (5,400 frames @ 30 FPS) 16:9 Dance Battle master scene & render segments.

Combines:
- 05_ARENA/lighting.blend (arena, DJ, 3 judges, 16 crowd spectators, animated lights, AgX + Glare)
- 04_ANIMATIONS/huss/huss_battle_actions.blend (Huss_Rig + all NLA actions)
- 04_ANIMATIONS/patrick/patrick_battle_actions.blend (Patrick_Rig + all NLA actions)
- 8-camera broadcast director bound to timeline markers + animated cyan/gold winner confetti

Usage:
    blender --background --python build_full_battle_scene.py -- --build-only
    blender --background mystery_minded_battle_master.blend --python build_full_battle_scene.py -- --render --start 1 --end 600 --out-dir ...
"""

from __future__ import annotations

import argparse
import math
import random
import sys
import time
from pathlib import Path

import bpy
from mathutils import Euler, Vector

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCENES_DIR = PROJECT_ROOT / "06_SCENES"


def _append_rig_and_actions(blend_path: Path, rig_name: str, action_names: list[str]) -> tuple[bpy.types.Object, dict[str, bpy.types.Action]]:
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)
        data_to.actions = [a for a in data_from.actions if a in action_names]

    scene = bpy.context.scene
    arm = None
    for obj in data_to.objects:
        if obj.name not in scene.collection.objects:
            scene.collection.objects.link(obj)
        if obj.name == rig_name:
            arm = obj

    actions = {a.name: a for a in data_to.actions if a is not None}
    for a in actions.values():
        a.use_fake_user = True
    assert arm is not None, f"Missing {rig_name} in {blend_path}"
    return arm, actions


def _append_actions_only(blend_path: Path, action_names: list[str]) -> dict[str, bpy.types.Action]:
    with bpy.data.libraries.load(str(blend_path), link=False) as (data_from, data_to):
        data_to.actions = [a for a in data_from.actions if a in action_names]
    actions = {a.name: a for a in data_to.actions if a is not None}
    for a in actions.values():
        a.use_fake_user = True
    return actions


def _add_nla_strip(track: bpy.types.NlaTrack, action: bpy.types.Action, start: int, end: int, scale: float = 1.0, blend_in: int = 6) -> None:
    strip = track.strips.new(action.name, start, action)
    dur = max(1.0, (action.frame_range[1] - action.frame_range[0]) * scale)
    strip.scale = scale
    strip.repeat = max(1.0, (end - start + 1) / dur)
    strip.frame_end = end
    strip.blend_in = blend_in
    strip.extrapolation = "NOTHING"


def _set_linear_object_curves(obj: bpy.types.Object) -> None:
    """Force LINEAR interpolation on world location/rotation so rigs never overshoot/wiggle in place."""
    if not obj.animation_data or not obj.animation_data.action:
        return
    act = obj.animation_data.action
    for fc in getattr(act, "fcurves", []):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    for layer in getattr(act, "layers", []):
        for strip in getattr(layer, "strips", []):
            for cb in getattr(strip, "channelbags", []):
                for fc in getattr(cb, "fcurves", []):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"


def _keyframe_loc_rot(obj: bpy.types.Object, frame: int, loc: tuple[float, float, float], rot_z_deg: float) -> None:
    obj.location = Vector(loc)
    obj.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    obj.keyframe_insert("location", frame=frame)
    obj.keyframe_insert("rotation_euler", frame=frame)


def _create_confetti(scene: bpy.types.Scene) -> None:
    """Create 45 cyan/gold/white confetti cards falling cleanly at 2:50-3:00 (frames 5101-5400)."""
    rng = random.Random(2026)
    mats = []
    for name, col in (("Conf_Cyan", (0.08, 0.90, 1.0, 1.0)), ("Conf_Gold", (1.0, 0.82, 0.16, 1.0)), ("Conf_White", (0.96, 0.96, 0.98, 1.0))):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Emission Color"].default_value = col
        bsdf.inputs["Emission Strength"].default_value = 1.4
        mats.append(m)

    for i in range(45):
        bpy.ops.mesh.primitive_plane_add(size=0.14, location=(0.0, 0.0, 22.0))
        c = bpy.context.active_object
        c.name = f"Confetti_{i:02d}"
        c.scale = (1.0, 0.55, 1.0)
        c.data.materials.append(mats[i % len(mats)])

        x = rng.uniform(-3.2, 3.2)
        y = rng.uniform(-2.2, 2.2)
        z_start = rng.uniform(4.2, 6.4)
        z_end = rng.uniform(0.05, 0.45)
        f_drop = 5101 + rng.randint(0, 30)

        # Hidden above truss until winner reveal
        c.location = (x, y, 22.0)
        c.keyframe_insert("location", frame=1)
        c.keyframe_insert("location", frame=5099)
        c.location = (x, y, z_start)
        c.rotation_euler = (rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))
        c.keyframe_insert("location", frame=f_drop)
        c.keyframe_insert("rotation_euler", frame=f_drop)

        c.location = (x + rng.uniform(-0.6, 0.6), y + rng.uniform(-0.5, 0.5), z_end)
        c.rotation_euler = (rng.uniform(6, 16), rng.uniform(6, 16), rng.uniform(6, 16))
        c.keyframe_insert("location", frame=5400)
        c.keyframe_insert("rotation_euler", frame=5400)


def _create_tracked_camera(
    name: str,
    lens: float,
    keys: list[tuple[int, tuple[float, float, float], tuple[float, float, float]]],
) -> bpy.types.Object:
    """Create a camera with a TrackTo target empty so framing stays rock-solid during crane/orbit moves."""
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=keys[0][2])
    target = bpy.context.active_object
    target.name = f"{name}_Target"

    bpy.ops.object.camera_add(location=keys[0][1])
    cam = bpy.context.active_object
    cam.name = name
    cam.data.lens = lens
    cam.data.clip_end = 150.0

    cns = cam.constraints.new("TRACK_TO")
    cns.target = target
    cns.track_axis = "TRACK_NEGATIVE_Z"
    cns.up_axis = "UP_Y"

    for f, c_loc, t_loc in keys:
        cam.location = Vector(c_loc)
        cam.keyframe_insert("location", frame=f)
        target.location = Vector(t_loc)
        target.keyframe_insert("location", frame=f)
    return cam


def setup_cameras_and_markers(scene: bpy.types.Scene) -> None:
    """Build 8 broadcast cameras and bind timeline markers across 1..5400 frames."""
    cam_wide = _create_tracked_camera("Cam_Wide_Arena", 24.0, [
        (1, (-3.6, -9.2, 4.4), (0.0, 0.8, 1.3)),
        (80, (-1.8, -8.0, 3.2), (0.0, 0.6, 1.2)),
    ])
    cam_spot_huss = _create_tracked_camera("Cam_Spot_Huss", 34.0, [
        (82, (-2.6, -5.6, 1.65), (-3.8, 2.2, 1.1)),
        (170, (-2.0, -5.2, 1.50), (-2.6, 1.0, 1.1)),
        (258, (-1.4, -4.8, 1.45), (-1.65, 0.0, 1.1)),
    ])
    cam_spot_pat = _create_tracked_camera("Cam_Spot_Pat", 34.0, [
        (260, (2.6, -5.6, 1.65), (3.8, 2.2, 1.2)),
        (350, (2.0, -5.2, 1.55), (2.6, 1.0, 1.2)),
        (440, (1.4, -4.8, 1.50), (1.65, 0.0, 1.2)),
    ])
    cam_faceoff_wide = _create_tracked_camera("Cam_FaceOff_Wide", 34.0, [
        (442, (0.0, -5.0, 1.38), (0.0, 0.0, 1.25)),
        (510, (0.0, -4.4, 1.35), (0.0, 0.0, 1.25)),
    ])
    cam_faceoff_huss = _create_tracked_camera("Cam_FaceOff_Huss_CU", 44.0, [
        (511, (0.45, -2.45, 1.55), (-1.15, 0.0, 1.54)),
        (555, (0.25, -2.25, 1.56), (-1.15, 0.0, 1.56)),
    ])
    cam_faceoff_pat = _create_tracked_camera("Cam_FaceOff_Pat_CU", 44.0, [
        (556, (-0.45, -2.45, 1.58), (1.15, 0.0, 1.62)),
        (599, (-0.25, -2.25, 1.60), (1.15, 0.0, 1.65)),
    ])
    cam_huss_full = _create_tracked_camera("Cam_Huss_Full", 35.0, [
        (601, (0.0, -5.4, 1.35), (0.0, 0.0, 1.05)),
        (1100, (-1.2, -5.1, 1.25), (0.0, 0.0, 1.05)),
        (1650, (1.1, -5.0, 1.35), (0.0, 0.0, 1.05)),
    ])
    cam_huss_low = _create_tracked_camera("Cam_Huss_Low", 28.0, [
        (880, (-1.8, -3.5, 0.65), (0.0, 0.0, 1.10)),
        (1200, (1.6, -3.5, 0.70), (0.0, 0.0, 1.10)),
    ])
    cam_pat_full = _create_tracked_camera("Cam_Patrick_Full", 32.0, [
        (1951, (0.0, -6.5, 1.45), (0.0, 0.0, 1.32)),
        (2500, (1.1, -6.2, 1.40), (0.0, 0.0, 1.32)),
        (3000, (-1.0, -6.2, 1.45), (0.0, 0.0, 1.32)),
    ])
    cam_pat_low = _create_tracked_camera("Cam_Patrick_Low", 34.0, [
        (2250, (-1.6, -5.1, 1.20), (0.0, 0.0, 1.35)),
        (2600, (1.5, -5.1, 1.25), (0.0, 0.0, 1.35)),
    ])
    cam_judges = _create_tracked_camera("Cam_Judges_React", 42.0, [
        (1651, (-2.35, -1.8, 1.75), (-4.8, 2.3, 1.25)),
        (1820, (-2.45, -1.5, 1.70), (-4.8, 2.6, 1.25)),
        (3001, (-2.35, -1.8, 1.75), (-4.8, 2.3, 1.25)),
        (4651, (-2.35, -1.8, 1.75), (-4.8, 2.3, 1.25)),
        (4920, (-2.55, -1.2, 1.70), (-4.8, 2.3, 1.30)),
    ])
    cam_crowd = _create_tracked_camera("Cam_Crowd_React", 35.0, [
        (1780, (1.2, -4.2, 1.5), (6.5, 0.8, 1.4)),
        (3140, (-1.2, -4.2, 1.5), (-6.5, 0.8, 1.4)),
    ])
    cam_duel = _create_tracked_camera("Cam_Final_Duel", 32.0, [
        (3301, (-1.6, -5.8, 1.40), (0.0, 0.0, 1.15)),
        (3631, (1.6, -5.8, 1.40), (0.0, 0.0, 1.15)),
        (3961, (0.0, -6.4, 1.55), (0.0, 0.0, 1.15)),
        (4300, (-2.6, -5.2, 1.20), (0.0, 0.0, 1.15)),
        (4650, (2.4, -5.2, 1.30), (0.0, 0.0, 1.15)),
    ])
    cam_slowmo = _create_tracked_camera("Cam_SlowMo_Tension", 58.0, [
        (4780, (-1.8, -4.4, 1.45), (-1.45, 0.0, 1.40)),
        (4850, (-1.3, -4.2, 1.48), (-1.45, 0.0, 1.45)),
        (4855, (1.3, -4.2, 1.48), (1.45, 0.0, 1.45)),
        (4920, (1.8, -4.4, 1.45), (1.45, 0.0, 1.45)),
        (5099, (0.0, -5.6, 1.55), (0.0, 0.0, 1.25)),
    ])
    cam_winner = _create_tracked_camera("Cam_Winner_Hero", 28.0, [
        (5101, (-1.2, -4.8, 1.10), (0.0, -0.2, 1.20)),
        (5260, (1.4, -5.2, 1.45), (0.0, -0.2, 1.20)),
        (5400, (0.0, -6.8, 2.20), (0.0, 0.0, 1.25)),
    ])

    cuts = [
        (1, cam_wide, "01_Blackout_Intro"),
        (82, cam_spot_huss, "01b_Spot_Huss"),
        (260, cam_spot_pat, "01c_Spot_Pat"),
        (442, cam_faceoff_wide, "01d_FaceOff_Wide"),
        (511, cam_faceoff_huss, "01e_FaceOff_Huss"),
        (556, cam_faceoff_pat, "01f_FaceOff_Pat"),
        (601, cam_huss_full, "02_R1_Huss_Full"),
        (880, cam_huss_low, "03_R1_Huss_Low"),
        (1060, cam_huss_full, "04_R1_Huss_Sway"),
        (1340, cam_huss_low, "05_R1_Huss_Turn"),
        (1500, cam_huss_full, "06_R1_Huss_Finish"),
        (1651, cam_judges, "07_ReactA_Judges"),
        (1780, cam_crowd, "08_ReactA_Crowd"),
        (1860, cam_huss_full, "09_ReactA_Huss"),
        (1951, cam_pat_full, "10_R2_Pat_Full"),
        (2250, cam_pat_low, "11_R2_Pat_Close"),
        (2460, cam_pat_full, "12_R2_Pat_Swap"),
        (2720, cam_pat_low, "13_R2_Pat_Angle"),
        (2880, cam_pat_full, "14_R2_Pat_End"),
        (3001, cam_judges, "15_ReactB_Judges"),
        (3140, cam_crowd, "16_ReactB_Crowd"),
        (3301, cam_duel, "17_R3_Final_Battle"),
        (4651, cam_judges, "18_Decision_Judges"),
        (4780, cam_slowmo, "19_Decision_Tension"),
        (4920, cam_judges, "20_Decision_Cards"),
        (5101, cam_winner, "21_Winner_Huss"),
    ]
    scene.timeline_markers.clear()
    for frame, cam, mname in cuts:
        m = scene.timeline_markers.new(mname, frame=frame)
        m.camera = cam
    scene.camera = cam_wide


def build_master_scene(master_blend: Path) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(PROJECT_ROOT / "05_ARENA" / "lighting.blend"))
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 5400
    scene.render.fps = 30
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 16

    huss_arm, h_acts = _append_rig_and_actions(
        PROJECT_ROOT / "04_ANIMATIONS" / "huss" / "huss_battle_actions.blend",
        "Huss_Rig",
        ["Huss_Walk_Entrance", "Huss_Idle_Groove", "Huss_FaceOff_Stare", "Huss_Celebrate_Winner"],
    )
    h_acts.update(_append_actions_only(
        PROJECT_ROOT / "04_ANIMATIONS" / "huss" / "huss_rokoko_fbx.blend",
        ["Huss_Rokoko_FBX_Dance"],
    ))
    pat_arm, p_acts = _append_rig_and_actions(
        PROJECT_ROOT / "04_ANIMATIONS" / "patrick" / "patrick_battle_actions.blend",
        "Patrick_Rig",
        ["Patrick_Walk_Entrance", "Patrick_Idle_Groove", "Patrick_FaceOff_Stare", "Patrick_Celebrate_Hype", "Patrick_Loss_Clap"],
    )
    p_acts.update(_append_actions_only(
        PROJECT_ROOT / "04_ANIMATIONS" / "patrick" / "patrick_rokoko_fbx.blend",
        ["Patrick_Rokoko_FBX_Dance"],
    ))

    # Clear active raw action so NLA controls entire 5400f timeline cleanly
    for arm in (huss_arm, pat_arm):
        if arm.animation_data is None:
            arm.animation_data_create()
        arm.animation_data.action = None

    h_track = huss_arm.animation_data.nla_tracks.new()
    h_track.name = "Huss_Battle_Track"
    _add_nla_strip(h_track, h_acts["Huss_Idle_Groove"], 1, 81, blend_in=0)
    _add_nla_strip(h_track, h_acts["Huss_Walk_Entrance"], 82, 255)
    _add_nla_strip(h_track, h_acts["Huss_Idle_Groove"], 256, 441)
    _add_nla_strip(h_track, h_acts["Huss_FaceOff_Stare"], 442, 600)
    _add_nla_strip(h_track, h_acts["Huss_Rokoko_FBX_Dance"], 601, 1650)
    _add_nla_strip(h_track, h_acts["Huss_Celebrate_Winner"], 1651, 1890)
    _add_nla_strip(h_track, h_acts["Huss_Idle_Groove"], 1891, 3300)
    _add_nla_strip(h_track, h_acts["Huss_Rokoko_FBX_Dance"], 3301, 3630)
    _add_nla_strip(h_track, h_acts["Huss_Idle_Groove"], 3631, 3960)
    _add_nla_strip(h_track, h_acts["Huss_Rokoko_FBX_Dance"], 3961, 4650)
    _add_nla_strip(h_track, h_acts["Huss_Idle_Groove"], 4651, 5100, scale=1.65)
    _add_nla_strip(h_track, h_acts["Huss_Celebrate_Winner"], 5101, 5400)

    p_track = pat_arm.animation_data.nla_tracks.new()
    p_track.name = "Patrick_Battle_Track"
    _add_nla_strip(p_track, p_acts["Patrick_Idle_Groove"], 1, 259, blend_in=0)
    _add_nla_strip(p_track, p_acts["Patrick_Walk_Entrance"], 260, 435)
    _add_nla_strip(p_track, p_acts["Patrick_FaceOff_Stare"], 436, 600)
    _add_nla_strip(p_track, p_acts["Patrick_Idle_Groove"], 601, 1950)
    _add_nla_strip(p_track, p_acts["Patrick_Rokoko_FBX_Dance"], 1951, 3000)
    _add_nla_strip(p_track, p_acts["Patrick_Celebrate_Hype"], 3001, 3240)
    _add_nla_strip(p_track, p_acts["Patrick_Idle_Groove"], 3241, 3630)
    _add_nla_strip(p_track, p_acts["Patrick_Rokoko_FBX_Dance"], 3631, 3960)
    _add_nla_strip(p_track, p_acts["Patrick_Rokoko_FBX_Dance"], 3961, 4650, scale=0.92)
    _add_nla_strip(p_track, p_acts["Patrick_Idle_Groove"], 4651, 5100, scale=1.65)
    _add_nla_strip(p_track, p_acts["Patrick_Loss_Clap"], 5101, 5400)

    # Keyframe stage placements across all 8 segments (LINEAR interpolation -> zero drift/wiggle!)
    huss_locs = [
        (1, (-3.8, 2.2, 0.0), -25.0),
        (82, (-3.8, 2.2, 0.0), -25.0),
        (255, (-1.65, 0.0, 0.0), -12.0),
        (430, (-1.65, 0.0, 0.0), -12.0),
        (445, (-1.15, 0.0, 0.0), 52.0),
        (590, (-1.15, 0.0, 0.0), 52.0),
        (601, (0.0, 0.0, 0.0), 0.0),
        (1650, (0.0, 0.0, 0.0), 0.0),
        (1860, (0.0, 0.0, 0.0), 0.0),
        (1940, (-3.35, 1.75, 0.0), -34.0),
        (3220, (-3.35, 1.75, 0.0), -34.0),
        (3300, (-1.25, 0.0, 0.0), 0.0),
        (4650, (-1.25, 0.0, 0.0), 0.0),
        (4670, (-1.45, 0.0, 0.0), -8.0),
        (5100, (-1.45, 0.0, 0.0), -8.0),
        (5125, (0.0, -0.35, 0.0), 0.0),
        (5400, (0.0, -0.35, 0.0), 0.0),
    ]
    for f, loc, rz in huss_locs:
        _keyframe_loc_rot(huss_arm, f, loc, rz)

    pat_locs = [
        (1, (3.8, 2.2, 0.0), 25.0),
        (260, (3.8, 2.2, 0.0), 25.0),
        (435, (1.65, 0.0, 0.0), 12.0),
        (445, (1.15, 0.0, 0.0), -52.0),
        (590, (1.15, 0.0, 0.0), -52.0),
        (601, (3.35, 1.75, 0.0), 34.0),
        (1890, (3.35, 1.75, 0.0), 34.0),
        (1950, (0.0, 0.0, 0.0), 0.0),
        (3000, (0.0, 0.0, 0.0), 0.0),
        (3200, (0.0, 0.0, 0.0), 0.0),
        (3300, (1.25, 0.0, 0.0), 0.0),
        (4650, (1.25, 0.0, 0.0), 0.0),
        (4670, (1.45, 0.0, 0.0), 8.0),
        (5100, (1.45, 0.0, 0.0), 8.0),
        (5135, (1.85, 0.45, 0.0), 28.0),
        (5400, (1.85, 0.45, 0.0), 28.0),
    ]
    for f, loc, rz in pat_locs:
        _keyframe_loc_rot(pat_arm, f, loc, rz)

    _set_linear_object_curves(huss_arm)
    _set_linear_object_curves(pat_arm)

    _create_confetti(scene)
    setup_cameras_and_markers(scene)

    master_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(master_blend))
    print(f"SAVED_MASTER_SCENE -> {master_blend}")


def render_range(start: int, end: int, out_dir: Path, width: int, height: int, samples: int) -> None:
    scene = bpy.context.scene
    scene.frame_start = start
    scene.frame_end = end
    scene.frame_step = 1
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = samples
    out_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(out_dir / "frame_")
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    dt = time.time() - t0
    count = end - start + 1
    print(f"RENDERED_RANGE {start}..{end} ({count} frames) in {dt:.1f}s ({dt/max(1,count):.2f}s/frame)")


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--build-only", action="store_true")
    p.add_argument("--render", action="store_true")
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=600)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--out-dir", type=Path, default=PROJECT_ROOT / "07_RENDER_PREVIEWS" / "battle_720p_frames")
    args = p.parse_args(argv)

    master_blend = SCENES_DIR / "mystery_minded_battle_master.blend"
    if args.build_only or not args.render:
        build_master_scene(master_blend)
    if args.render:
        render_range(args.start, args.end, args.out_dir, args.width, args.height, args.samples)


if __name__ == "__main__":
    main()
