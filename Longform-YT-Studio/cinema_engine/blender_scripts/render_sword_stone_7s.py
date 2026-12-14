"""Dedicated 7-second 16:9 (1920x1080) Blender 5.3 cinematic shot: Hero approaches and lifts glowing sword from stone."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--job", required=True)
    return p.parse_args(argv)


def _rgba(col: tuple[float, float, float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    return (pow(max(0.0, col[0]), 2.2), pow(max(0.0, col[1]), 2.2), pow(max(0.0, col[2]), 2.2), alpha)


def _mat(name: str, col: tuple[float, float, float], rough: float = 0.4, metal: float = 0.0, emit: float = 0.0) -> bpy.types.Material:
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        c = _rgba(col)
        bsdf.inputs["Base Color"].default_value = c
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = rough
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metal
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = c
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit
    return m


def _box(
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


def _cyl(name: str, rad: float, depth: float, loc: tuple[float, float, float], mat: bpy.types.Material, parent: bpy.types.Object | None = None) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=rad, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def _setup_compositor_glow(scene: bpy.types.Scene) -> None:
    try:
        scene.use_nodes = True
        nt = getattr(scene, "node_tree", None)
        if nt is None:
            return
        nodes = nt.nodes
        links = nt.links
        rl = next((n for n in nodes if n.type == "R_LAYERS"), None)
        comp = next((n for n in nodes if n.type == "COMPOSITE"), None)
        if rl and comp:
            glare = nodes.new("CompositorNodeGlare")
            glare.glare_type = "FOG_GLOW"
            glare.quality = "MEDIUM"
            glare.threshold = 1.05
            glare.size = 6
            links.new(rl.outputs["Image"], glare.inputs["Image"])
            links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def _smoothstep(t: float) -> float:
    c = max(0.0, min(1.0, t))
    return c * c * (3.0 - 2.0 * c)


def run_job(job_path: Path) -> None:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    avail = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = int(job.get("width", 1920))
    scene.render.resolution_y = int(job.get("height", 1080))
    scene.render.resolution_percentage = 100
    fps = int(job.get("fps", 30))
    scene.render.fps = fps
    dur_sec = float(job.get("duration_sec", 7.0))
    total_frames = max(30, int(round(dur_sec * fps)))
    scene.frame_start = 1
    scene.frame_end = total_frames

    if hasattr(scene, "view_settings"):
        try:
            scene.view_settings.view_transform = "AgX"
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            scene.view_settings.view_transform = "Standard"

    eevee = getattr(scene, "eevee", None)
    if eevee:
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = int(job.get("eevee_samples", 10))
        if hasattr(eevee, "use_shadows"):
            eevee.use_shadows = True
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = False

    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "REALTIME"
    scene.render.use_file_extension = False
    scene.render.filepath = str(job["output_path"])

    # Twilight mystic forest clearing sky gradient
    if scene.world is None:
        scene.world = bpy.data.worlds.new("MysticWorld")
    scene.world.use_nodes = True
    wnt = scene.world.node_tree
    wnt.nodes.clear()
    out_w = wnt.nodes.new("ShaderNodeOutputWorld")
    bg_w = wnt.nodes.new("ShaderNodeBackground")
    bg_w.inputs[1].default_value = 0.95
    tex_c = wnt.nodes.new("ShaderNodeTexCoord")
    sep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = wnt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = _rgba((0.06, 0.11, 0.18))
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = _rgba((0.02, 0.03, 0.08))
    wnt.links.new(tex_c.outputs["Generated"], sep.inputs["Vector"])
    wnt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    wnt.links.new(ramp.outputs["Color"], bg_w.inputs["Color"])
    wnt.links.new(bg_w.outputs["Background"], out_w.inputs["Surface"])

    # Environment materials
    moss_m = _mat("MossGround", (0.10, 0.24, 0.14), rough=0.78)
    stone_m = _mat("StoneMat", (0.24, 0.26, 0.30), rough=0.72)
    stone_dark = _mat("StoneDark", (0.16, 0.18, 0.22), rough=0.76)
    wood_m = _mat("TreeWood", (0.24, 0.15, 0.09), rough=0.80)
    leaf_m = _mat("TreeLeaf", (0.08, 0.28, 0.16), rough=0.68)
    rune_cyan = _mat("RuneCyan", (0.18, 0.88, 1.0), emit=3.8)
    rune_gold = _mat("RuneGold", (1.0, 0.78, 0.22), emit=4.2)

    # Terrain, ancient stone dais & background mystic trees/pillars
    _box("ClearingGround", (50.0, 50.0, 0.4), (0.0, 0.0, -0.2), moss_m, 0.0)
    _cyl("StoneDaisBase", 2.35, 0.28, (0.0, 0.6, 0.14), stone_dark)
    _cyl("StoneDaisTop", 1.75, 0.22, (0.0, 0.6, 0.36), stone_m)

    # Hero boulder containing the sword
    _box("SwordRockMain", (1.45, 1.25, 0.92), (0.0, 0.65, 0.86), stone_m, 0.18, rot=(0.06, -0.04, 0.22))
    _box("SwordRockShoulder", (1.10, 0.95, 0.62), (0.28, 0.52, 0.66), stone_dark, 0.14, rot=(-0.05, 0.10, -0.35))
    rune_ring = _cyl("RockRuneRing", 0.42, 0.05, (0.0, 0.62, 1.32), rune_cyan)

    # Ancient rune pillars & silhouette trees framing 16:9 horizon
    for idx, (px, py, ph) in enumerate(((-4.6, 4.4, 4.8), (4.8, 4.2, 5.2), (-6.8, 7.2, 5.8), (6.5, 6.8, 5.4))):
        _box(f"Pillar_{idx}", (0.72, 0.72, ph), (px, py, ph * 0.5), stone_dark, 0.05)
        _box(f"PillarRune_{idx}", (0.76, 0.18, 0.36), (px, py - 0.30, ph * 0.62), rune_cyan, 0.01)

    for idx, (tx, ty) in enumerate(((-8.5, 5.5), (-3.2, 8.6), (3.4, 9.0), (8.4, 5.0), (-11.0, 1.5), (10.5, 2.0))):
        _cyl(f"Trunk_{idx}", 0.28, 3.6, (tx, ty, 1.8), wood_m)
        _box(f"Canopy_{idx}", (2.4, 2.4, 2.6), (tx, ty, 4.1), leaf_m, 0.22)

    # Hero Sword rigged cleanly on SwordPivot (located inside rock fissure initially)
    blade_mat = _mat("HeroBlade", (0.86, 0.92, 1.0), rough=0.14, metal=0.92, emit=0.55)
    guard_mat = _mat("HeroGuard", (0.98, 0.76, 0.20), rough=0.22, metal=0.88, emit=0.35)
    grip_mat = _mat("HeroGrip", (0.22, 0.12, 0.08), rough=0.65)

    sword_piv = bpy.data.objects.new("SwordPivot", None)
    scene.collection.objects.link(sword_piv)
    sword_piv.rotation_mode = "ZXY"
    sword_rock_pos = (0.0, 0.62, 1.92)  # Hilt grip height above boulder
    sword_piv.location = sword_rock_pos

    # Grip at (0,0,0), crossguard below/at grip, blade extends DOWN (-Z) into the boulder!
    _cyl("SwordGrip", 0.055, 0.34, (0.0, 0.0, 0.0), grip_mat, sword_piv)
    _cyl("SwordPommel", 0.095, 0.11, (0.0, 0.0, 0.21), guard_mat, sword_piv)
    _box("SwordCrossguard", (0.58, 0.14, 0.11), (0.0, 0.0, -0.20), guard_mat, 0.02, sword_piv)
    _box("SwordBlade", (0.16, 0.045, 1.12), (0.0, 0.0, -0.78), blade_mat, 0.01, sword_piv)
    _box("SwordBladeCore", (0.05, 0.055, 1.00), (0.0, 0.0, -0.76), rune_cyan, 0.005, sword_piv)

    # Floating glowing magic embers around boulder
    embers = []
    for i in range(10):
        ang = i * (math.pi * 2.0 / 10.0)
        rad = 0.75 + (i % 3) * 0.28
        e = _box(f"Ember_{i}", (0.07, 0.07, 0.07), (math.cos(ang) * rad, 0.62 + math.sin(ang) * rad, 1.1 + (i % 4) * 0.35), rune_gold if i % 2 else rune_cyan, 0.01)
        embers.append((e, ang, rad, 1.0 + (i % 4) * 0.3))

    # Build articulated R6 Hero Knight / Traveler
    skin_m = _mat("HeroSkin", (0.94, 0.78, 0.64), rough=0.45)
    tunic_m = _mat("HeroTunic", (0.14, 0.38, 0.88), rough=0.38)
    armor_m = _mat("HeroArmor", (0.76, 0.80, 0.86), rough=0.26, metal=0.75)
    cape_m = _mat("HeroCape", (0.78, 0.14, 0.20), rough=0.65)
    pants_m = _mat("HeroPants", (0.14, 0.16, 0.22), rough=0.58)
    hair_m = _mat("HeroHair", (0.14, 0.10, 0.08), rough=0.62)
    eye_m = _mat("HeroEye", (0.05, 0.06, 0.08), rough=0.20)
    eye_w = _mat("HeroEyeWhite", (0.98, 0.98, 1.0), emit=0.25)

    hero_root = bpy.data.objects.new("HeroRoot", None)
    scene.collection.objects.link(hero_root)
    hero_root.rotation_mode = "XYZ"

    torso_piv = bpy.data.objects.new("HeroTorso", None)
    scene.collection.objects.link(torso_piv)
    torso_piv.parent = hero_root
    torso_piv.location = (0.0, 0.0, 0.95)
    torso_piv.rotation_mode = "XZY"
    _box("HeroTorsoMesh", (0.96, 0.50, 1.00), (0.0, 0.0, 0.50), tunic_m, 0.04, torso_piv)
    _box("HeroChestPlate", (0.98, 0.54, 0.44), (0.0, 0.0, 0.70), armor_m, 0.03, torso_piv)
    _box("HeroBelt", (0.99, 0.54, 0.14), (0.0, 0.0, 0.12), guard_mat, 0.02, torso_piv)
    cape = _box("HeroCapeMesh", (0.86, 0.08, 1.25), (0.0, 0.31, 0.35), cape_m, 0.02, torso_piv, rot=(math.radians(10), 0.0, 0.0))

    leg_l = bpy.data.objects.new("HeroLegL", None)
    scene.collection.objects.link(leg_l)
    leg_l.parent = hero_root
    leg_l.location = (-0.24, 0.0, 0.95)
    leg_l.rotation_mode = "XZY"
    _box("HeroLegLMesh", (0.44, 0.46, 0.95), (0.0, 0.0, -0.475), pants_m, 0.04, leg_l)

    leg_r = bpy.data.objects.new("HeroLegR", None)
    scene.collection.objects.link(leg_r)
    leg_r.parent = hero_root
    leg_r.location = (0.24, 0.0, 0.95)
    leg_r.rotation_mode = "XZY"
    _box("HeroLegRMesh", (0.44, 0.46, 0.95), (0.0, 0.0, -0.475), pants_m, 0.04, leg_r)

    arm_l = bpy.data.objects.new("HeroArmL", None)
    scene.collection.objects.link(arm_l)
    arm_l.parent = torso_piv
    arm_l.location = (-0.50, 0.0, 0.78)
    arm_l.rotation_mode = "XZY"
    _box("HeroArmLMesh", (0.38, 0.40, 0.92), (-0.20, 0.0, -0.26), tunic_m, 0.04, arm_l)
    _box("HeroHandL", (0.34, 0.36, 0.24), (-0.20, 0.0, -0.76), skin_m, 0.04, arm_l)

    arm_r = bpy.data.objects.new("HeroArmR", None)
    scene.collection.objects.link(arm_r)
    arm_r.parent = torso_piv
    arm_r.location = (0.50, 0.0, 0.78)
    arm_r.rotation_mode = "XZY"
    _box("HeroArmRMesh", (0.38, 0.40, 0.92), (0.20, 0.0, -0.26), tunic_m, 0.04, arm_r)
    _box("HeroHandR", (0.34, 0.36, 0.24), (0.20, 0.0, -0.76), skin_m, 0.04, arm_r)

    head = _box("HeroHead", (0.72, 0.72, 0.70), (0.0, 0.0, 1.37), skin_m, 0.12, torso_piv)
    _box("HeroHairTop", (0.78, 0.78, 0.22), (0.0, 0.04, 0.34), hair_m, 0.05, head)
    _box("HeroHairBack", (0.76, 0.22, 0.48), (0.0, 0.30, 0.10), hair_m, 0.04, head)
    for sx in (-0.15, 0.15):
        _box(f"EyeW_{sx}", (0.14, 0.05, 0.16), (sx, -0.35, 0.04), eye_w, 0.01, head)
        _box(f"EyeP_{sx}", (0.07, 0.06, 0.10), (sx, -0.36, 0.03), eye_m, 0.01, head)
    mouth_box = _box("HeroMouth", (0.18, 0.05, 0.05), (0.0, -0.36, -0.15), eye_m, 0.01, head)

    # Cinematic 3-point + dramatic overhead shaft light over the sword rock
    sun = bpy.data.lights.new("MoonSun", type="SUN")
    sun.energy = 1.8
    sun.color = (0.68, 0.80, 1.0)
    so = bpy.data.objects.new("MoonSun", sun)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(20), math.radians(35))

    rock_spot = bpy.data.lights.new("SwordSpot", type="SPOT")
    rock_spot.energy = 1600.0
    rock_spot.spot_size = math.radians(38.0)
    rock_spot.spot_blend = 0.45
    rock_spot.color = (1.0, 0.88, 0.58)
    rso = bpy.data.objects.new("SwordSpot", rock_spot)
    scene.collection.objects.link(rso)
    rso.location = (0.0, 0.55, 7.2)
    rso.rotation_euler = (0.0, 0.0, 0.0)

    rim = bpy.data.lights.new("HeroRim", type="AREA")
    rim.energy = 320.0
    rim.size = 4.0
    rim.color = (0.30, 0.82, 1.0)
    ro = bpy.data.objects.new("HeroRim", rim)
    scene.collection.objects.link(ro)
    ro.location = (2.8, 3.6, 3.8)
    ro.rotation_euler = (math.radians(-65), 0.0, math.radians(145))

    sword_burst = bpy.data.lights.new("SwordBurst", type="POINT")
    sword_burst.energy = 45.0
    sword_burst.color = (0.28, 0.92, 1.0)
    sbo = bpy.data.objects.new("SwordBurst", sword_burst)
    scene.collection.objects.link(sbo)
    sbo.location = (0.0, 0.55, 1.65)

    # 16:9 Cinema Camera
    cam_tgt = bpy.data.objects.new("CinemaTarget", None)
    scene.collection.objects.link(cam_tgt)
    cam_d = bpy.data.cameras.new("CinemaCamera")
    cam_d.lens = 36.0
    cam_d.dof.use_dof = False
    cam = bpy.data.objects.new("CinemaCamera", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    trk = cam.constraints.new("TRACK_TO")
    trk.target = cam_tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    def _hand_world(
        hx: float,
        hy: float,
        hz: float,
        yaw_deg: float,
        torso_p_deg: float,
        arm_x_deg: float,
        arm_y_deg: float,
        is_right: bool = True,
    ) -> Vector:
        m_root = Matrix.Translation(Vector((hx, hy, hz))) @ Euler((0.0, 0.0, math.radians(yaw_deg)), "XYZ").to_matrix().to_4x4()
        m_torso = Matrix.Translation(Vector((0.0, 0.0, 0.95))) @ Euler((math.radians(torso_p_deg), 0.0, 0.0), "XZY").to_matrix().to_4x4()
        sx = 0.50 if is_right else -0.50
        gx = 0.18 if is_right else -0.18
        m_arm = Matrix.Translation(Vector((sx, 0.0, 0.78))) @ Euler((math.radians(arm_x_deg), math.radians(arm_y_deg), 0.0), "XZY").to_matrix().to_4x4()
        return (m_root @ m_torso @ m_arm) @ Vector((gx, -0.04, -0.78))

    # Choreography timing (7.0s = 210 frames):
    # Hero local front is -Y; +torso_p leans FORWARD (-Y), -arm_sw swings arms FORWARD (-Y).
    # [0.00 - 0.30] Walk purposefully from left clearing (-4.2, 0.90) up onto dais edge (-1.04, 0.62)
    # [0.30 - 0.44] Plant feet, lean forward (+20 deg torso), reach both hands right onto sword grip
    # [0.44 - 0.68] Strain & pull straight up (-torso heave +20 -> -10 deg), sword breaks free at u=0.58!
    # [0.68 - 1.00] Sweep right arm skyward & forward (-146 deg world, -18 deg out), flip blade UP (-172 deg X) in hand!

    for idx, frame in enumerate(range(1, total_frames + 1)):
        u = idx / max(1, total_frames - 1)

        if u < 0.30:
            wu = u / 0.30
            sw = _smoothstep(wu)
            hx = -4.2 + 3.16 * sw
            hy = 0.90 - 0.28 * sw
            bob = abs(math.sin(wu * math.pi * 4.0)) * 0.075
            leg_ang = math.sin(wu * math.pi * 4.0) * 38.0
            arm_l_sw = -math.sin(wu * math.pi * 4.0) * 32.0
            arm_r_sw = math.sin(wu * math.pi * 4.0) * 32.0
            arm_l_rs, arm_r_rs = 0.0, 0.0
            torso_p, head_n = 6.0, -4.0
            yaw = 88.0 - 12.0 * _smoothstep(max(0.0, (wu - 0.60) / 0.40))
            hz = 0.0 + 0.38 * _smoothstep(max(0.0, (wu - 0.45) / 0.55)) + bob
            sword_loc = sword_rock_pos
            sword_rot = (0.0, 0.0, 0.0)
            burst_e = 45.0
            mouth_s = (1.0, 1.0, 1.0)
        elif u < 0.44:
            ru = (u - 0.30) / 0.14
            sr = _smoothstep(ru)
            hx, hy, hz = -1.04, 0.62, 0.38
            yaw = 76.0 + 6.0 * sr
            leg_ang = 12.0 * sr
            torso_p = 6.0 + 16.0 * sr
            head_n = -4.0 - 10.0 * sr
            # Positive torso tilt (+22 deg) moves shoulders forward; arm_sw=-88 deg aims hands directly at hilt!
            arm_l_sw = -88.0 * sr
            arm_r_sw = -88.0 * sr
            arm_l_rs = 12.0 * sr
            arm_r_rs = -12.0 * sr
            sword_loc = sword_rock_pos
            sword_rot = (0.0, 0.0, 0.0)
            burst_e = 65.0 + 95.0 * sr
            mouth_s = (1.0, 1.0, 1.0)
        elif u < 0.68:
            pu = (u - 0.44) / 0.24
            sp = _smoothstep(pu)
            hx, hy = -1.04 - 0.08 * sp, 0.62
            yaw = 82.0 - 16.0 * sp
            crouch = math.sin(min(1.0, pu / 0.55) * math.pi) * -0.10
            hz = 0.38 + crouch
            tremble = math.sin(idx * 2.4) * 2.2 if pu < 0.38 else 0.0
            leg_ang = 14.0 + (6.0 * (1.0 - sp))
            # Pull torso smoothly from +22 forward brace back to -8 heave!
            torso_p = 22.0 - 30.0 * sp + tremble
            head_n = -14.0 + 22.0 * sp
            # Lift arms smoothly from grip (-88 deg) up above shoulders (-138 deg) so sword clears rock!
            arm_l_sw = -88.0 - 50.0 * sp
            arm_r_sw = -88.0 - 50.0 * sp
            arm_l_rs = 12.0 * (1.0 - 0.3 * sp)
            arm_r_rs = -12.0 * (1.0 - 0.3 * sp)
            hr_w = _hand_world(hx, hy, hz, yaw, torso_p, arm_r_sw, arm_r_rs, True)
            hl_w = _hand_world(hx, hy, hz, yaw, torso_p, arm_l_sw, arm_l_rs, False)
            hands_mid = (hr_w + hl_w) * 0.5
            lift_p = _smoothstep(max(0.0, (pu - 0.14) / 0.86))
            # Pull sword vertically straight out of stone, converging smoothly onto hero hands with zero pop
            wiggle = math.radians(math.sin(idx * 3.1) * 1.8) if pu < 0.34 else 0.0
            sx = sword_rock_pos[0] + (hands_mid.x - sword_rock_pos[0]) * lift_p
            sy = sword_rock_pos[1] + (hands_mid.y - sword_rock_pos[1]) * lift_p
            sz = sword_rock_pos[2] + (hands_mid.z - sword_rock_pos[2]) * lift_p
            sword_loc = (sx, sy, sz)
            sword_rot = (wiggle, 0.0, math.radians(yaw))
            burst_e = 160.0 + (1150.0 * math.sin(min(1.0, max(0.0, (pu - 0.25) / 0.50)) * math.pi) if pu >= 0.25 else 0.0)
            mouth_s = (1.25, 1.0, 2.0) if pu > 0.38 else (1.0, 1.0, 1.0)
        else:
            tu = (u - 0.68) / 0.32
            st = _smoothstep(tu)
            hx, hy, hz = -1.12, 0.62, 0.38 + math.sin(tu * math.pi) * 0.02
            yaw = 66.0 - 42.0 * st
            leg_ang = 10.0
            torso_p = -8.0 + 12.0 * st
            head_n = 8.0 + 8.0 * st
            # Left arm lowers smoothly to heroic ready stance; right arm thrusts skyward & out to the side
            arm_l_sw = -138.0 + 114.0 * st
            arm_r_sw = -138.0 - 24.0 * st
            arm_l_rs = 8.4 + 8.0 * st
            arm_r_rs = -8.4 - 12.0 * st
            hr_w = _hand_world(hx, hy, hz, yaw, torso_p, arm_r_sw, arm_r_rs, True)
            hl_w = _hand_world(hx, hy, hz, yaw, torso_p, arm_l_sw, arm_l_rs, False)
            hands_mid_start = (hr_w + hl_w) * 0.5
            blend_hand = _smoothstep(min(1.0, tu / 0.22))
            sword_loc_vec = hands_mid_start.lerp(hr_w, blend_hand)
            sword_loc = (sword_loc_vec.x, sword_loc_vec.y, sword_loc_vec.z)
            # Flip blade smoothly from down (0 deg) through forward (-90 deg) to skyward (-172 deg)
            flip_p = _smoothstep(min(1.0, tu / 0.58))
            sword_rot = (math.radians(-172.0 * flip_p), math.radians(-8.0 * flip_p), math.radians(yaw))
            burst_e = 320.0 - 120.0 * st
            mouth_s = (1.25, 1.0, 1.85)

        hero_root.location = (hx, hy, hz)
        hero_root.rotation_euler = (0.0, 0.0, math.radians(yaw))
        hero_root.keyframe_insert(data_path="location", frame=frame)
        hero_root.keyframe_insert(data_path="rotation_euler", frame=frame)

        torso_piv.rotation_euler = (math.radians(torso_p), 0.0, 0.0)
        torso_piv.keyframe_insert(data_path="rotation_euler", frame=frame)
        head.rotation_euler = (math.radians(head_n), 0.0, 0.0)
        head.keyframe_insert(data_path="rotation_euler", frame=frame)

        leg_l.rotation_euler = (math.radians(leg_ang), 0.0, 0.0)
        leg_r.rotation_euler = (math.radians(-leg_ang), 0.0, 0.0)
        leg_l.keyframe_insert(data_path="rotation_euler", frame=frame)
        leg_r.keyframe_insert(data_path="rotation_euler", frame=frame)

        arm_l.rotation_euler = (math.radians(arm_l_sw), math.radians(arm_l_rs), 0.0)
        arm_r.rotation_euler = (math.radians(arm_r_sw), math.radians(arm_r_rs), 0.0)
        arm_l.keyframe_insert(data_path="rotation_euler", frame=frame)
        arm_r.keyframe_insert(data_path="rotation_euler", frame=frame)

        cape.rotation_euler = (math.radians(12.0 + 8.0 * math.sin(u * math.pi * 6.0)), 0.0, 0.0)
        cape.keyframe_insert(data_path="rotation_euler", frame=frame)

        mouth_box.scale = mouth_s
        mouth_box.keyframe_insert(data_path="scale", frame=frame)

        sword_piv.location = sword_loc
        sword_piv.rotation_euler = sword_rot
        sword_piv.keyframe_insert(data_path="location", frame=frame)
        sword_piv.keyframe_insert(data_path="rotation_euler", frame=frame)

        sword_burst.energy = burst_e
        sword_burst.keyframe_insert(data_path="energy", frame=frame)
        rune_ring.scale = (1.0 + 0.15 * math.sin(u * math.pi * 6.0), 1.0 + 0.15 * math.sin(u * math.pi * 6.0), 1.0)
        rune_ring.keyframe_insert(data_path="scale", frame=frame)

        for emb, ang, rad, bz in embers:
            emb.location = (
                math.cos(ang + u * 2.4) * rad,
                0.62 + math.sin(ang + u * 2.4) * rad,
                bz + ((u * 2.2) % 1.4),
            )
            emb.keyframe_insert(data_path="location", frame=frame)

        # Cinema Camera framing: follows walk -> pushes in on pull -> widens hero orbit so full raised blade fits in 16:9
        cam_tgt.location = (hx * 0.42, 0.55, 1.80 + 0.85 * _smoothstep(max(0.0, (u - 0.56) / 0.44)))
        cam_tgt.keyframe_insert(data_path="location", frame=frame)

        cam_ang = math.radians(-28.0 + 52.0 * _smoothstep(u))
        cam_dist = 8.2 - 2.1 * _smoothstep(min(1.0, u / 0.68)) + 1.5 * _smoothstep(max(0.0, (u - 0.68) / 0.32))
        shake = math.sin(idx * 2.3) * 0.045 if (0.54 <= u <= 0.66) else 0.0
        cam.location = (math.sin(cam_ang) * cam_dist + shake, 0.55 - math.cos(cam_ang) * cam_dist, 2.35 - 0.15 * _smoothstep(u) + shake)
        cam.keyframe_insert(data_path="location", frame=frame)
        cam_d.lens = 35.0 + 11.0 * _smoothstep(min(1.0, max(0.0, (u - 0.30) / 0.36))) - 10.0 * _smoothstep(max(0.0, (u - 0.68) / 0.32))
        cam_d.keyframe_insert(data_path="lens", frame=frame)

    _setup_compositor_glow(scene)
    Path(scene.render.filepath).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(animation=True)

    for tag, fr in (("walk", int(total_frames * 0.16)), ("pull", int(total_frames * 0.55)), ("lift", int(total_frames * 0.88))):
        sp = job.get(f"still_{tag}")
        if sp:
            if hasattr(scene.render.image_settings, "media_type"):
                scene.render.image_settings.media_type = "IMAGE"
            scene.render.image_settings.file_format = "PNG"
            scene.render.use_file_extension = True
            scene.frame_set(max(1, fr))
            scene.render.filepath = str(sp)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    run_job(Path(_parse_args().job))
