"""Platform-independent CLI for Roblox Story Studio (/setup-kit, /find-town-rule, /make-town-video)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from core.asset_engine.library import AssetLibrary
from core.character_engine.registry import CharacterRegistry
from core.config_loader import load_studio_config
from core.rendering_engine.blender_runner import is_image_blank, run_blender_shot_job
from core.rendering_engine.final_pipeline import run_final_render_pipeline
from core.rendering_engine.preview_pipeline import run_preview_pipeline
from core.rendering_engine.quality_control import run_quality_control
from core.story_engine.custom_story import (
    create_detached_shadow_story,
    create_lucky_toffee_story,
    create_midnight_monster_story,
    create_one_million_heartbeats_story,
)
from core.story_engine.idea_generator import (
    approve_idea,
    format_ideas_markdown,
    generate_town_rule_ideas,
    save_ideas_batch,
)
from core.system_inspector import inspect_system, write_setup_report_markdown
from core.voice_engine.narrator import benchmark_free_voices, synthesize_line_audio


def cmd_setup_kit(args: argparse.Namespace) -> int:
    """Execute full /setup-kit hardware, Blender, animation, voice, and FFmpeg verification."""
    config = load_studio_config()
    report = inspect_system(config, probe_blender=True)
    checks: dict[str, dict[str, Any]] = {}

    checks["dependencies"] = {
        "passed": report.ready,
        "detail": "All binaries verified." if report.ready else "; ".join(report.issues),
    }

    # 1. Sample characters & baseline assets
    char_reg = CharacterRegistry(config.paths.characters_dir)
    cast = char_reg.ensure_sample_cast()
    asset_lib = AssetLibrary(config.paths.environments_dir, config.paths.props_dir)
    asset_lib.ensure_baseline_library()
    checks["sample_characters_and_assets"] = {
        "passed": len(cast) >= 3 and asset_lib.exists("environment", "residential_street"),
        "detail": f"Sample characters={[c.name for c in cast]}, env=residential_street",
    }

    # 2. Blender Eevee still render test (480x854)
    still_png = config.paths.renders_out_dir / "setup_test" / "setup_still.png"
    still_job = {
        "shot_number": 1,
        "fps": 15,
        "frame_count": 1,
        "resolution_x": 480,
        "resolution_y": 854,
        "eevee_samples": 12,
        "environment": "residential_street",
        "props": ["rule_sign", "mailbox"],
        "lighting": "sunny_day",
        "camera_angle": "low_angle_dramatic",
        "camera_movement": "slow_push_in",
        "characters": [cast[0].to_dict(), cast[1].to_dict()],
        "expressions": {"Leo": "surprised", "Maya": "happy"},
        "actions": {"Leo": "point", "Maya": "wave"},
        "lipsync_open_values": [0.4],
        "output_path": str(still_png),
        "render_mode": "still",
        "story_rule_banner": "SETUP TEST TOWN",
    }
    try:
        run_blender_shot_job(
            config,
            still_job,
            config.paths.renders_out_dir / "setup_test" / "still_job.json",
            save_blend_path=config.paths.blender_scenes_dir / "setup_test_scene.blend",
        )
        still_ok = not is_image_blank(still_png)
        checks["blender_eevee_still"] = {
            "passed": still_ok,
            "detail": f"Rendered {still_png}" if still_ok else "Still image rendered blank.",
        }
    except Exception as exc:  # noqa: BLE001
        checks["blender_eevee_still"] = {"passed": False, "detail": str(exc)}

    # 3. Blender animated camera + character movement test (18 frames)
    anim_mp4 = config.paths.renders_out_dir / "setup_test" / "setup_anim.mp4"
    anim_job = dict(still_job)
    anim_job.update({
        "frame_count": 18,
        "camera_movement": "orbit_right",
        "actions": {"Leo": "walk", "Maya": "react_happy"},
        "lipsync_open_values": [0.2 + 0.5 * (i % 2) for i in range(18)],
        "output_path": str(anim_mp4),
        "render_mode": "video",
    })
    try:
        run_blender_shot_job(
            config,
            anim_job,
            config.paths.renders_out_dir / "setup_test" / "anim_job.json",
            timeout_sec=180,
        )
        checks["blender_camera_and_animation"] = {
            "passed": anim_mp4.is_file() and anim_mp4.stat().st_size > 1000,
            "detail": f"Rendered animated clip {anim_mp4}",
        }
    except Exception as exc:  # noqa: BLE001
        checks["blender_camera_and_animation"] = {"passed": False, "detail": str(exc)}

    # 4. Voice TTS test & free voice benchmark
    voice_dir = config.paths.audio_out_dir / "setup_test"
    test_wav = voice_dir / "setup_voice_test.wav"
    try:
        bench = benchmark_free_voices(config, voice_dir)
        voice_res = synthesize_line_audio(
            config,
            "In this test town, every Blender camera move and voice line works together!",
            test_wav,
        )
        passed_bench = [b.voice_name for b in bench if b.success]
        checks["voice_tts"] = {
            "passed": test_wav.is_file() and voice_res.duration_sec > 0.5,
            "detail": f"Active={voice_res.provider}:{voice_res.voice_name} ({voice_res.duration_sec}s), BenchOK={passed_bench}",
        }
    except Exception as exc:  # noqa: BLE001
        checks["voice_tts"] = {"passed": False, "detail": str(exc)}

    # 5. FFmpeg assembly test
    preview_mp4 = config.paths.previews_out_dir / "setup_test_preview.mp4"
    if config.ffmpeg_executable and anim_mp4.is_file() and test_wav.is_file():
        proc = subprocess.run(
            [
                config.ffmpeg_executable,
                "-y",
                "-i",
                str(anim_mp4),
                "-i",
                str(test_wav),
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-shortest",
                str(preview_mp4),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        checks["ffmpeg_assembly"] = {
            "passed": proc.returncode == 0 and preview_mp4.is_file() and preview_mp4.stat().st_size > 1000,
            "detail": f"Assembled {preview_mp4}" if proc.returncode == 0 else proc.stderr[-300:],
        }
    else:
        checks["ffmpeg_assembly"] = {
            "passed": False,
            "detail": "Prerequisite animation clip, voice WAV, or FFmpeg missing.",
        }

    all_passed = all(item["passed"] for item in checks.values())
    report_json = config.paths.output_dir / "setup_report.json"
    report_md = config.paths.output_dir / "setup_report.md"
    report_json.write_text(
        json.dumps({"system": report.to_dict(), "checks": checks, "all_passed": all_passed}, indent=2),
        encoding="utf-8",
    )
    write_setup_report_markdown(report, checks, report_md)

    print(json.dumps({"all_passed": all_passed, "report_md": str(report_md), "checks": checks}, indent=2))
    return 0 if all_passed else 1


def cmd_find_town_rule(args: argparse.Namespace) -> int:
    """Execute /find-town-rule: generate 10 scored ideas, rank Top 3, and wait for user approval."""
    config = load_studio_config()
    ideas = generate_town_rule_ideas(count=args.count, theme=args.theme, seed=args.seed)
    out_path = Path(args.output)
    if not out_path.is_absolute():
        out_path = config.paths.root / out_path
    save_ideas_batch(ideas, out_path)
    print(format_ideas_markdown(ideas))
    print(f"\nSaved JSON: {out_path}")
    return 0


def cmd_approve_idea(args: argparse.Namespace) -> int:
    """Approve a user-selected story idea without starting video rendering automatically."""
    config = load_studio_config()
    ideas_path = Path(args.ideas)
    if not ideas_path.is_absolute():
        ideas_path = config.paths.root / ideas_path
    story_id, saved = approve_idea(ideas_path, args.pick, config.paths.stories_dir)
    print(json.dumps({"approved": True, "story_id": story_id, "saved_path": str(saved)}, indent=2))
    return 0


def cmd_create_heartbeats(args: argparse.Namespace) -> int:
    """Register and approve the 60s 'In This Town, You Only Have 1 Million Heartbeats' short."""
    config = load_studio_config()
    story_id, script = create_one_million_heartbeats_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    ethan = reg.get_or_create("Ethan", role="protagonist", age_appearance="teen")
    if "wrist_counter" not in ethan.accessories:
        ethan.accessories.append("wrist_counter")
        reg.save(ethan)
    lily = reg.get_or_create("Lily", role="loved_one", age_appearance="kid")
    if "wrist_counter_red" not in lily.accessories:
        lily.accessories.append("wrist_counter_red")
        reg.save(lily)
    reg.get_or_create("Doctor", role="citizen", age_appearance="adult")
    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_monster(args: argparse.Namespace) -> int:
    """Register and approve the 50s 'Shadow Monster Asks A Question' short story."""
    config = load_studio_config()
    story_id, script = create_midnight_monster_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    noah = reg.get_or_create("Noah", role="protagonist", age_appearance="teen")
    noah.clothing.shirt_color = [0.96, 0.76, 0.14]  # Bright saturated yellow hoodie (laSenu cast rule)
    noah.clothing.shirt_pattern = "star_badge"
    reg.save(noah)
    reg.get_or_create("Chloe", role="loved_one", age_appearance="kid")
    reg.get_or_create("Leo", role="citizen", age_appearance="teen")
    reg.get_or_create("Monster", role="antagonist", age_appearance="adult")
    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_shadow(args: argparse.Namespace) -> int:
    """Register and approve the 60s 'Detach Your Shadow' horror short story."""
    config = load_studio_config()
    story_id, script = create_detached_shadow_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]  # Vibrant electric cyan hoodie
    alex.clothing.accent_color = [1.0, 0.42, 0.14]  # Vibrant coral-orange accent
    alex.clothing.shirt_pattern = "star_badge"
    reg.save(alex)

    shadow = reg.get_or_create("Shadow", role="antagonist", age_appearance="teen")
    shadow.skin_tone = [0.03, 0.03, 0.05]
    shadow.clothing.shirt_color = [0.03, 0.03, 0.05]
    shadow.clothing.pants_color = [0.03, 0.03, 0.05]
    shadow.hair.color = [0.03, 0.03, 0.05]
    shadow.hair.style = "spiky"
    shadow.accessories = []
    reg.save(shadow)

    citizen = reg.get_or_create("Citizen", role="loved_one", age_appearance="teen")
    citizen.clothing.shirt_color = [0.98, 0.36, 0.48]  # Vibrant coral-pink shirt
    reg.save(citizen)

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_toffee(args: argparse.Namespace) -> int:
    """Register and approve the 60s 'One Toffee Makes You The Luckiest Person Alive' short."""
    config = load_studio_config()
    story_id, script = create_lucky_toffee_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]
    alex.clothing.accent_color = [1.0, 0.42, 0.14]
    alex.clothing.shirt_pattern = "star_badge"
    reg.save(alex)

    crush = reg.get_or_create("Crush", role="loved_one", age_appearance="teen")
    crush.clothing.shirt_color = [0.98, 0.28, 0.62]
    crush.clothing.accent_color = [1.0, 0.92, 0.96]
    crush.hair.style = "ponytail"
    reg.save(crush)

    bystander = reg.get_or_create("Bystander", role="citizen", age_appearance="adult")
    bystander.clothing.shirt_color = [0.22, 0.78, 0.44]
    reg.save(bystander)

    stranger = reg.get_or_create("Stranger", role="antagonist", age_appearance="adult")
    stranger.clothing.shirt_color = [0.12, 0.10, 0.18]
    stranger.clothing.accent_color = [1.0, 0.80, 0.16]
    stranger.clothing.shirt_pattern = "suit"
    stranger.accessories = ["top_hat"]
    reg.save(stranger)

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_make_town_video(args: argparse.Namespace) -> int:
    """Execute /make-town-video (preview stage or gated final stage)."""
    config = load_studio_config()
    if args.stage == "preview":
        res = run_preview_pipeline(
            config=config,
            story_id=args.story_id,
            voice_provider=args.voice_provider,
            force_rerender=args.force,
        )
        qc = run_quality_control(config, args.story_id, target_stage="preview")
        print(json.dumps({"preview": res, "qc": qc}, indent=2))
        return 0 if qc["passed"] else 1

    res = run_final_render_pipeline(
        config=config,
        story_id=args.story_id,
        approve_preview=args.approve_preview,
        max_shots_limit=args.max_shots,
    )
    qc = run_quality_control(config, args.story_id, target_stage="final")
    print(json.dumps({"final": res, "qc": qc}, indent=2))
    return 0 if qc["passed"] else 1


def cmd_qc(args: argparse.Namespace) -> int:
    """Run automated quality control on an existing story."""
    config = load_studio_config()
    qc = run_quality_control(config, args.story_id, target_stage=args.stage)
    print(json.dumps(qc, indent=2))
    return 0 if qc["passed"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="core.cli", description="Roblox Story Studio CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_setup = sub.add_parser("setup-kit", help="Verify hardware, Blender, TTS, and FFmpeg pipeline.")
    p_setup.set_defaults(func=cmd_setup_kit)

    p_find = sub.add_parser("find-town-rule", help="Generate and score 10 original town-rule ideas.")
    p_find.add_argument("--count", type=int, default=10)
    p_find.add_argument("--theme", type=str, default=None)
    p_find.add_argument("--seed", type=int, default=None)
    p_find.add_argument("--output", type=str, default="stories/latest_ideas.json")
    p_find.set_defaults(func=cmd_find_town_rule)

    p_app = sub.add_parser("approve-idea", help="Approve one selected idea index (1-10).")
    p_app.add_argument("--ideas", type=str, default="stories/latest_ideas.json")
    p_app.add_argument("--pick", type=int, required=True)
    p_app.set_defaults(func=cmd_approve_idea)

    p_vid = sub.add_parser("make-town-video", help="Produce preview or approved final video.")
    p_vid.add_argument("--story-id", required=True)
    p_vid.add_argument("--stage", choices=["preview", "final"], default="preview")
    p_vid.add_argument("--approve-preview", action="store_true")
    p_vid.add_argument("--voice-provider", type=str, default=None)
    p_vid.add_argument("--force", action="store_true")
    p_vid.add_argument("--max-shots", type=int, default=None)
    p_vid.set_defaults(func=cmd_make_town_video)

    p_qc = sub.add_parser("qc", help="Run automated quality control checks.")
    p_qc.add_argument("--story-id", required=True)
    p_qc.add_argument("--stage", choices=["preview", "final"], default="preview")
    p_qc.set_defaults(func=cmd_qc)

    p_hb = sub.add_parser("init-heartbeats", help="Create the '1 Million Heartbeats' 60s short story.")
    p_hb.set_defaults(func=cmd_create_heartbeats)

    p_mon = sub.add_parser("init-monster", help="Create the 'Midnight Monster Question' 50s short story.")
    p_mon.set_defaults(func=cmd_create_monster)

    p_sh = sub.add_parser("init-shadow", help="Create the 'Detach Your Shadow' 60s horror short story.")
    p_sh.set_defaults(func=cmd_create_shadow)

    p_tof = sub.add_parser("init-toffee", help="Create the 'Golden Lucky Toffee' 60s horror/comedy short story.")
    p_tof.set_defaults(func=cmd_create_toffee)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
