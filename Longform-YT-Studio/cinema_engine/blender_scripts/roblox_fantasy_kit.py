"""Shared Blender 5.3 Eevee (16:9 AgX + FOG_GLOW) cinematic kit for THE CHOSEN SWORDSMAN."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any

import bpy
from mathutils import Euler, Matrix, Vector


def rgba(col: tuple[float, float, float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    return (pow(max(0.0, col[0]), 2.2), pow(max(0.0, col[1]), 2.2), pow(max(0.0, col[2]), 2.2), alpha)


def make_mat(
    name: str,
    col: tuple[float, float, float],
    rough: float = 0.45,
    metal: float = 0.0,
    emit: float = 0.0,
    emit_col: tuple[float, float, float] | None = None,
    alpha: float = 1.0,
) -> bpy.types.Material:
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        c = rgba(col, alpha)
        ec = rgba(emit_col or col, 1.0)
        bsdf.inputs["Base Color"].default_value = c
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metal
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = ec
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit
        if alpha < 0.999 and "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 0.999 and hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    return m


def add_box(
    name: str,
    size: tuple[float, float, float],
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    bevel: float = 0.03,
    parent: bpy.types.Object | None = None,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0.0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cyl(
    name: str,
    rad: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object | None = None,
    verts: int = 16,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cone(
    name: str,
    r1: float,
    r2: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    parent: bpy.types.Object | None = None,
    verts: int = 12,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_scene_base(
    width: int = 1920,
    height: int = 1080,
    fps: int = 24,
    duration_sec: float = 30.0,
    out_mp4: str = "",
    eevee_samples: int = 8,
    sky_color: tuple[float, float, float] = (0.04, 0.08, 0.16),
    horizon_strength: float = 0.75,
) -> tuple[bpy.types.Scene, int]:
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = max(4, int(eevee_samples))
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    total_frames = max(2, int(round(duration_sec * fps)))
    scene.frame_start = 1
    scene.frame_end = total_frames

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.audio_codec = "NONE"
    if out_mp4:
        Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)
        scene.render.filepath = str(out_mp4)

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15

    world = bpy.data.worlds.new("FantasyWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = rgba(sky_color)
        bg.inputs["Strength"].default_value = horizon_strength

    # Blender 5.x AgX Bloom
    try:
        scene.use_nodes = True
        nt = getattr(scene, "node_tree", None)
        if nt is None and hasattr(scene, "compositing_node_group"):
            nt = bpy.data.node_groups.new("CompositorGlow", "CompositorNodeTree")
            scene.compositing_node_group = nt
        if nt is not None:
            nt.nodes.clear()
            rl = nt.nodes.new("CompositorNodeRLayers")
            glare = nt.nodes.new("CompositorNodeGlare")
            if hasattr(glare, "glare_type"):
                glare.glare_type = "FOG_GLOW"
                glare.quality = "MEDIUM"
                if hasattr(glare, "threshold"):
                    glare.threshold = 0.85
                if hasattr(glare, "size"):
                    glare.size = 7
            else:
                for sock, val in (("Type", "FOG_GLOW"), ("Quality", "MEDIUM"), ("Threshold", 0.85), ("Size", 7)):
                    if sock in glare.inputs:
                        glare.inputs[sock].default_value = val
            comp = nt.nodes.new("CompositorNodeComposite")
            if "Image" in rl.outputs and "Image" in glare.inputs and "Image" in comp.inputs:
                nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
                nt.links.new(glare.outputs["Image"], comp.inputs["Image"])
            elif len(glare.inputs) > 0 and len(rl.outputs) > 0 and len(comp.inputs) > 0:
                nt.links.new(rl.outputs[0], glare.inputs[0])
                nt.links.new(glare.outputs[0], comp.inputs[0])
    except Exception:
        scene.use_nodes = False

    return scene, total_frames


def set_lighting_rig(
    scene: bpy.types.Scene,
    sun_energy: float = 2.6,
    sun_color: tuple[float, float, float] = (1.0, 0.90, 0.72),
    sun_rot_deg: tuple[float, float, float] = (48.0, 22.0, -35.0),
    rim_energy: float = 340.0,
    rim_color: tuple[float, float, float] = (0.45, 0.78, 1.0),
    rim_loc: tuple[float, float, float] = (4.0, 6.0, 5.5),
) -> tuple[bpy.types.Light, bpy.types.Light]:
    sun_d = bpy.data.lights.new("MainSun", type="SUN")
    sun_d.energy = sun_energy
    sun_d.color = sun_color
    sun_o = bpy.data.objects.new("MainSun", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = tuple(math.radians(a) for a in sun_rot_deg)

    rim_d = bpy.data.lights.new("CinematicRim", type="AREA")
    rim_d.energy = rim_energy
    rim_d.size = 5.5
    rim_d.color = rim_color
    rim_o = bpy.data.objects.new("CinematicRim", rim_d)
    scene.collection.objects.link(rim_o)
    rim_o.location = rim_loc
    rim_o.rotation_euler = (math.radians(-60), 0.0, math.radians(150))

    # Gentle front sky-fill so faces are expressive even in harsh shadow angles
    fill_d = bpy.data.lights.new("SoftFrontFill", type="AREA")
    fill_d.energy = max(60.0, rim_energy * 0.35)
    fill_d.size = 12.0
    fill_d.color = (0.88, 0.93, 1.0)
    fill_o = bpy.data.objects.new("SoftFrontFill", fill_d)
    scene.collection.objects.link(fill_o)
    fill_o.location = (-2.0, -12.0, 5.0)
    fill_o.rotation_euler = (math.radians(65), 0.0, math.radians(-10))
    return sun_d, rim_d


def create_cinema_camera(scene: bpy.types.Scene) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Camera]:
    tgt = bpy.data.objects.new("CinemaTarget", None)
    scene.collection.objects.link(tgt)
    cam_d = bpy.data.cameras.new("CinemaCamera")
    cam_d.lens = 35.0
    cam_d.clip_end = 400.0
    cam_o = bpy.data.objects.new("CinemaCamera", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o
    trk = cam_o.constraints.new("TRACK_TO")
    trk.target = tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    return cam_o, tgt, cam_d


def smoothstep(t: float) -> float:
    x = max(0.0, min(1.0, t))
    return x * x * (3.0 - 2.0 * x)


def hand_world(
    hx: float, hy: float, hz: float, yaw_deg: float, torso_p_deg: float, arm_x_deg: float, arm_y_deg: float, is_right: bool = True, scale: float = 1.0
) -> Vector:
    m_root = Matrix.Translation(Vector((hx, hy, hz))) @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
    m_torso = Matrix.Translation(Vector((0.0, 0.0, 0.95 * scale))) @ Euler((math.radians(torso_p_deg), 0.0, 0.0), "XZY").to_matrix().to_4x4()
    sx = (0.50 if is_right else -0.50) * scale
    gx = (0.18 if is_right else -0.18) * scale
    m_arm = Matrix.Translation(Vector((sx, 0.0, 0.78 * scale))) @ Euler((math.radians(arm_x_deg), math.radians(arm_y_deg), 0.0), "XZY").to_matrix().to_4x4()
    return (m_root @ m_torso @ m_arm) @ Vector((gx, -0.04 * scale, -0.78 * scale))


def build_character(
    scene: bpy.types.Scene,
    name: str,
    archetype: str = "alex_servant",
    scale: float = 1.0,
    width_mul: float = 1.0,
    with_armor: bool = False,
) -> dict[str, Any]:
    """Build articulated R6 cinematic character with facial acting, props, and optional 7-stage armor."""
    # Palettes per character archetype
    if archetype in ("alex_servant", "alex_warrior"):
        skin_c = (0.86, 0.70, 0.56) if archetype == "alex_servant" else (0.94, 0.78, 0.64)
        tunic_c = (0.44, 0.36, 0.28) if archetype == "alex_servant" else (0.12, 0.24, 0.56)
        pants_c = (0.28, 0.22, 0.18) if archetype == "alex_servant" else (0.14, 0.16, 0.24)
        hair_c = (0.16, 0.11, 0.08)
        belt_c = (0.48, 0.36, 0.22) if archetype == "alex_servant" else (0.86, 0.20, 0.22)
    elif archetype == "darius":
        skin_c = (0.88, 0.68, 0.52)
        tunic_c = (0.52, 0.22, 0.14)
        pants_c = (0.24, 0.16, 0.12)
        hair_c = (0.10, 0.08, 0.07)
        belt_c = (0.88, 0.70, 0.20)
        width_mul = max(width_mul, 1.18)
    elif archetype == "marcus":
        skin_c = (0.86, 0.69, 0.54)
        tunic_c = (0.26, 0.34, 0.24)
        pants_c = (0.18, 0.16, 0.14)
        hair_c = (0.22, 0.16, 0.12)
        belt_c = (0.55, 0.40, 0.22)
    else:
        rng = random.Random(hash(name) & 0xFFFF)
        skin_c = (0.86, 0.68, 0.52)
        tunic_c = (rng.uniform(0.25, 0.58), rng.uniform(0.22, 0.48), rng.uniform(0.18, 0.36))
        pants_c = (0.20, 0.18, 0.16)
        hair_c = (0.18, 0.12, 0.08)
        belt_c = (0.45, 0.34, 0.22)

    skin_m = make_mat(f"{name}_Skin", skin_c, rough=0.52)
    tunic_m = make_mat(f"{name}_Tunic", tunic_c, rough=0.72)
    pants_m = make_mat(f"{name}_Pants", pants_c, rough=0.75)
    hair_m = make_mat(f"{name}_Hair", hair_c, rough=0.68)
    belt_m = make_mat(f"{name}_Belt", belt_c, rough=0.45, metal=0.25 if archetype == "darius" else 0.0)
    eye_w = make_mat(f"{name}_EyeW", (0.98, 0.98, 1.0), rough=0.2, emit=0.18)
    eye_b = make_mat(f"{name}_EyeB", (0.04, 0.05, 0.07), rough=0.15)
    iris_m = make_mat(f"{name}_Iris", (0.04, 0.05, 0.07), rough=0.15, emit=0.0, emit_col=(1.0, 0.84, 0.28))

    root = bpy.data.objects.new(f"{name}_Root", None)
    scene.collection.objects.link(root)
    root.rotation_mode = "XYZ"
    root.scale = (scale, scale, scale)

    torso = bpy.data.objects.new(f"{name}_Torso", None)
    scene.collection.objects.link(torso)
    torso.parent = root
    torso.location = (0.0, 0.0, 0.95)
    torso.rotation_mode = "XZY"
    tmesh = add_box(f"{name}_TorsoMesh", (0.94 * width_mul, 0.50, 1.00), (0.0, 0.0, 0.50), tunic_m, 0.04, torso)
    add_box(f"{name}_Belt", (0.98 * width_mul, 0.54, 0.14), (0.0, 0.0, 0.12), belt_m, 0.02, torso)

    if archetype == "alex_servant":
        patch_m = make_mat(f"{name}_Patch", (0.30, 0.24, 0.18), rough=0.85)
        add_box(f"{name}_Rag1", (0.34, 0.53, 0.30), (-0.22, -0.01, 0.64), patch_m, 0.01, torso)
        add_box(f"{name}_Rag2", (0.30, 0.53, 0.24), (0.24, 0.0, 0.34), patch_m, 0.01, torso)
    elif archetype == "darius":
        fur_m = make_mat(f"{name}_Fur", (0.64, 0.46, 0.28), rough=0.92)
        gold_m = make_mat(f"{name}_Gold", (0.98, 0.78, 0.22), rough=0.22, metal=0.88)
        add_box(f"{name}_FurPelt", (1.06 * width_mul, 0.58, 0.32), (0.04, 0.02, 0.86), fur_m, 0.06, torso, rot=(0.0, math.radians(-12), 0.0))
        add_cyl(f"{name}_NeckRing", 0.26, 0.08, (0.0, -0.05, 0.98), gold_m, torso)
    elif archetype == "marcus":
        cloak_m = make_mat(f"{name}_Cloak", (0.34, 0.22, 0.16), rough=0.82)
        add_box(f"{name}_Shawl", (1.00, 0.56, 0.28), (0.0, 0.02, 0.85), cloak_m, 0.04, torso)

    leg_l = bpy.data.objects.new(f"{name}_LegL", None)
    scene.collection.objects.link(leg_l)
    leg_l.parent = root
    leg_l.location = (-0.24 * width_mul, 0.0, 0.95)
    leg_l.rotation_mode = "XZY"
    add_box(f"{name}_LegLMesh", (0.43 * width_mul, 0.46, 0.95), (0.0, 0.0, -0.475), pants_m, 0.04, leg_l)

    leg_r = bpy.data.objects.new(f"{name}_LegR", None)
    scene.collection.objects.link(leg_r)
    leg_r.parent = root
    leg_r.location = (0.24 * width_mul, 0.0, 0.95)
    leg_r.rotation_mode = "XZY"
    add_box(f"{name}_LegRMesh", (0.43 * width_mul, 0.46, 0.95), (0.0, 0.0, -0.475), pants_m, 0.04, leg_r)

    arm_l = bpy.data.objects.new(f"{name}_ArmL", None)
    scene.collection.objects.link(arm_l)
    arm_l.parent = torso
    arm_l.location = (-0.50 * width_mul, 0.0, 0.78)
    arm_l.rotation_mode = "XZY"
    add_box(f"{name}_ArmLMesh", (0.38, 0.40, 0.72), (-0.20, 0.0, -0.26), tunic_m, 0.04, arm_l)
    add_box(f"{name}_HandL", (0.35, 0.37, 0.28), (-0.20, 0.0, -0.74), skin_m, 0.04, arm_l)

    arm_r = bpy.data.objects.new(f"{name}_ArmR", None)
    scene.collection.objects.link(arm_r)
    arm_r.parent = torso
    arm_r.location = (0.50 * width_mul, 0.0, 0.78)
    arm_r.rotation_mode = "XZY"
    add_box(f"{name}_ArmRMesh", (0.38, 0.40, 0.72), (0.20, 0.0, -0.26), tunic_m, 0.04, arm_r)
    add_box(f"{name}_HandR", (0.35, 0.37, 0.28), (0.20, 0.0, -0.74), skin_m, 0.04, arm_r)

    if archetype == "darius":
        gold_m = bpy.data.materials.get(f"{name}_Gold") or belt_m
        add_box(f"{name}_CuffL", (0.40, 0.42, 0.14), (-0.20, 0.0, -0.58), gold_m, 0.02, arm_l)
        add_box(f"{name}_CuffR", (0.40, 0.42, 0.14), (0.20, 0.0, -0.58), gold_m, 0.02, arm_r)

    head = add_box(f"{name}_Head", (0.72, 0.72, 0.70), (0.0, 0.0, 1.37), skin_m, 0.12, torso)
    head.rotation_mode = "XZY"
    add_box(f"{name}_HairTop", (0.78, 0.78, 0.22), (0.0, 0.04, 0.34), hair_m, 0.05, head)
    add_box(f"{name}_HairBack", (0.76, 0.22, 0.48), (0.0, 0.30, 0.10), hair_m, 0.04, head)
    if archetype == "darius":
        add_box(f"{name}_Beard", (0.68, 0.16, 0.24), (0.0, -0.32, -0.24), hair_m, 0.03, head)

    eyelids = []
    brows = []
    for sx in (-0.15, 0.15):
        add_box(f"{name}_EyeW_{sx}", (0.14, 0.04, 0.16), (sx, -0.35, 0.05), eye_w, 0.01, head)
        add_box(f"{name}_Iris_{sx}", (0.08, 0.05, 0.10), (sx, -0.36, 0.04), iris_m, 0.01, head)
        lid = add_box(f"{name}_Lid_{sx}", (0.16, 0.06, 0.18), (sx, -0.355, 0.12), skin_m, 0.01, head)
        lid.scale = (1.0, 1.0, 0.08)
        eyelids.append(lid)
        brow = add_box(f"{name}_Brow_{sx}", (0.18, 0.06, 0.05), (sx, -0.365, 0.17), hair_m, 0.01, head)
        brows.append(brow)

    mouth = add_box(f"{name}_Mouth", (0.18, 0.05, 0.05), (0.0, -0.36, -0.14), eye_b, 0.01, head)

    # 7-Stage Stone & Gold Warrior Armor (initially hidden/scaled zero when with_armor=True)
    armor: dict[str, list[bpy.types.Object]] = {}
    if with_armor:
        a_stone = make_mat(f"{name}_ArmorStone", (0.28, 0.32, 0.40), rough=0.35, metal=0.45)
        a_gold = make_mat(f"{name}_ArmorGold", (0.98, 0.78, 0.22), rough=0.22, metal=0.88, emit=0.25)
        a_rune = make_mat(f"{name}_ArmorRune", (0.35, 0.90, 1.0), rough=0.1, emit=3.2)

        armor["stage1_boots"] = [
            add_box(f"{name}_BootL", (0.50, 0.56, 0.34), (0.0, -0.04, -0.78), a_stone, 0.03, leg_l),
            add_box(f"{name}_BootR", (0.50, 0.56, 0.34), (0.0, -0.04, -0.78), a_stone, 0.03, leg_r),
        ]
        armor["stage2_legs"] = [
            add_box(f"{name}_GreaveL", (0.48, 0.50, 0.52), (0.0, 0.0, -0.34), a_stone, 0.03, leg_l),
            add_box(f"{name}_GreaveR", (0.48, 0.50, 0.52), (0.0, 0.0, -0.34), a_stone, 0.03, leg_r),
        ]
        armor["stage3_chest"] = [
            add_box(f"{name}_ChestArmor", (1.04, 0.58, 0.76), (0.0, 0.0, 0.56), a_stone, 0.04, torso),
            add_box(f"{name}_ChestTrim", (1.06, 0.60, 0.14), (0.0, 0.0, 0.16), a_gold, 0.02, torso),
        ]
        armor["stage4_shoulders"] = [
            add_box(f"{name}_PauldronL", (0.52, 0.54, 0.38), (-0.22, 0.0, 0.02), a_stone, 0.05, arm_l),
            add_box(f"{name}_PauldronR", (0.52, 0.54, 0.38), (0.22, 0.0, 0.02), a_stone, 0.05, arm_r),
            add_box(f"{name}_PauldronGoldL", (0.54, 0.56, 0.10), (-0.22, 0.0, 0.14), a_gold, 0.02, arm_l),
            add_box(f"{name}_PauldronGoldR", (0.54, 0.56, 0.10), (0.22, 0.0, 0.14), a_gold, 0.02, arm_r),
        ]
        armor["stage5_arms"] = [
            add_box(f"{name}_VambraceL", (0.44, 0.46, 0.42), (-0.20, 0.0, -0.44), a_stone, 0.03, arm_l),
            add_box(f"{name}_VambraceR", (0.44, 0.46, 0.42), (0.20, 0.0, -0.44), a_stone, 0.03, arm_r),
        ]
        armor["stage6_rune"] = [
            add_box(f"{name}_ChestRune", (0.24, 0.08, 0.24), (0.0, -0.30, 0.58), a_rune, 0.01, torso, rot=(0.0, math.radians(45), 0.0)),
        ]
        armor["stage7_helmet"] = [
            add_box(f"{name}_HelmTop", (0.84, 0.84, 0.32), (0.0, 0.02, 0.36), a_stone, 0.05, head),
            add_box(f"{name}_HelmCheekL", (0.14, 0.64, 0.50), (-0.36, 0.06, -0.02), a_stone, 0.02, head),
            add_box(f"{name}_HelmCheekR", (0.14, 0.64, 0.50), (0.36, 0.06, -0.02), a_stone, 0.02, head),
            add_box(f"{name}_HelmCrest", (0.16, 0.72, 0.24), (0.0, 0.04, 0.54), a_gold, 0.02, head),
        ]
        for objs in armor.values():
            for o in objs:
                o.scale = (0.001, 0.001, 0.001)

    return {
        "name": name,
        "root": root,
        "torso": torso,
        "torso_mesh": tmesh,
        "head": head,
        "leg_l": leg_l,
        "leg_r": leg_r,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "mouth": mouth,
        "eyelids": eyelids,
        "brows": brows,
        "skin_mat": skin_m,
        "tunic_mat": tunic_m,
        "iris_mat": iris_m,
        "armor": armor,
        "scale": scale,
        "width_mul": width_mul,
    }


def animate_speech_and_blink(
    rig: dict[str, Any],
    frame: int,
    t_global: float,
    beats: list[dict[str, Any]],
    role_match: set[str],
    base_mouth: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> bool:
    """Animate lip-sync mouth flap & natural blinks whenever rig's role is speaking."""
    speaking = False
    for b in beats:
        if b["role"] in role_match and b["start_sec"] <= t_global <= b["end_sec"]:
            speaking = True
            break
    mouth = rig["mouth"]
    if speaking:
        flap = 0.8 + 1.45 * abs(math.sin(t_global * 19.0)) + 0.5 * abs(math.cos(t_global * 11.0))
        mouth.scale = (base_mouth[0] * 1.15, 1.0, base_mouth[2] * flap)
    else:
        mouth.scale = base_mouth
    mouth.keyframe_insert(data_path="scale", frame=frame)

    # Periodic natural blink (~every 3.6s)
    ph = (t_global + (hash(rig["name"]) % 7) * 0.4) % 3.6
    lid_s = 1.0 if ph < 0.14 else 0.08
    for lid in rig["eyelids"]:
        lid.scale = (1.0, 1.0, lid_s)
        lid.keyframe_insert(data_path="scale", frame=frame)
    return speaking


def build_legendary_sword(scene: bpy.types.Scene, pos: tuple[float, float, float] = (0.0, 0.0, 1.92)) -> dict[str, Any]:
    blade_m = make_mat("LegBlade", (0.86, 0.92, 1.0), rough=0.14, metal=0.92, emit=0.35)
    guard_m = make_mat("LegGuard", (0.98, 0.76, 0.18), rough=0.22, metal=0.90, emit=0.25)
    grip_m = make_mat("LegGrip", (0.24, 0.13, 0.08), rough=0.68)
    rune_m = make_mat("LegSwordRune", (0.30, 0.90, 1.0), rough=0.10, emit=0.5, emit_col=(0.35, 0.92, 1.0))

    piv = bpy.data.objects.new("SwordPivot", None)
    scene.collection.objects.link(piv)
    piv.rotation_mode = "ZXY"
    piv.location = pos

    add_cyl("SwordGrip", 0.055, 0.34, (0.0, 0.0, 0.0), grip_m, piv)
    add_cyl("SwordPommel", 0.095, 0.11, (0.0, 0.0, 0.21), guard_m, piv)
    add_box("SwordCrossguard", (0.62, 0.14, 0.12), (0.0, 0.0, -0.20), guard_m, 0.02, piv)
    add_box("SwordBlade", (0.17, 0.05, 1.18), (0.0, 0.0, -0.82), blade_m, 0.012, piv)
    add_box("SwordRuneStrip", (0.055, 0.06, 1.02), (0.0, 0.0, -0.78), rune_m, 0.004, piv)

    return {"pivot": piv, "blade_mat": blade_m, "rune_mat": rune_m}


def build_village_environment(scene: bpy.types.Scene, night: bool = False) -> dict[str, Any]:
    """Build living Stone Age valley, river, mountains, huts with smoke, campfires, trees."""
    ground_m = make_mat("ValleyGround", (0.18, 0.28, 0.14) if not night else (0.08, 0.12, 0.07), rough=0.92)
    rock_m = make_mat("ValleyRock", (0.28, 0.27, 0.26), rough=0.88)
    wood_m = make_mat("HutWood", (0.34, 0.21, 0.12), rough=0.82)
    hide_m = make_mat("HutHide", (0.66, 0.50, 0.34), rough=0.86)
    leaf_m = make_mat("TreeLeaf", (0.14, 0.32, 0.14) if not night else (0.06, 0.14, 0.08), rough=0.80)
    water_m = make_mat("RiverWater", (0.16, 0.44, 0.62), rough=0.14, metal=0.15)
    fire_m = make_mat("CampFireFlame", (1.0, 0.46, 0.08), rough=0.2, emit=4.8)
    smoke_m = make_mat("HutSmoke", (0.72, 0.74, 0.78), rough=0.9, alpha=0.45)

    add_box("ValleyFloor", (140.0, 140.0, 0.6), (0.0, 0.0, -0.3), ground_m, 0.0)
    river = add_box("VillageRiver", (140.0, 6.5, 0.12), (0.0, 22.0, 0.04), water_m, 0.0)

    # Massive distant Stone Age mountain silhouettes
    for idx, (mx, my, r1, h) in enumerate((
        (-36.0, 56.0, 22.0, 28.0), (0.0, 64.0, 26.0, 36.0), (38.0, 54.0, 22.0, 26.0), (-58.0, 35.0, 18.0, 22.0), (55.0, 38.0, 18.0, 24.0)
    )):
        add_cone(f"DistMtn_{idx}", r1, 2.2, h, (mx, my, h * 0.45), rock_m, verts=7)

    # Primitive Stone Age huts + rising smoke puffs
    smoke_puffs: list[tuple[bpy.types.Object, tuple[float, float, float], float]] = []
    hut_coords = ((-8.5, 6.0, 0.3), (8.2, 5.5, -0.4), (-11.0, -4.5, 0.8), (10.5, -3.8, -0.7), (0.0, 11.5, 0.0))
    for i, (hx, hy, rotz) in enumerate(hut_coords):
        add_cyl(f"HutBase_{i}", 2.2, 1.3, (hx, hy, 0.65), rock_m, verts=8)
        add_cone(f"HutRoof_{i}", 2.55, 0.35, 2.4, (hx, hy, 2.35), hide_m, verts=8, rot=(0.0, 0.0, rotz))
        add_box(f"HutDoor_{i}", (0.85, 0.4, 1.3), (hx, hy - 2.0, 0.65), wood_m, 0.02)
        for s_i in range(4):
            sp = add_box(f"Smoke_{i}_{s_i}", (0.42, 0.42, 0.42), (hx, hy, 3.6 + s_i * 0.9), smoke_m, 0.12)
            smoke_puffs.append((sp, (hx, hy, 3.6), s_i * 0.25))

    # Central campfire + animated flame tongues + flicker point light
    flames: list[tuple[bpy.types.Object, float]] = []
    for i in range(6):
        ang = i * (math.pi / 3.0)
        add_box(f"FireStone_{i}", (0.35, 0.35, 0.25), (math.cos(ang) * 0.72, math.sin(ang) * 0.72, 0.12), rock_m, 0.05)
        add_box(f"FireLog_{i}", (0.18, 0.85, 0.16), (0.0, 0.0, 0.15), wood_m, 0.02, rot=(0.0, 0.0, ang))
    for i in range(4):
        fl = add_cone(f"Flame_{i}", 0.26, 0.03, 0.78, ((i - 1.5) * 0.14, 0.0, 0.48), fire_m, verts=6)
        flames.append((fl, i * 1.4))

    fire_light = bpy.data.lights.new("CampfireLight", type="POINT")
    fire_light.energy = 420.0 if night else 180.0
    fire_light.color = (1.0, 0.56, 0.18)
    flo = bpy.data.objects.new("CampfireLight", fire_light)
    scene.collection.objects.link(flo)
    flo.location = (0.0, 0.0, 1.15)

    # Dense surrounding forest trees (keep southern camera corridor y < -4, |x| < 18 clear so shots never clip canopies)
    rng = random.Random(77)
    for i in range(28):
        ang = rng.uniform(0.0, math.pi * 2.0)
        rad = rng.uniform(16.0, 44.0)
        tx, ty = math.cos(ang) * rad, math.sin(ang) * rad
        if abs(ty - 22.0) < 4.5 or (ty < -3.0 and abs(tx) < 20.0):
            continue
        th = rng.uniform(3.2, 5.4)
        add_cyl(f"TreeTrunk_{i}", 0.28, th, (tx, ty, th * 0.5), wood_m, verts=8)
        add_box(f"TreeLeaf_{i}", (2.6, 2.6, 2.8), (tx, ty, th + 0.8), leaf_m, 0.24)

    return {"flames": flames, "fire_light": fire_light, "smoke_puffs": smoke_puffs, "river": river}


def animate_village_environment(env: dict[str, Any], frame: int, u: float, night: bool = False) -> None:
    for fl, ph in env["flames"]:
        flick = 0.82 + 0.35 * math.sin(u * 38.0 + ph)
        fl.scale = (0.9 + 0.15 * math.cos(u * 29.0 + ph), 0.9, flick)
        fl.keyframe_insert(data_path="scale", frame=frame)
    env["fire_light"].energy = (420.0 if night else 180.0) * (0.85 + 0.24 * math.sin(u * 44.0))
    env["fire_light"].keyframe_insert(data_path="energy", frame=frame)
    for sp, (bx, by, bz), off in env["smoke_puffs"]:
        cy = (u * 1.4 + off) % 1.0
        sp.location = (bx + math.sin(cy * 6.28) * 0.35, by, bz + cy * 3.8)
        sc = 0.7 + cy * 1.2
        sp.scale = (sc, sc, sc)
        sp.keyframe_insert(data_path="location", frame=frame)
        sp.keyframe_insert(data_path="scale", frame=frame)


def build_summit_platform(scene: bpy.types.Scene) -> dict[str, Any]:
    """Build towering Mount Veyron ancient stone summit altar, runes, rock, and drifting fog clouds."""
    stone_m = make_mat("SummitStone", (0.24, 0.26, 0.30), rough=0.84)
    dark_m = make_mat("SummitDark", (0.14, 0.16, 0.20), rough=0.88)
    rune_m = make_mat("SummitFloorRune", (0.25, 0.82, 1.0), rough=0.15, emit=0.25, emit_col=(0.30, 0.90, 1.0))
    gold_rune_m = make_mat("SummitGoldBurst", (1.0, 0.82, 0.28), rough=0.15, emit=0.0, emit_col=(1.0, 0.82, 0.28))
    fog_m = make_mat("SummitFog", (0.68, 0.74, 0.84), rough=0.95, alpha=0.28)

    add_box("MountSummitCliff", (34.0, 34.0, 14.0), (0.0, 0.0, -7.0), dark_m, 0.2)
    add_cyl("AltarTier1", 6.2, 0.38, (0.0, 0.0, 0.19), stone_m, verts=8)
    add_cyl("AltarTier2", 4.4, 0.32, (0.0, 0.0, 0.52), stone_m, verts=8)
    floor_rune = add_cyl("AltarRuneRing", 3.35, 0.04, (0.0, 0.0, 0.68), rune_m, verts=24)
    add_cyl("AltarRuneCap", 3.00, 0.046, (0.0, 0.0, 0.682), stone_m, verts=24)

    # Massive Sword Rock + Crack fragments
    add_box("HeroBoulder", (1.85, 1.55, 1.15), (0.0, 0.0, 1.18), dark_m, 0.20, rot=(0.04, -0.05, 0.2))
    rock_rune = add_cyl("RockSocketGlow", 0.30, 0.06, (0.0, 0.0, 1.74), rune_m, verts=16)

    crack_chunks = []
    for idx, ang in enumerate((0.4, 1.8, 3.1, 4.7, 5.5)):
        ch = add_box(
            f"CrackChunk_{idx}",
            (0.45, 0.38, 0.32),
            (math.cos(ang) * 0.52, math.sin(ang) * 0.52, 1.58),
            stone_m,
            0.05,
        )
        crack_chunks.append((ch, ang, (math.cos(ang) * 0.52, math.sin(ang) * 0.52, 1.58)))

    # Ancient broken ruin pillars framing background & far flanks (never blocking southern camera sightlines)
    for idx, (px, py, ph) in enumerate(((-5.8, 4.8, 4.6), (5.8, 4.6, 5.0), (-7.8, 1.6, 3.6), (7.8, 1.4, 3.8))):
        add_box(f"RuinPillar_{idx}", (0.78, 0.78, ph), (px, py, ph * 0.5), dark_m, 0.05)
        add_box(f"RuinPillarRune_{idx}", (0.82, 0.22, 0.32), (px, py - 0.32, ph * 0.62), rune_m, 0.01)

    # Drifting mountain fog banks & distant clouds
    fogs = []
    for i in range(6):
        ang = i * (math.pi / 3.0)
        fx, fy = math.cos(ang) * 14.0, math.sin(ang) * 14.0
        fg = add_box(f"FogBank_{i}", (11.0, 5.5, 1.4), (fx, fy, -0.8 + (i % 2) * 1.4), fog_m, 0.3, rot=(0.0, 0.0, ang))
        fogs.append((fg, fx, fy, i))

    return {
        "floor_rune_mat": rune_m,
        "gold_mat": gold_rune_m,
        "floor_rune": floor_rune,
        "rock_rune": rock_rune,
        "crack_chunks": crack_chunks,
        "fogs": fogs,
    }


def set_camera_shot(cam: bpy.types.Object, tgt: bpy.types.Object, cam_d: bpy.types.Camera, frame: int, loc: tuple[float, float, float], target: tuple[float, float, float], lens: float = 35.0) -> None:
    cam.location = loc
    tgt.location = target
    cam_d.lens = lens
    cam.keyframe_insert(data_path="location", frame=frame)
    tgt.keyframe_insert(data_path="location", frame=frame)
    cam_d.keyframe_insert(data_path="lens", frame=frame)


def mark_cut_interpolation(cam: bpy.types.Object, tgt: bpy.types.Object, cam_d: bpy.types.Camera, cut_frames: set[int]) -> None:
    """Force CONSTANT interpolation right before hard cuts so cameras never whip-pan across cuts."""
    for obj_or_data in (cam, tgt, cam_d):
        anim = getattr(obj_or_data, "animation_data", None)
        if not anim or not anim.action:
            continue
        fcurves = getattr(anim.action, "fcurves", None)
        if fcurves is None and hasattr(anim.action, "layers"):
            # Blender 5.x slotted action layers
            for layer in anim.action.layers:
                for strip in getattr(layer, "strips", []):
                    for bag in getattr(strip, "channelbags", []):
                        for fc in bag.fcurves:
                            for kp in fc.keyframe_points:
                                if int(round(kp.co.x)) in cut_frames:
                                    kp.interpolation = "CONSTANT"
        elif fcurves:
            for fc in fcurves:
                for kp in fc.keyframe_points:
                    if int(round(kp.co.x)) in cut_frames:
                        kp.interpolation = "CONSTANT"


def render_and_stills(scene: bpy.types.Scene, stills: list[tuple[str, float]], fps: int) -> None:
    Path(scene.render.filepath).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(animation=True)
    for still_path, t_sec in stills:
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.use_file_extension = True
        fr = max(scene.frame_start, min(scene.frame_end, int(round(t_sec * fps)) + 1))
        scene.frame_set(fr)
        scene.render.filepath = str(still_path)
        bpy.ops.render.render(write_still=True)
