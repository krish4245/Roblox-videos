"""Headless Blender 5.3 16:9 atmospheric short-movie / explainer 3D scene renderer (<= 4 GB VRAM safe)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bpy


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--job", required=True)
    return p.parse_args(argv)


def _rgba(col: tuple[float, float, float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    return (pow(max(0.0, col[0]), 2.2), pow(max(0.0, col[1]), 2.2), pow(max(0.0, col[2]), 2.2), alpha)


def _mat(name: str, col: tuple[float, float, float], rough: float = 0.35, metal: float = 0.0, emit: float = 0.0) -> bpy.types.Material:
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


def _box(name: str, size: tuple[float, float, float], loc: tuple[float, float, float], mat: bpy.types.Material, bevel: float = 0.04) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    obj.data.materials.append(mat)
    return obj


def _setup_compositor_glow(scene: bpy.types.Scene) -> None:
    """Enable subtle AgX-safe Bloom Glare if compositor API is supported cleanly."""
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
            glare.threshold = 1.15
            glare.size = 6
            links.new(rl.outputs["Image"], glare.inputs["Image"])
            links.new(glare.outputs["Image"], comp.inputs["Image"])
    except Exception:
        pass


def run_job(job_path: Path) -> None:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)

    scene = bpy.context.scene
    avail = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = int(job.get("width", 1280))
    scene.render.resolution_y = int(job.get("height", 720))
    scene.render.resolution_percentage = 100
    scene.render.fps = int(job.get("fps", 24))
    scene.frame_start = 1
    scene.frame_end = max(2, int(job.get("frame_count", 48)))

    if hasattr(scene, "view_settings"):
        try:
            scene.view_settings.view_transform = "AgX"
            scene.view_settings.look = "AgX - Medium High Contrast"
        except Exception:
            scene.view_settings.view_transform = "Standard"

    eevee = getattr(scene, "eevee", None)
    if eevee:
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = int(job.get("eevee_samples", 8))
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

    # Atmospheric gradient world
    if scene.world is None:
        scene.world = bpy.data.worlds.new("CinemaWorld")
    scene.world.use_nodes = True
    wnt = scene.world.node_tree
    wnt.nodes.clear()
    out_w = wnt.nodes.new("ShaderNodeOutputWorld")
    bg_w = wnt.nodes.new("ShaderNodeBackground")
    bg_w.inputs[0].default_value = _rgba((0.03, 0.04, 0.09))
    bg_w.inputs[1].default_value = 0.85
    wnt.links.new(bg_w.outputs["Background"], out_w.inputs["Surface"])

    # 16:9 Architectural / Sci-Fi Monolith or Corridor Set
    preset = job.get("scene_preset", "architect_monolith")
    floor_m = _mat("FloorDark", (0.06, 0.07, 0.11), rough=0.18, metal=0.45)
    pillar_m = _mat("PillarSlate", (0.14, 0.16, 0.24), rough=0.35, metal=0.25)
    accent_m = _mat(
        "NeonTrim",
        (0.48, 0.24, 0.98) if preset == "architect_monolith" else (0.14, 0.82, 0.94),
        emit=3.4,
    )
    amber_m = _mat("WarmRim", (0.98, 0.62, 0.16), emit=2.6)

    _box("CinemaFloor", (44.0, 44.0, 0.3), (0.0, 0.0, -0.15), floor_m, 0.0)
    if preset == "architect_monolith":
        hero = _box("HeroMonolith", (2.2, 1.2, 6.2), (0.0, 1.5, 3.1), pillar_m, 0.05)
        _box("MonolithGlowCore", (0.28, 1.26, 5.4), (0.0, 1.5, 3.1), accent_m, 0.02)
        for idx, px in enumerate((-5.2, -3.0, 3.0, 5.2)):
            _box(f"Col_{idx}", (0.8, 0.8, 7.0), (px, 4.5 + (idx % 2) * 1.8, 3.5), pillar_m, 0.04)
            _box(f"ColStrip_{idx}", (0.12, 0.84, 6.2), (px, 4.5 + (idx % 2) * 1.8, 3.5), amber_m if idx % 2 else accent_m, 0.01)
    else:
        hero = _box("CorridorBeacon", (1.6, 1.6, 3.8), (0.0, 2.0, 1.9), accent_m, 0.08)
        for z_idx in range(6):
            y_pos = -4.0 + z_idx * 3.2
            _box(f"ArchL_{z_idx}", (0.45, 0.45, 6.0), (-4.2, y_pos, 3.0), pillar_m, 0.02)
            _box(f"ArchR_{z_idx}", (0.45, 0.45, 6.0), (4.2, y_pos, 3.0), pillar_m, 0.02)
            _box(f"ArchTop_{z_idx}", (9.0, 0.45, 0.45), (0.0, y_pos, 6.0), accent_m if z_idx % 2 == 0 else pillar_m, 0.02)

    # Floating geometric orbs animated smoothly across frames
    orbs = []
    for i in range(4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.32, location=(-2.4 + i * 1.6, 0.6 + (i % 2) * 1.4, 2.2))
        orb = bpy.context.active_object
        orb.name = f"FloatOrb_{i}"
        orb.data.materials.append(amber_m if i % 2 else accent_m)
        orbs.append((orb, orb.location.copy(), i))

    # 3-Point Cinematic Lights
    key = bpy.data.lights.new("KeyArea", type="AREA")
    key.energy = 380.0
    key.size = 5.0
    key.color = (0.95, 0.96, 1.0)
    ko = bpy.data.objects.new("KeyArea", key)
    scene.collection.objects.link(ko)
    ko.location = (-4.5, -6.5, 6.0)
    ko.rotation_euler = (math.radians(58), 0.0, math.radians(-30))

    rim = bpy.data.lights.new("RimArea", type="AREA")
    rim.energy = 420.0
    rim.size = 4.0
    rim.color = (0.45, 0.72, 1.0)
    ro = bpy.data.objects.new("RimArea", rim)
    scene.collection.objects.link(ro)
    ro.location = (5.0, 6.0, 5.2)
    ro.rotation_euler = (math.radians(-62), 0.0, math.radians(145))

    # 16:9 Cinema Camera (50mm dialogue/drama or 28mm wide)
    tgt = bpy.data.objects.new("CamTarget", None)
    scene.collection.objects.link(tgt)
    tgt.location = (0.0, 1.6, 2.4)

    cam_d = bpy.data.cameras.new("CinemaCam")
    cam_d.lens = 34.0
    cam_d.dof.use_dof = False
    cam = bpy.data.objects.new("CinemaCam", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    trk = cam.constraints.new("TRACK_TO")
    trk.target = tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"

    move = job.get("camera_move", "orbit_right")
    total = max(1, scene.frame_end - scene.frame_start)
    for i, f in enumerate(range(scene.frame_start, scene.frame_end + 1)):
        u = i / total
        smooth_u = u * u * (3.0 - 2.0 * u)
        if move == "orbit_right":
            ang = math.radians(-16.0 + 32.0 * smooth_u)
            r = 10.5
            cam.location = (math.sin(ang) * r, 1.6 - math.cos(ang) * r, 3.0 + 0.4 * smooth_u)
        else:
            cam.location = (-0.6 * (1.0 - smooth_u), -11.5 + 3.8 * smooth_u, 2.6 + 0.3 * smooth_u)
        cam.keyframe_insert(data_path="location", frame=f)

        hero.rotation_euler = (0.0, 0.0, math.radians(14.0 * smooth_u))
        hero.keyframe_insert(data_path="rotation_euler", frame=f)

        for orb, base_l, idx in orbs:
            orb.location = (base_l.x, base_l.y, base_l.z + math.sin(u * math.pi * 2.0 + idx) * 0.45)
            orb.keyframe_insert(data_path="location", frame=f)

    _setup_compositor_glow(scene)
    Path(scene.render.filepath).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(animation=True)

    still_path = job.get("still_preview_path")
    if still_path:
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.use_file_extension = True
        scene.frame_set(max(1, scene.frame_end // 2))
        scene.render.filepath = str(still_path)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    run_job(_parse_args().job if False else Path(_parse_args().job))
