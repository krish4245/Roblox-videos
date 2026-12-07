"""Real end-to-end integration test exercising story -> assets -> audio -> Blender -> FFmpeg -> QC."""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import subprocess

from core.animation_engine.sequencer import build_shot_render_job
from core.asset_engine.library import AssetLibrary
from core.audio_engine.mixer import build_story_audio_mix
from core.character_engine.registry import CharacterRegistry
from core.config_loader import load_studio_config
from core.rendering_engine.blender_runner import is_image_blank, run_blender_shot_job
from core.rendering_engine.final_pipeline import run_final_render_pipeline
from core.rendering_engine.preview_pipeline import _assemble_preview_video
from core.rendering_engine.quality_control import run_quality_control
from core.shot_engine.planner import build_shot_list, save_shot_list
from core.shot_engine.storyboard import generate_storyboard_contact_sheet
from core.story_engine.idea_generator import approve_idea, generate_town_rule_ideas, save_ideas_batch
from core.story_engine.script_writer import save_story_script, write_story_script
from core.voice_engine.narrator import synthesize_line_audio


def test_end_to_end_mini_production(tmp_path: Path, monkeypatch) -> None:
    """Run a real end-to-end mini production (real Blender 5.3 + SAPI TTS + FFmpeg + QC)."""
    cfg = load_studio_config()
    assert cfg.blender_executable is not None
    assert cfg.ffmpeg_executable is not None
    assert cfg.ffprobe_executable is not None

    # Isolate generated artifacts into tmp_path so workspace stays clean
    paths = replace(
        cfg.paths,
        stories_dir=tmp_path / "stories",
        characters_dir=tmp_path / "assets" / "characters",
        environments_dir=tmp_path / "assets" / "environments",
        props_dir=tmp_path / "assets" / "props",
        music_dir=tmp_path / "assets" / "music",
        sfx_dir=tmp_path / "assets" / "sound_effects",
        output_dir=tmp_path / "output",
        scripts_out_dir=tmp_path / "output" / "scripts",
        previews_out_dir=tmp_path / "output" / "previews",
        renders_out_dir=tmp_path / "output" / "renders",
        audio_out_dir=tmp_path / "output" / "audio",
        thumbnails_out_dir=tmp_path / "output" / "thumbnails",
        final_videos_dir=tmp_path / "output" / "final_videos",
    )
    paths.ensure_all()
    monkeypatch.setattr(cfg, "paths", paths)

    # 1. Brainstorm 10 ideas & approve #1
    ideas = generate_town_rule_ideas(count=10, seed=42)
    ideas_file = save_ideas_batch(ideas, paths.stories_dir / "ideas.json")
    story_id, _ = approve_idea(ideas_file, 1, paths.stories_dir)

    # 2. Generate 7-beat script & validate loophole
    story_dir = paths.stories_dir / story_id
    script = write_story_script(story_id, ideas[0])
    assert script.validation_report["valid"] is True
    save_story_script(script, story_dir, paths.scripts_out_dir)

    # 3. Persistent cast & asset library resolution
    cast = CharacterRegistry(paths.characters_dir).ensure_script_cast(script)
    asset_lib = AssetLibrary(paths.environments_dir, paths.props_dir)
    asset_lib.ensure_baseline_library()
    manifest = asset_lib.resolve_story_assets(script)
    assert not manifest.missing_assets

    # 4. Plan 60-90 shots
    shot_list = build_shot_list(script, target_min_shots=60, target_max_shots=90)
    assert 60 <= shot_list.total_shots <= 90
    save_shot_list(shot_list, story_dir, paths.previews_out_dir)

    # 5. Synthesize real narration sample (fast SAPI offline) & mix audio
    nar_wav = paths.audio_out_dir / story_id / f"{story_id}_narration.wav"
    synthesize_line_audio(
        cfg,
        script.lines[0].narration_text + " " + script.lines[-1].narration_text,
        nar_wav,
        preferred_provider="sapi",
    )
    mixed_wav = paths.audio_out_dir / story_id / f"{story_id}_mixed.wav"
    build_story_audio_mix(cfg, shot_list, nar_wav, mixed_wav)
    assert mixed_wav.is_file() and mixed_wav.stat().st_size > 1000

    # 6. Render real 480x854 Blender Eevee frames for 2 sample shots + populate all shots for QC check
    frames_dir = paths.renders_out_dir / story_id / "preview_frames"
    jobs_dir = paths.renders_out_dir / story_id / "preview_jobs"
    for shot in shot_list.shots[:2]:
        frame_png = frames_dir / f"shot_{shot.shot_number:03d}.png"
        job = build_shot_render_job(
            shot=shot,
            cast=cast,
            output_path=frame_png,
            fps=15,
            width=480,
            height=854,
            eevee_samples=8,
            render_mode="still",
            audio_wav_path=nar_wav,
            story_rule_banner=script.idea.town_name,
        )
        run_blender_shot_job(cfg, job, jobs_dir / f"shot_{shot.shot_number:03d}.json")
        assert not is_image_blank(frame_png)

    # Generate storyboard contact sheet containing all 78 shots (mix of real renders + labeled cards)
    storyboard_png = paths.previews_out_dir / f"{story_id}_storyboard.png"
    generate_storyboard_contact_sheet(shot_list, storyboard_png, rendered_frames_dir=frames_dir)
    assert storyboard_png.is_file()

    # Assemble 480x854 preview MP4 from real rendered frames + mixed audio
    preview_mp4 = paths.previews_out_dir / f"{story_id}_preview.mp4"
    _assemble_preview_video(
        cfg.ffmpeg_executable,
        [(frames_dir / "shot_001.png", 2.0), (frames_dir / "shot_002.png", 2.0)],
        mixed_wav,
        preview_mp4,
        480,
        854,
        15,
    )
    assert preview_mp4.is_file()

    # 7. Mark approval gate and render 2 real 1080x1920 animated shots via final pipeline
    (story_dir / "approval.json").write_text(
        json.dumps({"story_id": story_id, "preview_ready": True, "preview_approved": False}),
        encoding="utf-8",
    )
    # Limit to 2 shots of 0.3s (9 frames) to exercise full 1080x1920 H264 + AAC export quickly
    for s in shot_list.shots[:2]:
        s.duration_sec = 0.3
    save_shot_list(shot_list, story_dir, paths.previews_out_dir)

    final_res = run_final_render_pipeline(
        cfg,
        story_id,
        approve_preview=True,
        max_shots_limit=2,
    )
    final_mp4 = Path(final_res["final_video"])
    assert final_mp4.is_file()
    assert final_res["thumbnail"] and Path(final_res["thumbnail"]).is_file()

    # Verify final MP4 resolution via ffprobe directly
    probe = subprocess.run(
        [
            cfg.ffprobe_executable,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,codec_name",
            "-of",
            "json",
            str(final_mp4),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    stream = json.loads(probe.stdout)["streams"][0]
    assert stream["width"] == 1080
    assert stream["height"] == 1920
    assert stream["codec_name"] == "h264"

    # Populate remaining shot frames only for QC check completeness? Let's verify QC flags partial renders accurately!
    qc_report = run_quality_control(cfg, story_id, target_stage="final")
    assert qc_report["checks"]["story_structure_and_loophole"]["passed"] is True
    assert qc_report["checks"]["character_consistency"]["passed"] is True
    assert qc_report["checks"]["missing_assets"]["passed"] is True
    assert qc_report["checks"]["shots_match_narration"]["passed"] is True
    # Partial 2-shot test MP4 has Res=1080x1920 & audible audio, while duration & blank checks honestly flag missing 76 shots
    assert "Res=1080x1920" in qc_report["checks"]["video_specs_and_audio"]["detail"]
    assert "MeanAudio=-" in qc_report["checks"]["video_specs_and_audio"]["detail"]
    assert qc_report["checks"]["no_blank_or_broken_shots"]["passed"] is False
