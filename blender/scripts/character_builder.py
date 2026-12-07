"""Roblox-style R6 character builder with true shoulder/hip XZY pivots and 4x4 face swaps."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import bpy

from common_utils import make_box, make_cylinder, make_material


# Mirrors core/character_engine/face_sheet.py 4x4 grid
FACE_CELL_MAP: dict[str, tuple[int, int]] = {
    "smiling": (0, 0),
    "happy": (1, 0),
    "talk_mid": (2, 0),
    "talk_wide": (3, 0),
    "surprised": (0, 1),
    "scared": (1, 1),
    "angry": (2, 1),
    "suspicious": (3, 1),
    "sad": (0, 2),
    "crying": (1, 2),
    "confused": (2, 2),
    "blink": (3, 2),
    "happy_talk": (0, 3),
    "angry_talk": (1, 3),
    "scared_talk": (2, 3),
    "sad_talk": (3, 3),
}


def _build_hair(
    head_obj: bpy.types.Object,
    style: str,
    hair_mat: bpy.types.Material,
    char_id: str,
) -> None:
    if style == "bald":
        return
    if style == "spiky":
        make_box(f"{char_id}_HairCap", (0.76, 0.76, 0.20), (0, 0, 0.36), hair_mat, 0.04, head_obj)
        for idx, offset in enumerate((-0.22, 0.0, 0.22)):
            make_box(
                f"{char_id}_Spike_{idx}",
                (0.18, 0.24, 0.26),
                (offset, 0.05, 0.50),
                hair_mat,
                0.02,
                head_obj,
                rotation=(math.radians(-18), math.radians(offset * 35), 0),
            )
    elif style == "ponytail":
        make_box(f"{char_id}_HairCap", (0.76, 0.76, 0.22), (0, 0.02, 0.35), hair_mat, 0.05, head_obj)
        make_box(f"{char_id}_SideL", (0.12, 0.72, 0.44), (-0.36, 0.02, 0.14), hair_mat, 0.03, head_obj)
        make_box(f"{char_id}_SideR", (0.12, 0.72, 0.44), (0.36, 0.02, 0.14), hair_mat, 0.03, head_obj)
        make_box(
            f"{char_id}_Ponytail",
            (0.24, 0.24, 0.62),
            (0.0, 0.44, 0.08),
            hair_mat,
            0.05,
            head_obj,
            rotation=(math.radians(24), 0, 0),
        )
    elif style == "slick":
        make_box(f"{char_id}_HairSlick", (0.75, 0.76, 0.18), (0, 0.03, 0.35), hair_mat, 0.05, head_obj)
        make_box(f"{char_id}_HairBack", (0.74, 0.18, 0.42), (0, 0.32, 0.12), hair_mat, 0.04, head_obj)
    elif style == "curly":
        for ix, ox in enumerate((-0.24, 0.0, 0.24)):
            for iy, oy in enumerate((-0.18, 0.12)):
                make_box(
                    f"{char_id}_Curl_{ix}_{iy}",
                    (0.32, 0.32, 0.28),
                    (ox, oy, 0.38),
                    hair_mat,
                    0.09,
                    head_obj,
                )
    else:
        make_box(f"{char_id}_HairBobTop", (0.78, 0.78, 0.22), (0, 0.02, 0.35), hair_mat, 0.05, head_obj)
        make_box(f"{char_id}_HairBobBack", (0.78, 0.20, 0.56), (0, 0.32, 0.04), hair_mat, 0.04, head_obj)


def _build_clothing_pattern(
    torso_obj: bpy.types.Object,
    pattern: str,
    accent_mat: bpy.types.Material,
    char_id: str,
) -> None:
    if pattern == "striped":
        for idx, z_off in enumerate((-0.26, 0.0, 0.26)):
            make_box(
                f"{char_id}_Stripe_{idx}",
                (1.03, 0.53, 0.12),
                (0.0, 0.0, z_off),
                accent_mat,
                0.01,
                torso_obj,
            )
    elif pattern == "checkered":
        for ix, x_off in enumerate((-0.24, 0.24)):
            for iz, z_off in enumerate((-0.22, 0.22)):
                if (ix + iz) % 2 == 0:
                    make_box(
                        f"{char_id}_Check_{ix}_{iz}",
                        (0.46, 0.53, 0.42),
                        (x_off, 0.0, z_off),
                        accent_mat,
                        0.01,
                        torso_obj,
                    )
    elif pattern == "star_badge":
        make_box(f"{char_id}_Badge", (0.28, 0.06, 0.28), (-0.22, -0.27, 0.18), accent_mat, 0.02, torso_obj)
    elif pattern == "suit":
        make_box(f"{char_id}_Tie", (0.14, 0.06, 0.65), (0.0, -0.27, 0.02), accent_mat, 0.01, torso_obj)
        make_box(f"{char_id}_CollarL", (0.22, 0.06, 0.18), (-0.18, -0.27, 0.38), accent_mat, 0.01, torso_obj)
        make_box(f"{char_id}_CollarR", (0.22, 0.06, 0.18), (0.18, -0.27, 0.38), accent_mat, 0.01, torso_obj)


def _build_accessories(
    head_obj: bpy.types.Object,
    torso_obj: bpy.types.Object,
    arm_r_mesh: bpy.types.Object,
    accessories: list[str],
    char_id: str,
) -> None:
    dark_mat = make_material(f"{char_id}_AccDark", (0.12, 0.12, 0.16), roughness=0.35)
    gold_mat = make_material(f"{char_id}_AccGold", (0.95, 0.78, 0.20), roughness=0.25, metallic=0.5)
    pack_mat = make_material(f"{char_id}_Backpack", (0.85, 0.32, 0.14), roughness=0.5)
    band_mat = make_material(f"{char_id}_Headband", (0.95, 0.25, 0.45), roughness=0.4)
    glow_cyan = make_material(f"{char_id}_CounterGlow", (0.12, 0.92, 0.72), emission_strength=2.8)
    glow_red = make_material(f"{char_id}_CounterRed", (0.98, 0.18, 0.22), emission_strength=2.8)

    for acc in accessories:
        if acc == "backpack":
            make_box(f"{char_id}_Backpack", (0.72, 0.34, 0.84), (0.0, 0.42, -0.02), pack_mat, 0.04, torso_obj)
        elif acc == "top_hat":
            make_cylinder(f"{char_id}_HatBrim", 0.56, 0.06, (0.0, 0.0, 0.46), dark_mat, parent=head_obj)
            make_cylinder(f"{char_id}_HatCrown", 0.38, 0.48, (0.0, 0.0, 0.72), dark_mat, parent=head_obj)
            make_cylinder(f"{char_id}_HatBand", 0.39, 0.08, (0.0, 0.0, 0.54), gold_mat, parent=head_obj)
        elif acc == "headband":
            make_box(f"{char_id}_Headband", (0.78, 0.78, 0.10), (0.0, 0.0, 0.25), band_mat, 0.02, head_obj)
        elif acc == "cap":
            make_box(f"{char_id}_CapTop", (0.76, 0.76, 0.18), (0.0, 0.0, 0.38), band_mat, 0.03, head_obj)
            make_box(f"{char_id}_CapVisor", (0.72, 0.36, 0.06), (0.0, -0.45, 0.28), band_mat, 0.02, head_obj)
        elif acc in ("wrist_counter", "wrist_counter_red"):
            mat = glow_red if acc == "wrist_counter_red" else glow_cyan
            make_box(f"{char_id}_WristBand", (0.44, 0.48, 0.16), (0.0, 0.0, -0.34), dark_mat, 0.01, arm_r_mesh)
            make_box(f"{char_id}_WristScreen", (0.28, 0.08, 0.12), (0.0, -0.23, -0.34), mat, 0.005, arm_r_mesh)
        elif acc == "monster_horns":
            horn_mat = make_material(f"{char_id}_HornMat", (0.06, 0.05, 0.08), roughness=0.35)
            hs = max(1.0, float(head_obj.dimensions.x / 0.72) if hasattr(head_obj, "dimensions") else 1.12)
            make_box(
                f"{char_id}_HornL",
                (0.16, 0.16, 0.48),
                (-0.26 * hs, 0.0, 0.50 * hs),
                horn_mat,
                0.02,
                head_obj,
                rotation=(math.radians(14), math.radians(-22), 0),
            )
            make_box(
                f"{char_id}_HornR",
                (0.16, 0.16, 0.48),
                (0.26 * hs, 0.0, 0.50 * hs),
                horn_mat,
                0.02,
                head_obj,
                rotation=(math.radians(14), math.radians(22), 0),
            )
            eye_glow = make_material(f"{char_id}_MonsterEyeGlow", (1.0, 0.06, 0.10), emission_strength=6.0)
            y_front = -0.375 * hs
            make_box(f"{char_id}_MonEyeL", (0.18, 0.06, 0.13), (-0.17 * hs, y_front, 0.06 * hs), eye_glow, 0.01, head_obj)
            make_box(f"{char_id}_MonEyeR", (0.18, 0.06, 0.13), (0.17 * hs, y_front, 0.06 * hs), eye_glow, 0.01, head_obj)
            make_box(f"{char_id}_MonGrin", (0.38, 0.06, 0.10), (0.0, y_front, -0.16 * hs), eye_glow, 0.01, head_obj)
            make_box(f"{char_id}_SpikeL", (0.28, 0.34, 0.26), (-0.65, 0.0, 0.56), horn_mat, 0.02, torso_obj)
            make_box(f"{char_id}_SpikeR", (0.28, 0.34, 0.26), (0.65, 0.0, 0.56), horn_mat, 0.02, torso_obj)


def _create_face_atlas_material(char_id: str, face_sheet_path: str) -> tuple[bpy.types.Material, bpy.types.Node]:
    """Build shader node tree for 4x4 UV-offset cartoon face swapping."""
    mat = bpy.data.materials.new(name=f"{char_id}_FaceAtlasMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.42

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(face_sheet_path, check_existing=True)
    tex.extension = "CLIP"

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.name = "FaceMapping"
    mapping.inputs["Scale"].default_value = (0.25, 0.25, 1.0)
    mapping.inputs["Location"].default_value = (0.0, 0.75, 0.0)

    coord = nt.nodes.new("ShaderNodeTexCoord")

    nt.links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, mapping


def resolve_face_cell(expression: str, mouth_open: float, is_blink: bool = False) -> str:
    """Choose the exact 4x4 face atlas cell preserving emotion eyes/brows while talking."""
    if is_blink:
        return "blink"
    if mouth_open >= 0.46:
        if expression in ("happy", "smiling"):
            return "happy_talk"
        if expression == "angry":
            return "angry_talk"
        if expression in ("scared", "surprised"):
            return "scared_talk"
        if expression in ("sad", "crying"):
            return "sad_talk"
        return "talk_wide"
    if mouth_open >= 0.24:
        if expression in ("happy", "smiling"):
            return "happy_talk"
        if expression == "angry":
            return "angry_talk"
        if expression in ("scared", "surprised"):
            return "scared_talk"
        if expression in ("sad", "crying"):
            return "sad_talk"
        return "talk_mid"
    return expression if expression in FACE_CELL_MAP else "smiling"


def apply_expression(
    rig_refs: dict[str, Any],
    expression: str,
    mouth_open: float = 0.0,
    is_blink: bool = False,
    frame: int | None = None,
) -> None:
    """Switch the 4x4 cartoon face cell (or fallback mesh parts) and optionally keyframe it."""
    mapping = rig_refs.get("face_mapping")
    if mapping is not None:
        cell_name = resolve_face_cell(expression, mouth_open, is_blink=is_blink)
        col, row = FACE_CELL_MAP.get(cell_name, (0, 0))
        mapping.inputs["Location"].default_value = (col * 0.25, (3 - row) * 0.25, 0.0)
        if frame is not None:
            mapping.inputs["Location"].keyframe_insert(data_path="default_value", frame=frame)
        return

    mouth = rig_refs.get("mouth")
    if mouth is not None:
        mouth.scale = (1.1, 1.0, max(0.6, 0.6 + mouth_open * 2.5))
        if frame is not None:
            mouth.keyframe_insert(data_path="scale", frame=frame)


def _build_shadow_eyes(
    head_obj: bpy.types.Object,
    char_id: str,
    head_s: float,
    eye_color: tuple[float, float, float] = (0.86, 0.94, 1.0),
    show_smile: bool = False,
) -> None:
    glow = make_material(f"{char_id}_ShadowEyeGlow", eye_color, emission_strength=4.2, force_unique=True)
    y_front = -0.372 * head_s
    make_box(f"{char_id}_ShEyeL", (0.16 * head_s, 0.05, 0.11 * head_s), (-0.16 * head_s, y_front, 0.05 * head_s), glow, 0.01, head_obj)
    make_box(f"{char_id}_ShEyeR", (0.16 * head_s, 0.05, 0.11 * head_s), (0.16 * head_s, y_front, 0.05 * head_s), glow, 0.01, head_obj)
    if show_smile:
        make_box(f"{char_id}_ShSmile", (0.30 * head_s, 0.05, 0.07 * head_s), (0.0, y_front, -0.16 * head_s), glow, 0.01, head_obj)


def build_roblox_character(
    profile: dict[str, Any],
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    yaw_deg: float = 0.0,
    body_state: str = "normal",
) -> dict[str, Any]:
    """Build an authentic R6 Roblox rig with true shoulder/hip XZY pivots, 4x4 face decal, and transformation states."""
    cid = profile["character_id"]
    props = profile.get("proportions", {})
    h_scale = float(props.get("height_scale", 1.0))
    torso_w = float(props.get("torso_width", 1.0))
    limb_t = float(props.get("limb_thickness", 1.0))
    head_s = float(props.get("head_scale", 1.0))

    is_shadow_entity = body_state == "shadow_entity" or ("shadow" in cid and body_state != "shadow_human")
    is_transforming = body_state in ("transparent_feet", "no_hands", "turning_black")

    if is_shadow_entity:
        rim_col = (0.58, 0.28, 1.0)
        shadow_mat = make_material(
            f"{cid}_ShadowBody",
            (0.02, 0.02, 0.04),
            roughness=0.35,
            vibrant_boost=1.0,
            fresnel_rim_color=rim_col,
            fresnel_rim_strength=1.55,
            force_unique=True,
        )
        skin_mat = hair_mat = shirt_mat = accent_mat = pants_mat = leg_mat = hand_mat = shadow_mat
    else:
        if body_state == "shadow_human":
            skin_col = [0.95, 0.78, 0.62]
            hair_col = [0.14, 0.09, 0.05]
            shirt_col = [0.14, 0.78, 0.96]
            accent_col = [1.0, 0.42, 0.14]
            pants_col = [0.14, 0.18, 0.30]
            shirt_pat = "star_badge"
        else:
            hair_cfg = profile.get("hair", {})
            cloth = profile.get("clothing", {})
            skin_col = profile.get("skin_tone", [0.95, 0.78, 0.62])
            hair_col = hair_cfg.get("color", [0.16, 0.10, 0.06])
            shirt_col = cloth.get("shirt_color", [0.16, 0.48, 0.94])
            accent_col = cloth.get("accent_color", [0.98, 0.82, 0.16])
            pants_col = cloth.get("pants_color", [0.14, 0.18, 0.30])
            shirt_pat = cloth.get("shirt_pattern", "solid")

        skin_mat = make_material(f"{cid}_Skin", skin_col, roughness=0.42, vibrant_boost=1.0, force_unique=is_transforming or body_state == "shadow_human")
        hair_mat = make_material(f"{cid}_Hair", hair_col, roughness=0.50, force_unique=is_transforming or body_state == "shadow_human")
        shirt_mat = make_material(f"{cid}_Shirt", shirt_col, roughness=0.42, force_unique=is_transforming or body_state == "shadow_human")
        accent_mat = make_material(f"{cid}_Accent", accent_col, roughness=0.36, force_unique=is_transforming or body_state == "shadow_human")
        pants_mat = make_material(f"{cid}_Pants", pants_col, roughness=0.52, force_unique=is_transforming or body_state == "shadow_human")
        leg_mat = (
            make_material(f"{cid}_LegTrans", (0.45, 0.82, 0.96), roughness=0.25, alpha=0.82, force_unique=True)
            if body_state == "transparent_feet"
            else pants_mat
        )
        hand_mat = (
            make_material(f"{cid}_HandFade", skin_col, roughness=0.35, alpha=0.75, force_unique=True)
            if body_state == "no_hands"
            else skin_mat
        )

    hair_cfg = profile.get("hair", {})
    cloth = profile.get("clothing", {})
    if body_state != "shadow_human":
        shirt_pat = cloth.get("shirt_pattern", "solid")

    root = bpy.data.objects.new(f"Char_{cid}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    # Hip pivot at Z = 0.95 (exact R6 hip height)
    torso_pivot = bpy.data.objects.new(f"{cid}_TorsoPivot", None)
    bpy.context.scene.collection.objects.link(torso_pivot)
    torso_pivot.parent = root
    torso_pivot.location = (0.0, 0.0, 0.95)

    torso = make_box(f"{cid}_Torso", (0.98 * torso_w, 0.50, 1.00), (0.0, 0.0, 0.50), shirt_mat, 0.04, torso_pivot)
    if not is_shadow_entity:
        _build_clothing_pattern(torso, shirt_pat, accent_mat, cid)

    # Hip-pivoted legs (XZY order)
    leg_l_piv = bpy.data.objects.new(f"{cid}_LegLPivot", None)
    bpy.context.scene.collection.objects.link(leg_l_piv)
    leg_l_piv.parent = root
    leg_l_piv.location = (-0.25 * torso_w, 0.0, 0.95)
    leg_l_piv.rotation_mode = "XZY"
    make_box(f"{cid}_LegL", (0.44 * limb_t, 0.46 * limb_t, 0.95), (0.0, 0.0, -0.475), leg_mat, 0.03, leg_l_piv)

    leg_r_piv = bpy.data.objects.new(f"{cid}_LegRPivot", None)
    bpy.context.scene.collection.objects.link(leg_r_piv)
    leg_r_piv.parent = root
    leg_r_piv.location = (0.25 * torso_w, 0.0, 0.95)
    leg_r_piv.rotation_mode = "XZY"
    make_box(f"{cid}_LegR", (0.44 * limb_t, 0.46 * limb_t, 0.95), (0.0, 0.0, -0.475), leg_mat, 0.03, leg_r_piv)

    # True R6 shoulder pivots at inner upper edge (XZY order)
    arm_l_piv = bpy.data.objects.new(f"{cid}_ArmLPivot", None)
    bpy.context.scene.collection.objects.link(arm_l_piv)
    arm_l_piv.parent = torso_pivot
    arm_l_piv.location = (-0.50 * torso_w, 0.0, 0.78)
    arm_l_piv.rotation_mode = "XZY"
    arm_l_mesh = make_box(f"{cid}_ArmL", (0.38 * limb_t, 0.42 * limb_t, 0.95), (-0.22 * limb_t, 0.0, -0.26), shirt_mat, 0.03, arm_l_piv)
    hand_l = make_box(f"{cid}_HandL", (0.34 * limb_t, 0.36 * limb_t, 0.24), (0.0, 0.0, -0.52), hand_mat, 0.03, arm_l_mesh)

    arm_r_piv = bpy.data.objects.new(f"{cid}_ArmRPivot", None)
    bpy.context.scene.collection.objects.link(arm_r_piv)
    arm_r_piv.parent = torso_pivot
    arm_r_piv.location = (0.50 * torso_w, 0.0, 0.78)
    arm_r_piv.rotation_mode = "XZY"
    arm_r_mesh = make_box(f"{cid}_ArmR", (0.38 * limb_t, 0.42 * limb_t, 0.95), (0.22 * limb_t, 0.0, -0.26), shirt_mat, 0.03, arm_r_piv)
    hand_r = make_box(f"{cid}_HandR", (0.34 * limb_t, 0.36 * limb_t, 0.24), (0.0, 0.0, -0.52), hand_mat, 0.03, arm_r_mesh)

    # Neck-pivoted rounded Roblox Classic Head
    head = make_box(f"{cid}_Head", (0.72 * head_s, 0.72 * head_s, 0.70 * head_s), (0.0, 0.0, 1.37), skin_mat, 0.14, torso_pivot)
    for mod in head.modifiers:
        if mod.type == "BEVEL":
            mod.segments = 4

    face_sheet = profile.get("face_sheet_path")
    if body_state == "shadow_human" and face_sheet:
        alex_face = Path(face_sheet).parent / "alex_faces.png"
        if alex_face.is_file():
            face_sheet = str(alex_face)
    face_mapping = None
    mouth_fallback = None
    if is_shadow_entity:
        _build_shadow_eyes(
            head,
            cid,
            head_s,
            eye_color=(0.94, 0.96, 1.0),
            show_smile=profile.get("default_expression") in ("smiling", "happy"),
        )
    elif face_sheet and Path(face_sheet).is_file() and "monster_horns" not in list(profile.get("accessories", [])):
        face_mat, face_mapping = _create_face_atlas_material(cid, str(face_sheet))
        bpy.ops.mesh.primitive_plane_add(
            size=0.58 * head_s,
            location=(0.0, -0.363 * head_s, 0.0),
            rotation=(math.radians(90), 0.0, 0.0),
        )
        face_plane = bpy.context.active_object
        face_plane.name = f"{cid}_FaceDecal"
        face_plane.data.materials.append(face_mat)
        face_plane.parent = head
    else:
        mouth_mat = make_material(f"{cid}_Mouth", (0.72, 0.22, 0.24), roughness=0.4)
        mouth_fallback = make_box(f"{cid}_Mouth", (0.24, 0.05, 0.08), (0.0, -0.36, -0.15), mouth_mat, 0.01, head)

    _build_hair(head, hair_cfg.get("style", "spiky"), hair_mat, cid)
    if not is_shadow_entity:
        _build_accessories(head, torso, arm_r_mesh, list(profile.get("accessories", [])), cid)

    root.scale = (h_scale, h_scale, h_scale)
    refs: dict[str, Any] = {
        "root": root,
        "torso": torso_pivot,
        "head": head,
        "arm_l": arm_l_piv,
        "arm_r": arm_r_piv,
        "leg_l": leg_l_piv,
        "leg_r": leg_r_piv,
        "hand_l": hand_l,
        "hand_r": hand_r,
        "face_mapping": face_mapping,
        "mouth": mouth_fallback,
        "body_state": body_state,
        "leg_mat": leg_mat,
        "hand_mat": hand_mat,
        "darken_mats": [skin_mat, hair_mat, shirt_mat, accent_mat, pants_mat] if body_state == "turning_black" else [],
    }
    apply_expression(refs, profile.get("default_expression", "smiling"), mouth_open=0.0)
    return refs
