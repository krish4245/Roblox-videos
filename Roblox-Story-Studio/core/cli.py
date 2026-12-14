"""Platform-independent CLI for Roblox Story Studio (/setup-kit, /find-town-rule, /make-town-video)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from core.animation_engine.crowd_planner import generate_town_crowd
from core.animation_engine.spring_solver import build_path_locomotion_tracks
from core.asset_engine.library import AssetLibrary
from core.character_engine.registry import CharacterRegistry
from core.config_loader import load_studio_config
from core.rendering_engine.blender_runner import is_image_blank, run_blender_shot_job
from core.rendering_engine.final_pipeline import run_final_render_pipeline
from core.rendering_engine.preview_pipeline import run_preview_pipeline
from core.rendering_engine.quality_control import check_temporal_motion, run_quality_control
from core.story_engine.custom_story import (
    create_detached_shadow_story,
    create_lucky_toffee_story,
    create_midnight_monster_story,
    create_one_million_heartbeats_story,
)
try:
    from core.story_engine.custom_story import (
        create_cursed_dvd_story,
        create_everyone_farts_story,
        create_gyatt_every_step_story,
        create_pay_with_height_story,
        create_invisible_power_p1_story,
    )
except ImportError:
    create_cursed_dvd_story = None  # type: ignore[assignment]
    create_everyone_farts_story = None  # type: ignore[assignment]
    create_gyatt_every_step_story = None  # type: ignore[assignment]
    create_pay_with_height_story = None  # type: ignore[assignment]
    create_invisible_power_p1_story = None  # type: ignore[assignment]
from core.story_engine.library_story import create_fourth_floor_library_story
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


def cmd_create_gyatt(args: argparse.Namespace) -> int:
    """Register and approve the 60s 'Every Step Makes Your GYATT BIGGER' short story."""
    config = load_studio_config()
    story_id, script = create_gyatt_every_step_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]
    alex.clothing.accent_color = [1.0, 0.42, 0.14]
    reg.save(alex)

    mayor = reg.get_or_create("Mayor", role="antagonist", age_appearance="adult")
    mayor.clothing.shirt_color = [0.14, 0.16, 0.24]
    mayor.clothing.accent_color = [0.96, 0.20, 0.22]
    mayor.clothing.shirt_pattern = "suit"
    reg.save(mayor)

    sci = reg.get_or_create("Scientist", role="citizen", age_appearance="adult")
    sci.clothing.shirt_color = [0.96, 0.97, 1.0]
    sci.clothing.accent_color = [0.18, 0.62, 0.98]
    sci.clothing.shirt_pattern = "suit"
    reg.save(sci)

    maya = reg.get_or_create("Maya", role="loved_one", age_appearance="teen")
    maya.clothing.shirt_color = [0.98, 0.36, 0.64]
    reg.save(maya)

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_farts(args: argparse.Namespace) -> int:
    """Register and approve the 60s 'In This Town, EVERYONE FARTS' comedy short."""
    config = load_studio_config()
    story_id, script = create_everyone_farts_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)

    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]
    alex.clothing.accent_color = [1.0, 0.42, 0.14]
    alex.clothing.shirt_pattern = "star_badge"
    reg.save(alex)

    baby = reg.get_or_create("Baby", role="citizen", age_appearance="child")
    baby.proportions.height_scale = 0.56
    baby.proportions.head_scale = 1.25
    baby.clothing.shirt_color = [0.45, 0.86, 1.0]
    baby.clothing.pants_color = [0.98, 0.98, 1.0]
    baby.hair.style = "spiky"
    reg.save(baby)

    teacher = reg.get_or_create("Teacher", role="citizen", age_appearance="adult")
    teacher.clothing.shirt_color = [0.68, 0.34, 0.92]
    teacher.clothing.shirt_pattern = "suit"
    reg.save(teacher)

    doc = reg.get_or_create("Doctor", role="citizen", age_appearance="adult")
    doc.clothing.shirt_color = [0.97, 0.98, 1.0]
    doc.clothing.accent_color = [0.18, 0.72, 0.98]
    doc.clothing.shirt_pattern = "suit"
    reg.save(doc)

    mayor = reg.get_or_create("Mayor", role="antagonist", age_appearance="adult")
    mayor.clothing.shirt_color = [0.14, 0.16, 0.24]
    mayor.clothing.accent_color = [0.96, 0.20, 0.22]
    mayor.clothing.shirt_pattern = "suit"
    mayor.accessories = ["top_hat"]
    reg.save(mayor)

    maya = reg.get_or_create("Maya", role="loved_one", age_appearance="teen")
    maya.clothing.shirt_color = [0.98, 0.36, 0.64]
    maya.hair.style = "ponytail"
    reg.save(maya)

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_height(args: argparse.Namespace) -> int:
    """Register and approve the 'Pay With Your HEIGHT!' short story."""
    config = load_studio_config()
    story_id, script = create_pay_with_height_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)

    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]
    alex.clothing.accent_color = [1.0, 0.42, 0.14]
    alex.clothing.shirt_pattern = "star_badge"
    reg.save(alex)

    maya = reg.get_or_create("Maya", role="loved_one", age_appearance="teen")
    maya.clothing.shirt_color = [0.98, 0.30, 0.68]
    maya.clothing.accent_color = [1.0, 0.84, 0.22]
    maya.hair.style = "ponytail"
    reg.save(maya)

    biz = reg.get_or_create("Businessman", role="antagonist", age_appearance="adult")
    biz.proportions.height_scale = 1.18
    biz.clothing.shirt_color = [0.10, 0.12, 0.18]
    biz.clothing.accent_color = [0.98, 0.78, 0.16]
    biz.clothing.shirt_pattern = "suit"
    biz.accessories = ["top_hat"]
    reg.save(biz)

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


def cmd_create_dvd(args: argparse.Namespace) -> int:
    """Register and approve the 60s 'Mysterious DVD Brainwashes Everyone' horror short."""
    config = load_studio_config()
    story_id, script = create_cursed_dvd_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]
    alex.clothing.accent_color = [1.0, 0.42, 0.14]
    alex.clothing.shirt_pattern = "star_badge"
    reg.save(alex)

    mom = reg.get_or_create("Mom", role="loved_one", age_appearance="adult")
    mom.clothing.shirt_color = [0.96, 0.42, 0.56]
    mom.clothing.accent_color = [1.0, 0.92, 0.94]
    mom.hair.style = "ponytail"
    mom.proportions.height_scale = 1.04
    reg.save(mom)

    neighbor = reg.get_or_create("Neighbor", role="citizen", age_appearance="adult")
    neighbor.clothing.shirt_color = [0.98, 0.76, 0.18]
    reg.save(neighbor)

    girl = reg.get_or_create("Girl", role="antagonist", age_appearance="kid")
    girl.clothing.shirt_color = [0.58, 0.22, 0.94]
    girl.clothing.accent_color = [0.14, 0.96, 1.0]
    girl.clothing.shirt_pattern = "striped"
    girl.hair.style = "ponytail"
    girl.accessories = ["headband"]
    girl.proportions.height_scale = 0.82
    girl.proportions.torso_width = 0.88
    reg.save(girl)

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_invisible(args: argparse.Namespace) -> int:
    """Register and approve Part 1 of 'Power To Become Invisible' 60s franchise short."""
    config = load_studio_config()
    story_id, script = create_invisible_power_p1_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")
    alex.clothing.shirt_color = [0.14, 0.78, 0.96]
    alex.clothing.accent_color = [1.0, 0.42, 0.14]
    alex.clothing.shirt_pattern = "star_badge"
    reg.save(alex)

    friend = reg.get_or_create("Friend", role="loved_one", age_appearance="teen")
    friend.clothing.shirt_color = [1.0, 0.56, 0.14]
    friend.clothing.accent_color = [0.16, 0.22, 0.34]
    reg.save(friend)

    reg.get_or_create("Mom", role="loved_one", age_appearance="adult")

    dad = reg.get_or_create("Dad", role="citizen", age_appearance="adult")
    dad.clothing.shirt_color = [0.18, 0.64, 0.42]
    dad.hair.style = "slick"
    reg.save(dad)

    smart = reg.get_or_create("SmartKid", role="citizen", age_appearance="teen")
    smart.clothing.shirt_color = [0.98, 0.84, 0.20]
    smart.clothing.shirt_pattern = "suit"
    reg.save(smart)

    teacher = reg.get_or_create("Teacher", role="citizen", age_appearance="adult")
    teacher.clothing.shirt_color = [0.58, 0.32, 0.86]
    teacher.clothing.shirt_pattern = "suit"
    reg.save(teacher)

    reg.get_or_create("Suspect", role="antagonist", age_appearance="adult")

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words}, indent=2))
    return 0


def cmd_create_library(args: argparse.Namespace) -> int:
    """Register and approve 'In This Town, The Library Has A Secret Fourth Floor' horror short."""
    config = load_studio_config()
    story_id, script = create_fourth_floor_library_story(
        config.paths.stories_dir, config.paths.scripts_out_dir
    )
    reg = CharacterRegistry(config.paths.characters_dir)
    for cname, role, shirt, accent, hair in (
        ("Alex", "protagonist", [0.14, 0.72, 0.96], [0.98, 0.42, 0.14], "spiky"),
        ("Leo", "loved_one", [0.96, 0.34, 0.32], [0.98, 0.84, 0.20], "slick"),
        ("Maya", "loved_one", [0.84, 0.34, 0.96], [0.98, 0.92, 0.96], "ponytail"),
        ("Noah", "citizen", [0.18, 0.78, 0.44], [0.98, 0.96, 0.90], "curly"),
        ("Chloe", "citizen", [1.0, 0.56, 0.16], [0.16, 0.22, 0.34], "bob"),
        ("Ethan", "citizen", [0.22, 0.44, 0.94], [0.96, 0.96, 0.96], "spiky"),
    ):
        prof = reg.get_or_create(cname, role=role, age_appearance="teen")
        prof.clothing.shirt_color = shirt
        prof.clothing.accent_color = accent
        prof.clothing.shirt_pattern = "hoodie"
        prof.hair.style = hair
        reg.save(prof)

    guard = reg.get_or_create("Guard", role="citizen", age_appearance="adult")
    guard.clothing.shirt_color = [0.12, 0.24, 0.58]
    guard.clothing.accent_color = [0.98, 0.80, 0.18]
    guard.clothing.shirt_pattern = "suit"
    guard.accessories = ["cap"]
    reg.save(guard)

    shadow = reg.get_or_create("Shadow", role="antagonist", age_appearance="adult")
    shadow.skin_tone = [0.05, 0.05, 0.08]
    shadow.clothing.shirt_color = [0.04, 0.04, 0.07]
    shadow.clothing.accent_color = [0.98, 0.12, 0.18]
    shadow.clothing.pants_color = [0.03, 0.03, 0.05]
    shadow.proportions.height_scale = 1.48
    shadow.proportions.torso_width = 1.28
    reg.save(shadow)

    print(json.dumps({"story_id": story_id, "valid": script.validation_report["valid"], "words": script.total_words, "issues": script.validation_report.get("issues", [])}, indent=2))
    return 0


def cmd_town_demo(args: argparse.Namespace) -> int:
    """Render a 4s living-town demonstration with >=10 NPCs, walking hero, cars, door enter/close, and pan camera."""
    config = load_studio_config()
    reg = CharacterRegistry(config.paths.characters_dir)
    alex = reg.get_or_create("Alex", role="protagonist", age_appearance="teen")

    fps = 15
    frame_count = 60  # 4.0 seconds
    demo_dir = config.paths.renders_out_dir / "town_demo"
    demo_dir.mkdir(parents=True, exist_ok=True)
    demo_mp4 = config.paths.previews_out_dir / "town_demo.mp4"

    hero_track = build_path_locomotion_tracks(
        waypoints=[(-4.5, 0.85), (3.8, 0.85)],
        fps=fps,
        frame_count=frame_count,
        mode="walk",
        speed_mult=1.0,
    )
    crowd_extras, crowd_env_actions = generate_town_crowd(
        environment="residential_street",
        fps=fps,
        frame_count=frame_count,
        narration_text="In this lively town, everyone walks down the street, enters shops, and cars drive past.",
        story_banner="LIVING TOWN DEMO",
        fallback_face_path=alex.face_sheet_path,
        seed=7,
        min_npcs=10,
        camera_angle="establishing_wide",
    )

    job = {
        "shot_number": 1,
        "fps": fps,
        "frame_count": frame_count,
        "resolution_x": 480,
        "resolution_y": 854,
        "eevee_samples": 6,
        "environment": "residential_street",
        "props": ["rule_sign", "mailbox"],
        "lighting": "sunny_day",
        "camera_angle": "establishing_wide",
        "camera_movement": "pan_follow",
        "characters": [alex.to_dict()],
        "expressions": {"Alex": "happy"},
        "actions": {"Alex": "walk"},
        "lipsync_open_values": [0.15] * frame_count,
        "spring_tracks": {"Alex": hero_track},
        "extras": crowd_extras,
        "env_actions": sorted(set(["door_cycle"] + crowd_env_actions)),
        "output_path": str(demo_mp4),
        "still_preview_path": str(demo_dir / "town_demo_mid.png"),
        "check_frames_dir": str(demo_dir),
        "render_mode": "video",
        "story_rule_banner": "LIVING TOWN DEMO",
    }
    run_blender_shot_job(config, job, demo_dir / "town_demo_job.json", timeout_sec=300)
    motion_qc = check_temporal_motion(
        demo_dir / "shot_001_start.png",
        demo_dir / "shot_001_mid.png",
        demo_dir / "shot_001_end.png",
    )
    print(json.dumps({
        "town_demo_mp4": str(demo_mp4),
        "npc_count": len(crowd_extras),
        "env_actions": job["env_actions"],
        "motion_qc": motion_qc,
    }, indent=2))
    return 0 if motion_qc["passed"] else 1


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

    p_dvd = sub.add_parser("init-dvd", help="Create the 'Mysterious DVD Brainwashes Everyone' 60s horror short.")
    p_dvd.set_defaults(func=cmd_create_dvd)

    p_inv = sub.add_parser("init-invisible", help="Create Part 1 of 'Power To Become Invisible' 60s franchise short.")
    p_inv.set_defaults(func=cmd_create_invisible)

    p_gy = sub.add_parser("init-gyatt", help="Create 'Every Step Makes Your GYATT BIGGER' 60s comedy short.")
    p_gy.set_defaults(func=cmd_create_gyatt)

    p_farts = sub.add_parser("init-farts", help="Create 'In This Town, EVERYONE FARTS' 60s comedy short.")
    p_farts.set_defaults(func=cmd_create_farts)

    p_hgt = sub.add_parser("init-height", help="Create 'Pay With Your HEIGHT!' 35s short.")
    p_hgt.set_defaults(func=cmd_create_height)

    p_lib = sub.add_parser("init-library", help="Create 'Secret Fourth Floor Library' horror short.")
    p_lib.set_defaults(func=cmd_create_library)

    p_demo = sub.add_parser("town-demo", help="Render 10+ NPC living-town demonstration MP4 and 3-frame motion QC.")
    p_demo.set_defaults(func=cmd_town_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
