"""Render Roblox Alex sitting on the bottom-left watching the sunset on a transparent RGBA canvas.

Every idle animation (breathing, swinging legs, torso sway, head glance, natural blinks)
completes exact integer cycles over 720 frames (24.0s @ 30fps) for a seamless YouTube loop.
"""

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
from common_utils import clear_scene  # noqa: E402


def _setup_sunset_studio(scene: bpy.types.Scene, width: int, height: int, fps: int, samples: int) -> None:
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
    scene.view_settings.exposure = 0.12

    def add_area(
        name: str,
        loc: tuple[float, float, float],
        rot_deg: tuple[float, float, float],
        energy: float,
        size: float,
        col: tuple[float, float, float],
    ) -> None:
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        obj = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    # Golden-orange rim light coming from the setting sun on the center-right horizon (+X, +Y)
    add_area("SunsetRim", (3.8, 2.0, 2.4), (102.0, 0.0, 128.0), 300.0, 3.0, (1.0, 0.48, 0.14))
    # Warm horizon bounce illuminating face & chest gently from front-right
    add_area("HorizonBounce", (2.6, -3.6, 2.1), (68.0, 0.0, 34.0), 155.0, 4.0, (1.0, 0.74, 0.46))
    # Soft violet-peach twilight sky fill so shaded cheek blends warmly with face tones
    add_area("TwilightFill", (-2.6, -3.4, 3.2), (58.0, 0.0, -36.0), 150.0, 4.5, (0.72, 0.62, 0.96))


def _pose_alex_seated_loop(rig: dict[str, Any], frame: int, total_frames: int) -> None:
    """Pose Alex sitting comfortably in a 3/4 sunset gaze, with exact periodic loop over total_frames."""
    u = (frame % total_frames) / float(total_frames)
    phase = u * math.tau  # 0 .. 2*pi across full loop

    # Gentle breathing (8 full breaths per loop)
    breath = math.sin(phase * 8.0)
    # Slow relaxed weight sway (2 cycles per loop)
    sway = math.sin(phase * 2.0)

    rig["root"].location = (0.0, 0.0, 0.012 * breath)
    # Positive Z yaw turns -Y front toward +X (right toward the setting sun horizon)
    rig["root"].rotation_euler = (0.0, 0.0, math.radians(40.0 + 1.4 * sway))

    # Lean slightly back chilling on hands (-X leans +Z torso toward +Y backward)
    torso_pitch = -8.0 + 1.5 * breath
    rig["torso"].rotation_euler = (
        math.radians(torso_pitch),
        math.radians(1.2 * sway),
        math.radians(2.0 * math.sin(phase * 4.0)),
    )

    # Seated legs dangling warmly over the pier edge (-Y = negative X rotation, gently swinging)
    swing_l = math.sin(phase * 6.0)
    swing_r = math.sin(phase * 6.0 + math.pi)
    rig["leg_l"].rotation_euler = (
        math.radians(-62.0 + 6.5 * swing_l),
        math.radians(-4.0),
        math.radians(-4.0),
    )
    rig["leg_r"].rotation_euler = (
        math.radians(-62.0 + 6.5 * swing_r),
        math.radians(4.0),
        math.radians(4.0),
    )

    # Arms planted calmly slightly behind hips propping Alex up on the dock
    rig["arm_l"].rotation_euler = (
        math.radians(17.0 + 1.2 * breath),
        math.radians(-10.0),
        math.radians(-14.0),
    )
    rig["arm_r"].rotation_euler = (
        math.radians(15.0 - 1.2 * breath),
        math.radians(10.0),
        math.radians(14.0),
    )

    # Twice per 24s loop (at u~0.28 and u~0.76), Alex gently looks up toward the counter/sky & smiles wider
    glance_1 = math.exp(-((u - 0.28) / 0.08) ** 2)
    glance_2 = math.exp(-((u - 0.76) / 0.08) ** 2)
    glance = min(1.0, glance_1 + glance_2)

    head_pitch = -4.0 + 9.0 * glance + 1.8 * math.sin(phase * 4.0)
    head_yaw = 10.0 - 11.0 * glance + 3.0 * sway
    head_roll = 2.5 * math.sin(phase * 2.0 + 0.6)
    rig["head"].rotation_euler = (
        math.radians(head_pitch),
        math.radians(head_roll),
        math.radians(head_yaw),
    )

    # Periodic natural blinks cleanly inside [0, total_frames) away from seam boundaries (frames 0 & 719)
    blink_frames = (95, 96, 97, 245, 246, 247, 415, 416, 417, 585, 586, 587)
    is_blink = (frame % total_frames) in blink_frames
    expr = "happy" if glance > 0.45 else "smiling"
    apply_expression(rig, expression=expr, mouth_open=0.0, is_blink=is_blink)


def render_alex_sunset_loop(
    width: int,
    height: int,
    fps: int,
    total_frames: int,
    samples: int,
    start_frame: int = 0,
    end_frame: int | None = None,
    still_only: bool = False,
    still_frame: int = 180,
) -> None:
    clear_scene()
    scene = bpy.context.scene
    _setup_sunset_studio(scene, width=width, height=height, fps=fps, samples=samples)

    alex_profile = json.loads((ROBLOX_ASSETS / "characters" / "alex.json").read_text(encoding="utf-8"))
    # Keep silhouette clean without backpack
    alex_profile["accessories"] = []
    rig = build_roblox_character(alex_profile, location=(0.0, 0.0, 0.0), yaw_deg=40.0)

    # Match face decal roughness/specular smoothly to head shader
    face_mat = rig.get("face_mat")
    if face_mat and face_mat.node_tree:
        bsdf = face_mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            if "Roughness" in bsdf.inputs:
                bsdf.inputs["Roughness"].default_value = 0.48
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.20

    cam_data = bpy.data.cameras.new("SunsetAlexCam")
    cam_data.lens = 46.0
    cam_obj = bpy.data.objects.new("SunsetAlexCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    # Frame seated Alex + dangling legs cleanly with cozy margin
    cam_pos = Vector((-0.55, -5.30, 2.02))
    cam_tgt = Vector((0.28, -0.32, 1.32))
    cam_obj.location = cam_pos
    direction = cam_tgt - cam_pos
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    out_dir = LONGFORM_ROOT / "remotion_app" / "public" / "alex_sunset_loop"
    out_dir.mkdir(parents=True, exist_ok=True)

    if still_only:
        _pose_alex_seated_loop(rig, still_frame, total_frames)
        test_dir = PROJ_DIR / "renders"
        test_dir.mkdir(parents=True, exist_ok=True)
        test_p = test_dir / f"alex_sunset_test_f{still_frame:04d}.png"
        scene.render.filepath = str(test_p)
        bpy.ops.render.render(write_still=True)
        print(f"Rendered sunset test still: {test_p}")
        return

    s_f = max(0, start_frame)
    e_f = total_frames if end_frame is None else min(total_frames, end_frame)
    for f in range(s_f, e_f):
        _pose_alex_seated_loop(rig, f, total_frames)
        scene.render.filepath = str(out_dir / f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
        if f % 60 == 0 or f == e_f - 1:
            print(f"[alex_sunset] rendered frame {f} ({s_f}..{e_f - 1})")

    print(f"[alex_sunset] completed range {s_f}..{e_f - 1} in {out_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=560)
    parser.add_argument("--height", type=int, default=520)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--total-frames", type=int, default=720)
    parser.add_argument("--start-frame", type=int, default=0)
    parser.add_argument("--end-frame", type=int, default=-1)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--still-only", action="store_true")
    parser.add_argument("--still-frame", type=int, default=180)
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    render_alex_sunset_loop(
        width=args.width,
        height=args.height,
        fps=args.fps,
        total_frames=args.total_frames,
        samples=args.samples,
        start_frame=args.start_frame,
        end_frame=None if args.end_frame < 0 else args.end_frame,
        still_only=args.still_only,
        still_frame=args.still_frame,
    )
