"""Headless Blender runner for rendering shots, stills, or saving reusable .blend scenes."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import bpy  # noqa: E402

from animator import animate_character, setup_animated_camera  # noqa: E402
from character_builder import build_roblox_character  # noqa: E402
from common_utils import clear_scene, configure_eevee_render, setup_lighting  # noqa: E402
from environment_builder import build_environment  # noqa: E402
from prop_builder import build_prop  # noqa: E402


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render a Roblox Story Studio shot job in Blender.")
    parser.add_argument("--job", required=True, help="Path to JSON shot job file.")
    parser.add_argument("--save-blend", default="", help="Optional path to save the .blend scene.")
    return parser.parse_args(argv)


def _character_slots(count: int) -> list[tuple[tuple[float, float, float], float]]:
    if count <= 1:
        return [((0.0, 0.0, 0.0), 0.0)]
    if count == 2:
        return [((-1.05, -0.10, 0.0), -12.0), ((1.15, 0.25, 0.0), 12.0)]
    return [((-1.55, 0.28, 0.0), -14.0), ((0.0, -0.35, 0.0), 0.0), ((1.60, 0.28, 0.0), 14.0)]


def _prop_slots(count: int, single_char: bool = False) -> list[tuple[float, float, float]]:
    if single_char:
        return [
            (1.25, 1.35, 0.0),
            (-1.55, 1.85, 0.0),
            (2.25, 2.15, 0.0),
            (-2.45, 0.2, 0.0),
            (2.6, -0.2, 0.0),
        ][: max(1, count)]
    return [
        (0.0, 2.55, 0.0),
        (1.95, 1.85, 0.0),
        (-1.95, 1.75, 0.0),
        (2.7, -0.2, 0.0),
        (-2.7, -0.2, 0.0),
    ][: max(1, count)]


def run_job(job_path: Path, save_blend_path: str = "") -> None:
    job = json.loads(job_path.read_text(encoding="utf-8"))
    clear_scene()

    render_mode = job.get("render_mode", "still")
    width = int(job.get("resolution_x", 480))
    height = int(job.get("resolution_y", 854))
    fps = int(job.get("fps", 30))
    samples = int(job.get("eevee_samples", 16))
    frame_count = int(job.get("frame_count", 1))
    output_path = str(job.get("output_path", ""))

    scene = configure_eevee_render(
        width=width,
        height=height,
        fps=fps,
        samples=samples,
        render_mode=render_mode,
        output_path=output_path,
    )
    scene.frame_start = 1
    scene.frame_end = max(1, frame_count)

    lighting_preset = job.get("lighting", "sunny_day")
    env_actions = list(job.get("env_actions", []))
    horror_flicker = "light_flicker" in env_actions
    setup_lighting(
        lighting_preset,
        frame_start=scene.frame_start,
        frame_end=scene.frame_end,
        horror_flicker=horror_flicker,
    )
    build_environment(
        job.get("environment", "residential_street"),
        frame_start=scene.frame_start,
        frame_end=scene.frame_end,
        env_actions=env_actions,
        lighting=lighting_preset,
    )

    chars = list(job.get("characters", []))
    props = list(job.get("props", []))
    rule_banner = job.get("story_rule_banner", "TOWN RULE")
    slots_p = _prop_slots(len(props), single_char=(len(chars) == 1))
    for idx, prop_id in enumerate(props):
        loc = slots_p[idx % len(slots_p)]
        build_prop(
            prop_id,
            loc,
            rule_banner=rule_banner,
            frame_start=scene.frame_start,
            frame_end=scene.frame_end,
        )
    expressions = dict(job.get("expressions", {}))
    actions = dict(job.get("actions", {}))
    body_states = dict(job.get("body_states", {}))
    lipsync = list(job.get("lipsync_open_values", []))
    spring_tracks = dict(job.get("spring_tracks", {}))
    slots_c = _character_slots(len(chars))

    has_shock = any(a in ("react_shock", "react_happy", "panic_look") for a in actions.values())
    char_positions: list[tuple[float, float, float]] = []

    for idx, char_profile in enumerate(chars):
        loc, yaw = slots_c[idx % len(slots_c)]
        char_positions.append(loc)
        cname = char_profile.get("name", "")
        b_state = body_states.get(cname, "normal")
        rig = build_roblox_character(char_profile, location=loc, yaw_deg=yaw, body_state=b_state)
        expr = expressions.get(cname, char_profile.get("default_expression", "smiling"))
        act = actions.get(cname, "stand")
        animate_character(
            rig=rig,
            action=act,
            expression=expr,
            frame_start=scene.frame_start,
            frame_end=scene.frame_end,
            lipsync_values=lipsync if idx == 0 else [],
            char_index=idx,
            spring_track=spring_tracks.get(cname),
        )

    # Spawn vibrant background town extras so public sets feel alive (never empty)
    for e_idx, extra in enumerate(job.get("extras", [])):
        extra_id = f"extra_{e_idx}"
        extra_profile = {
            "character_id": extra_id,
            "name": extra.get("name", f"Extra_{e_idx}"),
            "skin_tone": [0.90, 0.74, 0.60],
            "clothing": {
                "shirt_color": extra.get("shirt", [0.24, 0.62, 0.92]),
                "shirt_pattern": "solid",
                "pants_color": [0.16, 0.18, 0.26],
            },
            "hair": {"style": "bob" if e_idx % 2 else "slick", "color": [0.15, 0.12, 0.10]},
            "default_expression": "smiling",
            "face_sheet_path": extra.get("face_sheet_path"),
        }
        e_loc = tuple(extra.get("loc", [-3.8, 3.6, 0.0]))
        char_positions.append(e_loc)
        e_rig = build_roblox_character(
            extra_profile,
            location=e_loc,
            yaw_deg=float(extra.get("yaw", 25.0)),
            body_state=str(extra.get("body_state", "normal")),
        )
        animate_character(
            rig=e_rig,
            action=str(extra.get("action", "stand")),
            expression="smiling",
            frame_start=scene.frame_start,
            frame_end=scene.frame_end,
            lipsync_values=[],
            char_index=e_idx + 5,
        )

    has_giant = any(float(c.get("proportions", {}).get("height_scale", 1.0)) >= 1.35 for c in chars)
    is_closeup = job.get("camera_angle") == "closeup_face"
    dist_scale = 1.32 if (has_giant and not is_closeup) else (1.16 if (len(chars) >= 2 and not is_closeup) else 1.0)
    target_x = slots_c[0][0][0] if (is_closeup and len(chars) >= 2 and slots_c) else 0.0
    focus_z = 2.05 if is_closeup else (1.95 if has_giant else 1.55)
    setup_animated_camera(
        angle_preset=job.get("camera_angle", "medium_action"),
        movement=job.get("camera_movement", "slow_push_in"),
        frame_start=scene.frame_start,
        frame_end=scene.frame_end,
        target_point=(target_x, 0.0, focus_z),
        has_shock=has_shock,
        distance_scale=dist_scale,
        char_positions=char_positions,
    )

    if save_blend_path:
        Path(save_blend_path).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend_path)

    if output_path:
        out_file = Path(output_path)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        if render_mode == "video":
            bpy.ops.render.render(animation=True)
            if not out_file.is_file():
                stem = out_file.stem
                candidates = sorted(out_file.parent.glob(f"{stem}*.mp4"))
                if candidates:
                    candidates[-1].replace(out_file)
            still_out = str(job.get("still_preview_path", ""))
            if still_out:
                still_p = Path(still_out)
                still_p.parent.mkdir(parents=True, exist_ok=True)
                if hasattr(scene.render.image_settings, "media_type"):
                    scene.render.image_settings.media_type = "IMAGE"
                scene.render.image_settings.file_format = "PNG"
                scene.render.use_file_extension = True
                scene.frame_set(max(1, scene.frame_end // 2))
                scene.render.filepath = str(still_p)
                bpy.ops.render.render(write_still=True)
        else:
            scene.frame_set(max(1, scene.frame_end // 2))
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = _parse_args()
    run_job(Path(args.job), save_blend_path=args.save_blend)
