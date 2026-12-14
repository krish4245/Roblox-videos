"""Shared Blender 5.x Eevee utilities, vibrant material/sky helpers, and RTX 3050 optimizations."""

from __future__ import annotations

import math
from typing import Any, Sequence

import bpy


def clear_scene() -> None:
    """Reset the current Blender scene to an empty state safely."""
    bpy.ops.wm.read_factory_settings(use_empty=True)


def boost_vibrance(color: Sequence[float], boost: float = 1.16) -> tuple[float, float, float]:
    """Increase color saturation slightly around luminance while keeping neutrals clean."""
    r, g, b = float(color[0]), float(color[1]), float(color[2])
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    nr = max(0.0, min(1.0, luma + (r - luma) * boost))
    ng = max(0.0, min(1.0, luma + (g - luma) * boost))
    nb = max(0.0, min(1.0, luma + (b - luma) * boost))
    return (nr, ng, nb)


def _to_linear_rgba(color: Sequence[float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    return (
        pow(max(0.0, float(color[0])), 2.2),
        pow(max(0.0, float(color[1])), 2.2),
        pow(max(0.0, float(color[2])), 2.2),
        max(0.0, min(1.0, float(alpha))),
    )


def make_material(
    name: str,
    color: Sequence[float],
    roughness: float = 0.42,
    metallic: float = 0.0,
    emission_strength: float = 0.0,
    alpha: float = 1.0,
    vibrant_boost: float = 1.12,
    fresnel_rim_color: Sequence[float] | None = None,
    fresnel_rim_strength: float = 0.0,
    force_unique: bool = False,
) -> bpy.types.Material:
    """Create or reuse a vibrant Principled BSDF material with optional alpha & Fresnel rim."""
    if not force_unique:
        existing = bpy.data.materials.get(name)
        if existing is not None:
            return existing

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")

    boosted = boost_vibrance(color, boost=vibrant_boost) if vibrant_boost != 1.0 else tuple(color[:3])
    rgba = _to_linear_rgba(boosted, alpha=1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = max(0.0, min(1.0, float(alpha)))

    if alpha < 0.999:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if hasattr(mat, "blend_method"):
            try:
                mat.blend_method = "BLEND"
            except Exception:
                pass

    # Stylized eerie/hero rim highlight using Layer Weight -> Emission
    if fresnel_rim_color is not None and fresnel_rim_strength > 0.0:
        lw = nodes.new(type="ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        ramp = nodes.new(type="ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.42
        ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.88
        rim_lin = _to_linear_rgba(fresnel_rim_color, alpha=1.0)
        ramp.color_ramp.elements[1].color = rim_lin

        if "Emission Color" in bsdf.inputs:
            links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = fresnel_rim_strength
        links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

    return mat


def make_box(
    name: str,
    size: Sequence[float],
    location: Sequence[float],
    material: bpy.types.Material | None = None,
    bevel_width: float = 0.02,
    parent: bpy.types.Object | None = None,
    rotation: Sequence[float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Create a scaled cube with optional subtle Roblox-style bevel."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel_width > 0.0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 2
    if material is not None:
        obj.data.materials.append(material)
    if parent is not None:
        obj.parent = parent
    return obj


def make_cylinder(
    name: str,
    radius: float,
    depth: float,
    location: Sequence[float],
    material: bpy.types.Material | None = None,
    vertices: int = 16,
    parent: bpy.types.Object | None = None,
    rotation: Sequence[float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    """Create a lightweight cylinder primitive."""
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=depth,
        location=location,
        rotation=rotation,
    )
    obj = bpy.context.active_object
    obj.name = name
    if material is not None:
        obj.data.materials.append(material)
    if parent is not None:
        obj.parent = parent
    return obj


def make_text_sign(
    name: str,
    text: str,
    location: Sequence[float],
    rotation: Sequence[float],
    scale: float,
    material: bpy.types.Material,
    parent: bpy.types.Object | None = None,
) -> bpy.types.Object:
    """Create crisp 3D text for rule signs and custom story props."""
    bpy.ops.object.text_add(location=location, rotation=rotation)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.body = text
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.extrude = 0.02
    obj.scale = (scale, scale, scale)
    obj.data.materials.append(material)
    if parent is not None:
        obj.parent = parent
    return obj


def configure_eevee_render(
    width: int,
    height: int,
    fps: int,
    samples: int = 16,
    render_mode: str = "still",
    output_path: str = "",
) -> bpy.types.Scene:
    """Configure Blender 5.x Eevee with vibrant Standard color grading for RTX 3050."""
    scene = bpy.context.scene
    available_engines = {
        e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items
    }
    if "BLENDER_EEVEE" in available_engines:
        scene.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in available_engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    # Vibrant Standard transform + subtle S-curve contrast punch (never washed-out gray)
    if hasattr(scene, "view_settings"):
        try:
            scene.view_settings.view_transform = "Standard"
            scene.view_settings.look = "None"
            scene.view_settings.exposure = 0.04
            scene.view_settings.gamma = 0.96
            scene.view_settings.use_curve_mapping = True
            cm = scene.view_settings.curve_mapping
            curve = cm.curves[3]  # Combined RGB master curve
            if len(curve.points) >= 2:
                curve.points[0].location = (0.0, 0.0)
                curve.points[-1].location = (1.0, 1.0)
                if len(curve.points) == 2:
                    curve.points.new(0.24, 0.20)
                    curve.points.new(0.76, 0.82)
                cm.update()
        except Exception:
            pass

    eevee = getattr(scene, "eevee", None)
    if eevee is not None:
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = samples
        if hasattr(eevee, "use_shadows"):
            eevee.use_shadows = True
        if hasattr(eevee, "use_raytracing"):
            eevee.use_raytracing = False

    if render_mode == "video":
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
        scene.render.ffmpeg.ffmpeg_preset = "REALTIME"
        scene.render.use_file_extension = False
    else:
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        scene.render.use_file_extension = True

    if output_path:
        scene.render.filepath = output_path
    return scene


def setup_lighting(
    preset_name: str = "sunny_day",
    frame_start: int = 1,
    frame_end: int = 1,
    horror_flicker: bool = False,
    cut_to_black: bool = False,
) -> dict[str, Any]:
    """Create vibrant sky-gradient world + 3-point lighting with optional horror flicker."""
    # (sun_energy, sun_col, sky_horizon, sky_zenith, world_strength, fill_energy, fill_col, rim_energy, rim_col)
    presets: dict[str, tuple[Any, ...]] = {
        "sunny_day": (
            2.9,
            (1.0, 0.96, 0.88),
            (0.56, 0.86, 1.0),
            (0.14, 0.50, 0.98),
            1.0,
            105.0,
            (0.86, 0.94, 1.0),
            195.0,
            (1.0, 0.94, 0.80),
        ),
        "tense_dusk": (
            2.6,
            (1.0, 0.56, 0.28),
            (0.95, 0.34, 0.26),
            (0.18, 0.10, 0.42),
            0.95,
            165.0,
            (0.88, 0.80, 1.0),
            260.0,
            (1.0, 0.42, 0.30),
        ),
        "dark_secret": (
            1.45,
            (0.52, 0.72, 1.0),
            (0.24, 0.10, 0.38),
            (0.04, 0.05, 0.16),
            0.85,
            245.0,
            (0.80, 0.88, 1.0),
            280.0,
            (0.55, 0.36, 1.0),
        ),
        "warm_interior": (
            2.2,
            (1.0, 0.88, 0.68),
            (0.62, 0.42, 0.26),
            (0.28, 0.22, 0.34),
            0.90,
            165.0,
            (1.0, 0.92, 0.82),
            210.0,
            (1.0, 0.86, 0.62),
        ),
        "triumphant_dawn": (
            4.0,
            (1.0, 0.90, 0.66),
            (1.0, 0.74, 0.38),
            (0.22, 0.54, 0.98),
            1.20,
            160.0,
            (1.0, 0.95, 0.88),
            250.0,
            (1.0, 0.86, 0.50),
        ),
    }
    (
        sun_energy,
        sun_color,
        horizon_col,
        zenith_col,
        world_strength,
        fill_energy,
        fill_col,
        rim_energy,
        rim_col,
    ) = presets.get(preset_name, presets["sunny_day"])

    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("StudioWorld")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs[1].default_value = world_strength

    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = _to_linear_rgba(horizon_col)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = _to_linear_rgba(zenith_col)

    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Sun key light
    sun_data = bpy.data.lights.new(name="KeySun", type="SUN")
    sun_data.energy = sun_energy
    sun_data.color = sun_color
    sun_obj = bpy.data.objects.new(name="KeySun", object_data=sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(46), math.radians(16), math.radians(32))

    # Front/side fill light (keeps faces super readable in dark horror scenes)
    fill_data = bpy.data.lights.new(name="FillLight", type="AREA")
    fill_data.energy = fill_energy
    fill_data.size = 6.5
    fill_data.color = fill_col
    fill_obj = bpy.data.objects.new(name="FillLight", object_data=fill_data)
    scene.collection.objects.link(fill_obj)
    fill_obj.location = (-2.4, -6.0, 3.6)
    fill_obj.rotation_euler = (math.radians(64), 0.0, math.radians(-18))

    # Colored rim light for crisp 3D silhouette pop
    rim_data = bpy.data.lights.new(name="RimLight", type="AREA")
    rim_data.energy = rim_energy
    rim_data.size = 4.5
    rim_data.color = rim_col
    rim_obj = bpy.data.objects.new(name="RimLight", object_data=rim_data)
    scene.collection.objects.link(rim_obj)
    rim_obj.location = (3.5, 5.0, 4.2)
    rim_obj.rotation_euler = (math.radians(-58), 0.0, math.radians(155))

    # Horror flickering light animation across frames
    if horror_flicker and frame_end > frame_start:
        total = frame_end - frame_start + 1
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            u = i / max(1, total - 1)
            # Sudden brief voltage dips at ~30% and ~72% of the shot
            is_dip = (0.26 <= u <= 0.34) or (0.68 <= u <= 0.78)
            mult = 0.28 if (is_dip and i % 2 == 0) else (0.62 if is_dip else 1.0)
            fill_data.energy = fill_energy * mult
            sun_data.energy = sun_energy * (0.45 if is_dip and i % 2 == 0 else 1.0)
            fill_data.keyframe_insert(data_path="energy", frame=f)
            sun_data.keyframe_insert(data_path="energy", frame=f)

    # True cinematic CUT TO BLACK on the final frames (after midpoint preview still)
    if cut_to_black and frame_end > frame_start:
        total = frame_end - frame_start + 1
        cut_idx = max(1, int(total * 0.78))
        for i, f in enumerate(range(frame_start, frame_end + 1)):
            mult = 0.0 if i >= cut_idx else 1.0
            sun_data.energy = sun_energy * mult
            fill_data.energy = fill_energy * mult
            rim_data.energy = rim_energy * mult
            bg.inputs[1].default_value = world_strength * mult
            sun_data.keyframe_insert(data_path="energy", frame=f)
            fill_data.keyframe_insert(data_path="energy", frame=f)
            rim_data.keyframe_insert(data_path="energy", frame=f)
            bg.inputs[1].keyframe_insert(data_path="default_value", frame=f)

    return {"sun": sun_data, "fill": fill_data, "rim": rim_data, "world_bg": bg}
