"""Render Roblox Alex holding a pointer stick on a transparent RGBA canvas for the bottom-left of the 16:9 explainer."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import bpy
from mathutils import Vector

PROJ_DIR = Path(__file__).resolve().parent
LONGFORM_ROOT = PROJ_DIR.parents[1]
WORKSPACE_ROOT = LONGFORM_ROOT.parent
ROBLOX_SCRIPTS = WORKSPACE_ROOT / "Roblox-Story-Studio" / "blender" / "scripts"
ROBLOX_ASSETS = WORKSPACE_ROOT / "Roblox-Story-Studio" / "assets"

if str(ROBLOX_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(ROBLOX_SCRIPTS))

from character_builder import apply_expression, build_roblox_character  # noqa: E402
from common_utils import clear_scene, make_cylinder, make_material  # noqa: E402


def _setup_transparent_studio(scene: bpy.types.Scene, width: int, height: int, fps: int, samples: int) -> None:
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.compression = 15

    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "use_shadows"):
            scene.eevee.use_shadows = True

    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.15

    # Clean 3-point studio lighting so Alex pops against the dark explainer canvas
    def add_area(name: str, loc: tuple[float, float, float], rot_deg: tuple[float, float, float], energy: float, size: float, col: tuple[float, float, float]) -> None:
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        obj = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    # Warm-neutral front-left key, soft cyan board bounce fill from right, crisp rim
    add_area("KeyLight", (-2.2, -3.8, 3.0), (62.0, 0.0, -28.0), 210.0, 3.6, (1.0, 0.96, 0.92))
    add_area("BoardBounceFill", (3.2, -3.0, 2.2), (66.0, 0.0, 42.0), 175.0, 3.8, (0.76, 0.90, 1.0))
    add_area("HeroRim", (-1.4, 2.8, 3.3), (122.0, 0.0, -155.0), 230.0, 2.4, (0.45, 0.88, 1.0))


def _attach_pointer_stick(rig: dict[str, Any]) -> bpy.types.Object:
    """Attach a sleek wooden presenter stick with a glowing cyan tip to Alex's right hand."""
    hand_r = rig["hand_r"]
    wood_mat = make_material("PointerWood", (0.58, 0.36, 0.18), roughness=0.40, vibrant_boost=1.08)
    grip_mat = make_material("PointerGrip", (0.12, 0.14, 0.18), roughness=0.50)
    tip_mat = make_material("PointerGlowTip", (0.20, 0.94, 1.0), roughness=0.18, emission_strength=4.2)

    stick_piv = bpy.data.objects.new("Alex_PointerStickPivot", None)
    bpy.context.scene.collection.objects.link(stick_piv)
    stick_piv.parent = hand_r
    stick_piv.location = (0.04, -0.08, -0.05)
    # Local +Z rotated +132 deg around X points outward (-Y) & upward (-Z in arm-raised space)
    stick_piv.rotation_euler = (math.radians(132.0), math.radians(-10.0), math.radians(12.0))

    # Grip + main tapered shaft + glowing tip
    make_cylinder("StickGrip", 0.045, 0.28, (0.0, 0.0, 0.04), grip_mat, parent=stick_piv)
    make_cylinder("StickShaft", 0.028, 1.45, (0.0, 0.0, 0.80), wood_mat, parent=stick_piv)
    make_cylinder("StickGlowTip", 0.038, 0.15, (0.0, 0.0, 1.54), tip_mat, parent=stick_piv)
    return stick_piv


def _pose_alex_frame(
    rig: dict[str, Any],
    frame: int,
    fps: int,
    gesture: str,
    local_u: float,
    expression: str,
    mouth_open: float,
) -> None:
    t = frame / float(fps)
    # Subtle breathing & presenter weight shift
    breath = math.sin(t * 2.4)
    sway = math.sin(t * 1.15)
    rig["root"].location = (0.0, 0.0, 0.015 * breath)
    # Slight 3/4 turn toward the explainer board on the right
    base_yaw = -16.0 if gesture != "outro_nod" else -10.0
    rig["root"].rotation_euler = (0.0, 0.0, math.radians(base_yaw + 2.2 * sway))

    rig["torso"].rotation_euler = (math.radians(2.0 * breath), 0.0, math.radians(1.5 * sway))

    # Left arm relaxed with light natural conversational bounce
    talk_bounce = mouth_open * 6.0
    rig["arm_l"].rotation_euler = (
        math.radians(-10.0 - talk_bounce * 0.6 + 3.0 * math.sin(t * 2.0)),
        math.radians(-6.0),
        math.radians(-4.0),
    )

    # Right arm + stick purposeful gestures ("less animation, clean animation")
    if gesture == "point_up_title":
        arm_x = -86.0 + 4.0 * math.sin(t * 3.1) - talk_bounce * 0.4
        arm_z = 26.0 + 4.0 * math.sin(t * 1.9)
    elif gesture == "point_diagram":
        arm_x = -68.0 + 6.0 * math.sin(t * 2.6) - talk_bounce * 0.5
        arm_z = 32.0 + 5.0 * math.sin(t * 1.5)
    elif gesture == "explain_sweep":
        sweep = math.sin(local_u * math.pi * 2.0)
        arm_x = -72.0 + 8.0 * sweep - talk_bounce * 0.4
        arm_z = 28.0 + 10.0 * math.cos(local_u * math.pi * 2.0)
    elif gesture == "point_emphasis":
        tap = max(0.0, math.sin(t * 4.2))
        arm_x = -78.0 - 9.0 * tap
        arm_z = 26.0 + 4.0 * math.sin(t * 1.8)
    else:  # outro_nod
        ease = min(1.0, local_u * 1.6)
        arm_x = -68.0 * (1.0 - ease) + (-20.0) * ease
        arm_z = 22.0 * (1.0 - ease) + 6.0 * ease

    rig["arm_r"].rotation_euler = (math.radians(arm_x), math.radians(6.0), math.radians(arm_z))

    # Head looks naturally between camera & the right-hand board + nod on emphasis
    head_nod = 4.5 * math.sin(t * 3.4) * (0.35 + 0.65 * mouth_open)
    if gesture == "outro_nod" and local_u > 0.55:
        head_nod += 11.0 * math.sin((local_u - 0.55) / 0.45 * math.pi)
    rig["head"].rotation_euler = (
        math.radians(head_nod),
        math.radians(2.0 * sway),
        math.radians(6.0 + 3.0 * math.sin(t * 0.9)),
    )

    # Natural blink every ~3.4 seconds (4 frames closed)
    blink_cycle = frame % int(round(fps * 3.4))
    is_blink = blink_cycle in (8, 9, 10)
    apply_expression(rig, expression=expression, mouth_open=mouth_open, is_blink=is_blink)


def render_alex_sequence(
    width: int,
    height: int,
    samples: int,
    still_only: bool = False,
    still_frame: int = 35,
) -> None:
    timeline = json.loads((PROJ_DIR / "timeline.json").read_text(encoding="utf-8"))
    fps = int(timeline["fps"])
    total_frames = int(timeline["total_frames"])

    # Build frame lookup from timeline scenes
    frame_meta: list[tuple[str, str, float, float]] = []
    for sc in timeline["scenes"]:
        f_count = int(sc["frames"])
        env = list(sc["mouth_envelope"])
        for i in range(f_count):
            mo = float(env[i]) if i < len(env) else 0.0
            u = i / max(1, f_count - 1)
            frame_meta.append((str(sc["gesture"]), str(sc["expression"]), u, mo))

    clear_scene()
    scene = bpy.context.scene
    _setup_transparent_studio(scene, width=width, height=height, fps=fps, samples=samples)

    alex_profile = json.loads((ROBLOX_ASSETS / "characters" / "alex.json").read_text(encoding="utf-8"))
    # Keep front silhouette clean without bulky backpack clipping bottom-left framing
    alex_profile["accessories"] = []
    rig = build_roblox_character(alex_profile, location=(0.0, 0.0, 0.0), yaw_deg=-16.0)
    _attach_pointer_stick(rig)

    # Frame Alex cleanly in the overlay square/box so torso, head, and extended stick never clip
    cam_data = bpy.data.cameras.new("AlexOverlayCam")
    cam_data.lens = 45.0
    cam_obj = bpy.data.objects.new("AlexOverlayCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    cam_pos = Vector((0.68, -5.10, 1.90))
    cam_tgt = Vector((0.66, 0.0, 1.68))
    cam_obj.location = cam_pos
    direction = cam_tgt - cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    out_dir = LONGFORM_ROOT / "remotion_app" / "public" / "alex_live_title"
    out_dir.mkdir(parents=True, exist_ok=True)

    if still_only:
        idx = max(0, min(len(frame_meta) - 1, still_frame))
        g, ex, u, mo = frame_meta[idx]
        _pose_alex_frame(rig, idx, fps, g, u, ex, mo)
        test_p = PROJ_DIR / "renders" / f"alex_test_f{idx:04d}.png"
        scene.render.filepath = str(test_p)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered test still: {test_p}")
        return

    for f in range(total_frames):
        g, ex, u, mo = frame_meta[f]
        _pose_alex_frame(rig, f, fps, g, u, ex, mo)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if f % 150 == 0:
            print(f"[alex] rendered {f}/{total_frames} frames")

    print(f"[alex] completed {total_frames} RGBA frames in {out_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=560)
    parser.add_argument("--height", type=int, default=520)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--still-only", action="store_true")
    parser.add_argument("--still-frame", type=int, default=35)
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    render_alex_sequence(
        width=args.width,
        height=args.height,
        samples=args.samples,
        still_only=args.still_only,
        still_frame=args.still_frame,
    )
