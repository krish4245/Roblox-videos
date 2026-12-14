"""Build upgraded 16:9 Dance Battle Arena: reactive LED floor, volumetric spotlights, LED wall, cast & lighting.

Features:
- Procedural reflective tiled stage floor with animated per-round LED grid color (Cyan R1 -> Magenta R2 -> Gold R3)
- Overhead truss with visible translucent spotlight beam cones that track entrances & solo spotlights
- Pitch-dark blackout -> solo spotlight reveals -> face-off lighting -> full stadium drops
- Backstage LED equalizer wall + DJ w/ shades + 3 judges w/ scorecards + 16 spectators
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARENA_DIR = PROJECT_ROOT / "05_ARENA"
sys.path.insert(0, str(PROJECT_ROOT / "03_CHARACTERS"))

from build_mm_characters import _attach_to_bone, _create_box, _create_face_plane, build_mm_armature, make_face_material, make_material


def _cylinder(
    name: str,
    radius: float,
    depth: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
    vertices: int = 32,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def _torus(
    name: str,
    major_r: float,
    minor_r: float,
    loc: tuple[float, float, float],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, major_radius=major_r, minor_radius=minor_r, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def make_reactive_led_floor_material() -> bpy.types.Material:
    """Create procedural metallic tile floor with animatable neon grid lines (`Floor_Color_Mix`)."""
    mat = bpy.data.materials.new("Arena_Reactive_LED_Floor")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = 0.55

    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.6, 1.6, 1.0)

    brick = nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 4.0
    brick.inputs["Mortar Size"].default_value = 0.035
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Color1"].default_value = (0.035, 0.04, 0.055, 1.0)
    brick.inputs["Color2"].default_value = (0.055, 0.06, 0.085, 1.0)
    brick.inputs["Mortar"].default_value = (1.0, 1.0, 1.0, 1.0)

    # Roughness variation (tiles reflective, mortar rougher)
    rough_ramp = nodes.new("ShaderNodeValToRGB")
    rough_ramp.color_ramp.elements[0].position = 0.2
    rough_ramp.color_ramp.elements[0].color = (0.14, 0.14, 0.14, 1.0)
    rough_ramp.color_ramp.elements[1].position = 0.8
    rough_ramp.color_ramp.elements[1].color = (0.45, 0.45, 0.45, 1.0)

    # Animatable floor emission color + strength
    led_col = nodes.new("ShaderNodeRGB")
    led_col.name = "Floor_LED_Color"
    led_col.outputs["Color"].default_value = (0.05, 0.85, 1.0, 1.0)

    em_strength = nodes.new("ShaderNodeValue")
    em_strength.name = "Floor_LED_Strength"
    em_strength.outputs["Value"].default_value = 3.2

    # Fac from Brick output: mortar is near 0 or 1 depending on Mortar color, use Fac!
    # In ShaderNodeTexBrick, Fac = 1.0 inside Mortar, 0.0 inside Bricks
    mul_fac = nodes.new("ShaderNodeMath")
    mul_fac.operation = "MULTIPLY"

    links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(brick.outputs["Fac"], rough_ramp.inputs["Fac"])
    links.new(rough_ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(led_col.outputs["Color"], bsdf.inputs["Emission Color"])
    links.new(brick.outputs["Fac"], mul_fac.inputs[0])
    links.new(em_strength.outputs["Value"], mul_fac.inputs[1])
    links.new(mul_fac.outputs["Value"], bsdf.inputs["Emission Strength"])
    return mat


def make_beam_cone_material(name: str, rgb: tuple[float, float, float]) -> bpy.types.Material:
    """Silky-smooth blended spotlight beam cone (zero Eevee dither noise)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    mix_sh = nodes.new("ShaderNodeMixShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*rgb, 1.0)
    emit.inputs["Strength"].default_value = 1.6

    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    inv = nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0

    fade = nodes.new("ShaderNodeMath")
    fade.name = "Beam_Alpha"
    fade.operation = "MULTIPLY"
    fade.inputs[1].default_value = 0.06

    links.new(lw.outputs["Facing"], inv.inputs[1])
    links.new(inv.outputs["Value"], fade.inputs[0])
    links.new(fade.outputs["Value"], mix_sh.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
    links.new(emit.outputs["Emission"], mix_sh.inputs[2])
    links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return mat


def build_props_blend(out_blend: Path) -> None:
    """Build upgraded arena props: reactive LED deck, stepped perimeter, DJ booth, judges desk, LED wall."""
    bpy.ops.wm.read_factory_settings(use_empty=True)

    dark_metal = make_material("Arena_DarkMetal", (0.04, 0.045, 0.06), roughness=0.32, metallic=0.8)
    bleacher_mat = make_material("Arena_Bleacher", (0.08, 0.09, 0.12), roughness=0.55)
    cyan_neon = make_material("Neon_Cyan", (0.08, 0.88, 1.0), roughness=0.2, emission=4.5)
    coral_neon = make_material("Neon_Coral", (1.0, 0.20, 0.42), roughness=0.2, emission=4.5)
    gold_neon = make_material("Neon_Gold", (1.0, 0.78, 0.16), roughness=0.25, emission=3.8)
    deck_glow = make_material("DJ_DeckGlow", (0.20, 0.92, 0.90), roughness=0.2, emission=3.2)
    truss_mat = make_material("Arena_Truss", (0.14, 0.16, 0.20), roughness=0.38, metallic=0.85)
    led_floor_mat = make_reactive_led_floor_material()

    # 1. Outer arena floor + stepped main octagonal LED dance floor (top surface Z=0.0)
    _create_box("Outer_Arena_Floor", (40.0, 34.0, 0.20), (0.0, 0.0, -0.45), dark_metal, bevel=0.0)
    _cylinder("Stage_Base_Step", 5.2, 0.20, (0.0, 0.0, -0.25), dark_metal, vertices=8)
    _cylinder("Battle_Stage_Deck", 4.75, 0.16, (0.0, 0.0, -0.08), led_floor_mat, vertices=8)
    _torus("Stage_Outer_Ring", 4.78, 0.055, (0.0, 0.0, 0.01), gold_neon)
    _torus("Stage_Step_Ring", 5.22, 0.04, (0.0, 0.0, -0.15), cyan_neon)
    _torus("Stage_Center_Ring", 1.95, 0.035, (0.0, 0.0, 0.008), gold_neon)
    _torus("Huss_Corner_Ring", 0.98, 0.035, (-1.65, 0.0, 0.01), cyan_neon)
    _torus("Patrick_Corner_Ring", 0.98, 0.035, (1.65, 0.0, 0.01), coral_neon)

    # 2. Elevated DJ Booth upstage center + Backstage Giant LED Equalizer Wall
    _create_box("DJ_Riser", (4.0, 2.0, 0.45), (0.0, 5.4, 0.0), dark_metal, bevel=0.03)
    _create_box("DJ_Booth_Desk", (2.8, 0.95, 1.05), (0.0, 4.9, 0.75), dark_metal, bevel=0.03)
    _create_box("DJ_Booth_NeonBar", (2.6, 0.06, 0.18), (0.0, 4.41, 0.92), cyan_neon, bevel=0.01)
    _cylinder("DJ_Turntable_L", 0.34, 0.06, (-0.55, 4.9, 1.30), deck_glow, vertices=24)
    _cylinder("DJ_Turntable_R", 0.34, 0.06, (0.55, 4.9, 1.30), deck_glow, vertices=24)
    for sx in (-2.45, 2.45):
        _create_box(f"Speaker_Sub_{sx:+.0f}", (1.0, 0.9, 1.3), (sx, 5.1, 0.65), dark_metal, bevel=0.03)
        _create_box(f"Speaker_Top_{sx:+.0f}", (0.85, 0.75, 0.9), (sx, 5.1, 1.75), dark_metal, bevel=0.03)
        _torus(f"Speaker_Cone_{sx:+.0f}", 0.28, 0.03, (sx, 4.64, 0.70), coral_neon if sx > 0 else cyan_neon)

    # Backstage LED Frame & Animated Equalizer Bars (y = 6.5)
    _create_box("Back_LED_Frame", (9.6, 0.20, 4.2), (0.0, 6.65, 2.6), dark_metal, bevel=0.03)
    for i in range(13):
        bx = -4.2 + i * 0.70
        h = 1.1 + (i % 4) * 0.45
        mat = cyan_neon if i < 5 else (coral_neon if i > 7 else gold_neon)
        _create_box(f"LED_EQ_Bar_{i:02d}", (0.36, 0.10, h), (bx, 6.50, 1.8 + h * 0.35), mat, bevel=0.01)

    # 3. Judges' Desk angled on stage-left
    _create_box("Judges_Platform", (1.8, 3.6, 0.28), (-5.2, 2.3, -0.08), dark_metal, bevel=0.02)
    _create_box("Judges_Desk_Main", (0.75, 3.2, 0.95), (-4.6, 2.3, 0.54), dark_metal, bevel=0.03)
    _create_box("Judges_Desk_Trim", (0.06, 3.0, 0.14), (-4.21, 2.3, 0.76), gold_neon, bevel=0.01)

    # 4. Tiered Bleachers
    for side, sx in (("L", -7.2), ("R", 7.2)):
        for tier in range(3):
            _create_box(
                f"Bleacher_{side}_{tier}",
                (1.1, 7.6, 0.42),
                (sx + (1.0 if sx > 0 else -1.0) * tier * 1.05, 0.8, -0.04 + tier * 0.42),
                bleacher_mat,
                bevel=0.02,
            )

    # 5. Overhead Lighting Truss
    for tx, ty in ((-5.4, -4.4), (5.4, -4.4), (-5.4, 4.8), (5.4, 4.8)):
        _create_box(f"Truss_Pillar_{tx:+.0f}_{ty:+.0f}", (0.28, 0.28, 6.4), (tx, ty, 2.95), truss_mat, bevel=0.01)
    _create_box("Truss_Beam_Front", (11.1, 0.28, 0.28), (0.0, -4.4, 6.15), truss_mat, bevel=0.01)
    _create_box("Truss_Beam_Back", (11.1, 0.28, 0.28), (0.0, 4.8, 6.15), truss_mat, bevel=0.01)
    _create_box("Truss_Beam_L", (0.28, 9.4, 0.28), (-5.4, 0.2, 6.15), truss_mat, bevel=0.01)
    _create_box("Truss_Beam_R", (0.28, 9.4, 0.28), (5.4, 0.2, 6.15), truss_mat, bevel=0.01)
    _torus("Truss_Halo", 3.2, 0.09, (0.0, 0.2, 5.95), gold_neon)

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))
    print(f"SAVED_PROPS -> {out_blend}")


def _spawn_cast_at_origin_then_place(
    tag: str,
    loc: tuple[float, float, float],
    rot_z_deg: float,
    shirt_col: tuple[float, float, float],
    action: bpy.types.Action,
    frame_offset: int,
    extra_card: bool = False,
    face_mat: bpy.types.Material | None = None,
    is_dj: bool = False,
) -> bpy.types.Object:
    arm = build_mm_armature(f"{tag}_Rig", is_rabbit=False)
    skin = make_material(f"{tag}_Skin", (0.88, 0.72, 0.56), roughness=0.5)
    shirt = make_material(f"{tag}_Shirt", shirt_col, roughness=0.52)
    pants = make_material(f"{tag}_Pants", (0.16, 0.18, 0.24), roughness=0.6)

    parts = [
        (_create_box(f"{tag}_Pelvis", (0.60, 0.35, 0.22), (0, 0, 0.88), pants, 0.015), "hips"),
        (_create_box(f"{tag}_Waist", (0.62, 0.36, 0.24), (0, 0, 1.07), shirt, 0.015), "spine_lower"),
        (_create_box(f"{tag}_Chest", (0.66, 0.38, 0.28), (0, 0, 1.31), shirt, 0.015), "spine_upper"),
        (_create_box(f"{tag}_Head", (0.46, 0.44, 0.44), (0, 0, 1.74), skin, 0.04), "head"),
    ]
    if face_mat is not None:
        parts.append((_create_face_plane(f"{tag}_Face", 0.38, 0.38, (0, -0.224, 1.74), face_mat), "head"))
    if is_dj:
        shades_mat = make_material(f"{tag}_Shades", (0.04, 0.04, 0.06), roughness=0.15, metallic=0.8)
        hp_mat = make_material(f"{tag}_Headphones", (0.08, 0.88, 1.0), roughness=0.25, emission=1.8)
        parts.extend([
            (_create_box(f"{tag}_Visor", (0.42, 0.06, 0.11), (0, -0.23, 1.80), shades_mat, 0.01), "head"),
            (_create_box(f"{tag}_HpBand", (0.52, 0.10, 0.08), (0, 0.0, 1.98), hp_mat, 0.02), "head"),
            (_create_box(f"{tag}_HpCupL", (0.08, 0.18, 0.20), (0.26, 0.0, 1.76), hp_mat, 0.02), "head"),
            (_create_box(f"{tag}_HpCupR", (0.08, 0.18, 0.20), (-0.26, 0.0, 1.76), hp_mat, 0.02), "head"),
        ])
    for side, sx in (("L", 1.0), ("R", -1.0)):
        parts.extend([
            (_create_box(f"{tag}_UA_{side}", (0.28, 0.22, 0.22), (sx * 0.56, 0, 1.38), shirt, 0.015), f"upper_arm.{side}"),
            (_create_box(f"{tag}_LA_{side}", (0.26, 0.20, 0.20), (sx * 0.85, 0, 1.38), skin, 0.015), f"lower_arm.{side}"),
            (_create_box(f"{tag}_Thigh_{side}", (0.28, 0.30, 0.35), (sx * 0.20, 0, 0.61), pants, 0.015), f"thigh.{side}"),
            (_create_box(f"{tag}_Shin_{side}", (0.26, 0.28, 0.35), (sx * 0.20, 0, 0.24), pants, 0.015), f"shin.{side}"),
        ])
    if extra_card:
        card_mat = make_material(f"{tag}_Card", (0.10, 0.90, 1.0), roughness=0.2, emission=3.0)
        parts.append((_create_box(f"{tag}_ScoreCard", (0.36, 0.04, 0.46), (-1.12, -0.08, 1.48), card_mat, 0.01), "hand.R"))

    for obj, bone_name in parts:
        _attach_to_bone(obj, arm, bone_name)

    arm.location = Vector(loc)
    arm.rotation_euler = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ")
    arm.animation_data_create()
    track = arm.animation_data.nla_tracks.new()
    strip = track.strips.new(action.name, 1 - frame_offset, action)
    strip.repeat = 200.0
    return arm


def _spawn_spotlight_with_cone(
    name: str,
    spot_loc: tuple[float, float, float],
    target_loc: tuple[float, float, float],
    rgb: tuple[float, float, float],
) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Material]:
    """Create a physical spotlight + visible translucent beam cone aimed at a TrackTo target."""
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=target_loc)
    target = bpy.context.active_object
    target.name = f"{name}_Target"

    bpy.ops.object.light_add(type="SPOT", location=spot_loc)
    spot = bpy.context.active_object
    spot.name = name
    spot.data.color = rgb
    spot.data.spot_size = math.radians(36)
    spot.data.spot_blend = 0.35
    spot.data.energy = 0.0
    cns = spot.constraints.new("TRACK_TO")
    cns.target = target
    cns.track_axis = "TRACK_NEGATIVE_Z"
    cns.up_axis = "UP_Y"

    # Translucent cone hanging from spot_loc down toward target
    beam_mat = make_beam_cone_material(f"{name}_BeamMat", rgb)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=1.45, radius2=0.14, depth=5.6, location=(0.0, 0.0, -2.8))
    cone = bpy.context.active_object
    cone.name = f"{name}_Beam"
    cone.data.materials.append(beam_mat)
    # Parent cone to spot so it always points along the exact spotlight axis!
    cone.parent = spot
    cone.location = Vector((0.0, 0.0, -2.8))
    return spot, target, cone, beam_mat


def build_arena_and_lighting(props_blend: Path, arena_blend: Path, lighting_blend: Path) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(props_blend))

    cast_lib = PROJECT_ROOT / "04_ANIMATIONS" / "crowd" / "arena_cast_actions.blend"
    with bpy.data.libraries.load(str(cast_lib), link=False) as (data_from, data_to):
        data_to.actions = [a for a in data_from.actions if a in ("Crowd_Cheer_Wave", "DJ_Turntable_Groove", "Judge_React_Score")]

    act_crowd = bpy.data.actions["Crowd_Cheer_Wave"]
    act_dj = bpy.data.actions["DJ_Turntable_Groove"]
    act_judge = bpy.data.actions["Judge_React_Score"]
    for a in (act_crowd, act_dj, act_judge):
        a.use_fake_user = True

    face_img = bpy.data.images.load(str(PROJECT_ROOT / "03_CHARACTERS" / "huss" / "huss_faces.png"))
    cast_face_happy = make_face_material("Cast_Face_Happy", face_img, (0.88, 0.72, 0.56))
    cast_face_happy.node_tree.nodes["FaceMapping"].inputs["Location"].default_value = (0.25, 0.75, 0.0)
    cast_face_cool = make_face_material("Cast_Face_Cool", face_img, (0.88, 0.72, 0.56))
    cast_face_cool.node_tree.nodes["FaceMapping"].inputs["Location"].default_value = (0.75, 0.75, 0.0)

    _spawn_cast_at_origin_then_place("DJ", (0.0, 5.55, 0.22), 0.0, (0.55, 0.12, 0.85), act_dj, 0, face_mat=cast_face_cool, is_dj=True)

    judge_colors = [(0.92, 0.65, 0.12), (0.20, 0.72, 0.90), (0.85, 0.25, 0.45)]
    for j_idx, jy in enumerate((1.3, 2.3, 3.3)):
        _spawn_cast_at_origin_then_place(
            f"Judge_{j_idx+1}", (-5.25, jy, 0.25), 90.0, judge_colors[j_idx], act_judge, j_idx * 7,
            extra_card=True, face_mat=cast_face_cool,
        )

    rng = random.Random(42)
    palette = [
        (0.15, 0.75, 0.95), (0.95, 0.30, 0.45), (0.95, 0.75, 0.15),
        (0.30, 0.85, 0.45), (0.65, 0.35, 0.95), (0.95, 0.50, 0.18),
    ]
    c_idx = 1
    for side, sx, yaw in (("L", -7.2, 72.0), ("R", 7.2, -72.0)):
        for tier in range(2):
            for row_i in range(4):
                cy = -2.0 + row_i * 1.8 + (0.45 if tier == 1 else 0.0)
                cx = sx + (1.05 if sx > 0 else -1.05) * tier
                cz = 0.16 + tier * 0.42
                _spawn_cast_at_origin_then_place(
                    f"Crowd_{c_idx:02d}", (cx, cy, cz), yaw + rng.uniform(-12.0, 12.0),
                    palette[(c_idx - 1) % len(palette)], act_crowd, (c_idx * 5) % 36, face_mat=cast_face_happy,
                )
                c_idx += 1

    arena_blend.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(arena_blend))
    print(f"SAVED_ARENA -> {arena_blend}")

    # Build lighting.blend with blackout -> spotlight walkouts -> face-off -> reactive round floor shifts
    scene = bpy.context.scene
    avail = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in avail else "BLENDER_EEVEE_NEXT"
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("Arena_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.008, 0.010, 0.020, 1.0)
        bg.inputs["Strength"].default_value = 0.45

    scene.use_nodes = True
    nt = getattr(scene, "node_tree", None)
    if nt:
        rl = next((n for n in nt.nodes if n.type == "R_LAYERS"), None)
        comp = next((n for n in nt.nodes if n.type == "COMPOSITE"), None)
        if rl and comp:
            glare = nt.nodes.new("CompositorNodeGlare")
            glare.glare_type = "FOG_GLOW"
            glare.quality = "MEDIUM"
            glare.threshold = 1.05
            glare.size = 7
            nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
            nt.links.new(glare.outputs["Image"], comp.inputs["Image"])

    bpy.ops.object.light_add(type="AREA", location=(0.0, -5.8, 5.6))
    front_fill = bpy.context.active_object
    front_fill.name = "Light_Front_Fill"
    front_fill.data.size = 6.5
    front_fill.rotation_euler = (math.radians(48), 0.0, 0.0)

    bpy.ops.object.light_add(type="AREA", location=(0.0, 5.5, 4.8))
    back_rim = bpy.context.active_object
    back_rim.name = "Light_Back_Rim"
    back_rim.data.color = (0.75, 0.85, 1.0)
    back_rim.data.size = 5.0
    back_rim.rotation_euler = (math.radians(-48), 0.0, math.radians(180))

    huss_spot, huss_tgt, _, huss_beam_mat = _spawn_spotlight_with_cone(
        "Light_Huss_Cyan", (-2.6, -2.4, 5.9), (-3.8, 2.2, 0.9), (0.12, 0.90, 1.0)
    )
    pat_spot, pat_tgt, _, pat_beam_mat = _spawn_spotlight_with_cone(
        "Light_Patrick_Coral", (2.6, -2.4, 5.9), (3.8, 2.2, 0.9), (1.0, 0.25, 0.45)
    )

    floor_mat = bpy.data.materials["Arena_Reactive_LED_Floor"]
    floor_col_node = floor_mat.node_tree.nodes["Floor_LED_Color"].outputs["Color"]
    floor_str_node = floor_mat.node_tree.nodes["Floor_LED_Strength"].outputs["Value"]
    huss_beam_alpha = huss_beam_mat.node_tree.nodes["Beam_Alpha"].inputs[1]
    pat_beam_alpha = pat_beam_mat.node_tree.nodes["Beam_Alpha"].inputs[1]
    neon_mats = [bpy.data.materials[n].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"] for n in ("Neon_Cyan", "Neon_Coral", "Neon_Gold", "DJ_DeckGlow")]

    def set_state(
        f: int,
        fill_e: float,
        rim_e: float,
        h_e: float,
        h_alpha: float,
        h_tgt_xyz: tuple[float, float, float],
        p_e: float,
        p_alpha: float,
        p_tgt_xyz: tuple[float, float, float],
        floor_rgba: tuple[float, float, float, float],
        floor_str: float,
        neon_str: float = 4.2,
    ) -> None:
        front_fill.data.energy = fill_e
        front_fill.data.keyframe_insert("energy", frame=f)
        back_rim.data.energy = rim_e
        back_rim.data.keyframe_insert("energy", frame=f)

        huss_spot.data.energy = h_e
        huss_spot.data.keyframe_insert("energy", frame=f)
        huss_beam_alpha.default_value = h_alpha
        huss_beam_alpha.keyframe_insert("default_value", frame=f)
        huss_tgt.location = Vector(h_tgt_xyz)
        huss_tgt.keyframe_insert("location", frame=f)

        pat_spot.data.energy = p_e
        pat_spot.data.keyframe_insert("energy", frame=f)
        pat_beam_alpha.default_value = p_alpha
        pat_beam_alpha.keyframe_insert("default_value", frame=f)
        pat_tgt.location = Vector(p_tgt_xyz)
        pat_tgt.keyframe_insert("location", frame=f)

        floor_col_node.default_value = floor_rgba
        floor_col_node.keyframe_insert("default_value", frame=f)
        floor_str_node.default_value = floor_str
        floor_str_node.keyframe_insert("default_value", frame=f)
        for n_inp in neon_mats:
            n_inp.default_value = neon_str
            n_inp.keyframe_insert("default_value", frame=f)

    # 0:00 - 0:02.5 (f1..75): TRUE ARENA BLACKOUT (almost dark)
    set_state(1, 8, 12, 0, 0.0, (-3.8, 2.2, 0.9), 0, 0.0, (3.8, 2.2, 0.9), (0.05, 0.85, 1.0, 1.0), 0.04, neon_str=0.05)
    set_state(75, 8, 12, 0, 0.0, (-3.8, 2.2, 0.9), 0, 0.0, (3.8, 2.2, 0.9), (0.05, 0.85, 1.0, 1.0), 0.04, neon_str=0.05)

    # 0:02.7 - 0:08.5 (f82..255): CYAN SPOTLIGHT SNAPS ON HUSS -> follows him onto stage!
    set_state(82, 20, 35, 4800, 0.08, (-3.8, 2.2, 0.9), 0, 0.0, (3.8, 2.2, 0.9), (0.05, 0.85, 1.0, 1.0), 0.25, neon_str=0.35)
    set_state(255, 20, 35, 4800, 0.08, (-1.65, 0.0, 0.9), 0, 0.0, (3.8, 2.2, 0.9), (0.05, 0.85, 1.0, 1.0), 0.35, neon_str=0.45)

    # 0:08.8 - 0:14.5 (f265..435): CORAL SPOTLIGHT SNAPS ON PATRICK -> follows him onto stage!
    set_state(265, 20, 35, 1800, 0.03, (-1.65, 0.0, 0.9), 4800, 0.08, (3.8, 2.2, 0.9), (1.0, 0.25, 0.45, 1.0), 0.35, neon_str=0.45)
    set_state(435, 20, 35, 1800, 0.03, (-1.65, 0.0, 0.9), 4800, 0.08, (1.65, 0.0, 0.9), (1.0, 0.25, 0.45, 1.0), 0.45, neon_str=0.55)

    # 0:14.7 - 0:20 (f442..599): FACE-OFF! Both beams lock center stage, Gold VS Floor!
    set_state(442, 420, 450, 3600, 0.06, (-0.95, 0.0, 1.0), 3600, 0.06, (0.95, 0.0, 1.0), (1.0, 0.80, 0.20, 1.0), 2.5, neon_str=3.0)
    set_state(590, 420, 450, 3600, 0.06, (-0.95, 0.0, 1.0), 3600, 0.06, (0.95, 0.0, 1.0), (1.0, 0.80, 0.20, 1.0), 2.5, neon_str=3.0)

    # 0:20 - 0:21.5 (f601..645): LIGHTS OFF BLACKOUT -> SOLO CYAN SPOTLIGHT ON HUSS -> FULL FLOOR EXPLOSION AT f650!
    set_state(601, 20, 40, 4800, 0.08, (0.0, 0.0, 1.0), 0, 0.0, (2.8, 1.3, 1.0), (0.05, 0.88, 1.0, 1.0), 0.25, neon_str=0.30)
    set_state(650, 1050, 950, 3800, 0.0, (0.0, 0.0, 1.0), 250, 0.0, (2.8, 1.3, 1.0), (0.05, 0.88, 1.0, 1.0), 4.2, neon_str=4.5)
    set_state(1640, 1050, 950, 3800, 0.0, (0.0, 0.0, 1.0), 250, 0.0, (2.8, 1.3, 1.0), (0.05, 0.88, 1.0, 1.0), 4.2, neon_str=4.5)

    # 0:55 - 1:05 (f1651..1945): REACTION A (Full bright arena)
    set_state(1655, 1150, 950, 3200, 0.0, (0.0, 0.0, 1.0), 500, 0.0, (2.8, 1.3, 1.0), (0.15, 0.90, 1.0, 1.0), 3.6, neon_str=4.0)

    # 1:05 - 1:06.5 (f1951..1995): LIGHTS OFF BLACKOUT -> SOLO CORAL SPOTLIGHT ON PATRICK -> MAGENTA FLOOR EXPLOSION!
    set_state(1951, 20, 40, 0, 0.0, (-2.8, 1.3, 1.0), 4800, 0.08, (0.0, 0.0, 1.0), (1.0, 0.18, 0.48, 1.0), 0.25, neon_str=0.30)
    set_state(2000, 1050, 950, 250, 0.0, (-2.8, 1.3, 1.0), 3800, 0.0, (0.0, 0.0, 1.0), (1.0, 0.18, 0.48, 1.0), 4.2, neon_str=4.5)
    set_state(2990, 1050, 950, 250, 0.0, (-2.8, 1.3, 1.0), 3800, 0.0, (0.0, 0.0, 1.0), (1.0, 0.18, 0.48, 1.0), 4.2, neon_str=4.5)

    # 1:40 - 1:50 (f3001..3295): REACTION B
    set_state(3005, 1150, 950, 500, 0.0, (-2.8, 1.3, 1.0), 3200, 0.0, (0.0, 0.0, 1.0), (1.0, 0.25, 0.55, 1.0), 3.6, neon_str=4.0)

    # 1:50 - 2:35 (f3301..4645): ROUND 3 SHOWDOWN (Gold/Electric floor + twin duel spots!)
    set_state(3301, 1050, 1000, 3200, 0.0, (-1.25, 0.0, 1.0), 3200, 0.0, (1.25, 0.0, 1.0), (1.0, 0.72, 0.12, 1.0), 4.5, neon_str=4.5)
    set_state(4640, 1050, 1000, 3200, 0.0, (-1.25, 0.0, 1.0), 3200, 0.0, (1.25, 0.0, 1.0), (1.0, 0.72, 0.12, 1.0), 4.5, neon_str=4.5)

    # 2:35 - 2:50 (f4651..5095): JUDGES DECISION (Dark dramatic tension!)
    set_state(4655, 180, 150, 900, 0.0, (-1.45, 0.0, 1.1), 900, 0.0, (1.45, 0.0, 1.1), (0.85, 0.45, 0.10, 1.0), 1.0, neon_str=1.5)
    set_state(5095, 180, 150, 900, 0.0, (-1.45, 0.0, 1.1), 900, 0.0, (1.45, 0.0, 1.1), (0.85, 0.45, 0.10, 1.0), 1.0, neon_str=1.5)

    # 2:50 - 3:00 (f5101..5400): HUSS WINNER EXPLOSION!
    set_state(5101, 1300, 1100, 5200, 0.0, (0.0, -0.3, 1.1), 200, 0.0, (1.85, 0.45, 1.0), (0.05, 0.92, 1.0, 1.0), 5.5, neon_str=5.2)

    bpy.ops.wm.save_as_mainfile(filepath=str(lighting_blend))
    print(f"SAVED_LIGHTING -> {lighting_blend}")


def main() -> None:
    props_blend = ARENA_DIR / "props.blend"
    arena_blend = ARENA_DIR / "arena.blend"
    lighting_blend = ARENA_DIR / "lighting.blend"
    build_props_blend(props_blend)
    build_arena_and_lighting(props_blend, arena_blend, lighting_blend)


if __name__ == "__main__":
    main()
