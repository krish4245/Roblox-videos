"""Generate and render a 10-second 60 FPS showcase short demonstrating upgraded Cinema Studio camera moves & BGM."""

from __future__ import annotations

import json
import sys
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parent.parent
if str(STUDIO_ROOT) not in sys.path:
    sys.path.insert(0, str(STUDIO_ROOT))

from core.animation_engine.sequencer import build_shot_render_job
from core.asset_engine.library import AssetLibrary
from core.audio_engine.mixer import build_story_audio_mix
from core.character_engine.registry import CharacterRegistry
from core.config_loader import load_studio_config
from core.rendering_engine.blender_runner import is_image_blank, run_blender_shot_job
from core.rendering_engine.captions import generate_ass_captions
from core.rendering_engine.preview_pipeline import _assemble_animated_preview_video
from core.shot_engine.models import Shot, ShotList
from core.shot_engine.planner import save_shot_list
from core.story_engine.models import NarrationLine, StoryIdea, StoryScore, StoryScript
from core.story_engine.script_writer import save_story_script
from core.voice_engine.narrator import synthesize_story_narration


def main() -> None:
    config = load_studio_config()
    story_id = "happy_town_10s"
    story_dir = config.paths.stories_dir / story_id

    idea = StoryIdea(
        idea_id=story_id,
        story_title="In This Town, Everyone Is Happy",
        town_name="Sunnyvale",
        strange_rule="Everyone in town wakes up happy, and nothing bad ever happens.",
        rule_exact_wording="No worries, no curses—just pure happiness every single day.",
        rule_explanation="Neighbors smile, laugh, and celebrate together in a safe bright town.",
        consequences="Nothing bad ever happens here.",
        protagonist="Alex, a cheerful resident",
        affected_person="Maya, Alex's happy friend",
        antagonist="Nobody—everybody gets along",
        emotional_conflict="Only pure joy and celebration.",
        hidden_secret="The secret is kindness shared across every street.",
        clever_loophole="Kindness multiplies every day.",
        ending="Everyone waves together beneath a golden sky.",
        opening_narration_hook="In this town, everyone is happy.",
        loophole_keywords=["happy", "joy", "bright"],
        environments=["residential_street", "park"],
        props=["rule_sign", "flower_bouquet"],
        scores=StoryScore(10, 10, 10, 10, 10, 10, 10),
        rank=1,
        recommended=True,
    )

    specs = [
        ("RULE", "In this town, everyone is happy.", ["Alex"], {"Alex": "smiling"}, {"Alex": "wave_excited"}, "residential_street", ["rule_sign"], "low_angle_dramatic", "crane_up", "sunny_day", "sparkle_chime"),
        ("NORMAL_LIFE", "No curses, no monsters, zero fear.", ["Alex", "Maya"], {"Alex": "smiling", "Maya": "smiling"}, {"Alex": "walk", "Maya": "react_happy"}, "park", ["flower_bouquet"], "medium_action", "drone_orbit", "sunny_day", "whoosh_transition"),
        ("PERSONAL_STAKES", "Just warm smiles everywhere you look.", ["Alex"], {"Alex": "smiling"}, {"Alex": "talk"}, "residential_street", [], "closeup_face", "crash_zoom", "sunny_day", "sparkle_chime"),
        ("LOOPHOLE", "Every day ends in pure joy.", ["Alex", "Maya"], {"Alex": "smiling", "Maya": "smiling"}, {"Alex": "react_happy", "Maya": "wave_excited"}, "park", ["flower_bouquet"], "medium_action", "dolly_zoom", "triumphant_dawn", "triumphant_chord"),
        ("SAVE", "And nothing bad ever happens.", ["Alex", "Maya"], {"Alex": "smiling", "Maya": "smiling"}, {"Alex": "wave_excited", "Maya": "wave_excited"}, "residential_street", ["rule_sign"], "establishing_wide", "orbit_right", "triumphant_dawn", "triumphant_chord"),
    ]

    lines: list[NarrationLine] = []
    for idx, (beat, txt, chars, exprs, acts, env, props, angle, _mv, light, sfx) in enumerate(specs, start=1):
        lines.append(
            NarrationLine(
                line_number=idx,
                beat=beat,
                narration_text=txt,
                visual_instruction=f"Cinema showcase shot {idx}: {specs[idx - 1][8]}",
                characters=chars,
                expressions=exprs,
                actions=acts,
                environment=env,
                props=props,
                camera_hint=angle,
                lighting_hint=light,
                sfx_hint=sfx,
                music_mood="joyful",
                estimated_duration_sec=2.0,
            )
        )

    script = StoryScript(
        story_id=story_id,
        idea=idea,
        lines=lines,
        total_words=sum(len(l.narration_text.split()) for l in lines),
        estimated_duration_sec=10.0,
        validation_report={"valid": True, "issues": []},
    )
    save_story_script(script, story_dir, config.paths.scripts_out_dir)

    char_reg = CharacterRegistry(config.paths.characters_dir)
    cast = char_reg.ensure_script_cast(script)
    asset_lib = AssetLibrary(config.paths.environments_dir, config.paths.props_dir)
    asset_lib.ensure_baseline_library()

    audio_dir = config.paths.audio_out_dir / story_id
    narration_wav, line_durations, line_results = synthesize_story_narration(
        config=config,
        script=script,
        out_dir=audio_dir,
        preferred_provider=None,
        force_rerender=False,
    )
    print("Voice provider used:", line_results[0].provider if line_results else "unknown", "voice_name:", line_results[0].voice_name if line_results else "none")

    shots: list[Shot] = []
    t = 0.0
    for idx, line in enumerate(lines, start=1):
        dur = round(float(line_durations.get(idx, 2.0)), 3)
        cam_move = specs[idx - 1][8]
        shots.append(
            Shot(
                shot_number=idx,
                line_number=idx,
                beat=line.beat,
                narration_text=line.narration_text,
                visual_description=line.visual_instruction,
                characters=list(line.characters),
                character_expressions=dict(line.expressions),
                character_actions=dict(line.actions),
                environment=line.environment,
                props=list(line.props),
                camera_angle=line.camera_hint,
                camera_movement=cam_move,
                lighting=line.lighting_hint,
                sound_effects=[line.sfx_hint] if line.sfx_hint else [],
                music_mood=line.music_mood,
                duration_sec=dur,
                start_time_sec=round(t, 2),
                sub_shot_index=1,
                sub_shot_total=1,
                env_actions=[],
                body_states={},
            )
        )
        t += dur

    shot_list = ShotList(
        story_id=story_id,
        story_title=idea.story_title,
        total_shots=len(shots),
        total_duration_sec=round(t, 2),
        shots=shots,
    )
    save_shot_list(shot_list, story_dir, config.paths.previews_out_dir)

    mixed_wav = audio_dir / f"{story_id}_mixed.wav"
    build_story_audio_mix(config, shot_list, narration_wav, mixed_wav)

    width, height, fps, samples = 720, 1280, 60, 8
    frames_dir = config.paths.renders_out_dir / story_id / "frames"
    clips_dir = config.paths.renders_out_dir / story_id / "shots"
    jobs_dir = config.paths.renders_out_dir / story_id / "jobs"
    frames_dir.mkdir(parents=True, exist_ok=True)
    clips_dir.mkdir(parents=True, exist_ok=True)

    shot_clips: list[Path] = []
    for shot in shot_list.shots:
        frame_path = frames_dir / f"shot_{shot.shot_number:03d}.png"
        clip_path = clips_dir / f"shot_{shot.shot_number:03d}.mp4"
        job = build_shot_render_job(
            shot=shot,
            cast=cast,
            output_path=clip_path,
            fps=fps,
            width=width,
            height=height,
            eevee_samples=samples,
            render_mode="video",
            audio_wav_path=narration_wav,
            story_rule_banner="SUNNYVALE: EVERYONE IS HAPPY",
        )
        job["still_preview_path"] = str(frame_path)
        run_blender_shot_job(config, job, jobs_dir / f"shot_{shot.shot_number:03d}.json", timeout_sec=300)
        if is_image_blank(frame_path):
            raise RuntimeError(f"Shot {shot.shot_number} rendered blank!")
        shot_clips.append(clip_path)

    captions_ass = config.paths.previews_out_dir / f"{story_id}.ass"
    generate_ass_captions(shot_list, captions_ass, width=width, height=height)
    out_mp4 = config.paths.previews_out_dir / f"{story_id}_upgrade_showcase.mp4"
    _assemble_animated_preview_video(
        ffmpeg_exe=config.ffmpeg_executable,
        shot_clips=shot_clips,
        audio_wav=mixed_wav,
        out_mp4=out_mp4,
        width=width,
        height=height,
        fps=fps,
        captions_ass=captions_ass,
    )
    print(json.dumps({"output_mp4": str(out_mp4), "duration_sec": shot_list.total_duration_sec, "shots": len(shot_clips), "fps": fps, "resolution": f"{width}x{height}"}, indent=2))


if __name__ == "__main__":
    main()
