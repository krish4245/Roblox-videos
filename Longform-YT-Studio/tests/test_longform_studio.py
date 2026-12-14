"""Tests for isolated 16:9 Longform-YT-Studio (architecture, Remotion, Blender AgX, J/L-cut FFmpeg assembly)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from core.cinema_engine.blender_16x9 import render_blender_16x9_clip
from core.config_loader import load_longform_config
from core.editing_engine.timeline_assembler import (
    assemble_longform_video,
    build_contact_sheet_16x9,
    generate_longform_ass,
    probe_longform_video,
)
from core.motion_engine.remotion_builder import beat_to_remotion_props, render_remotion_clip
from core.story_engine.architect import LongformProject, VisualBeat, generate_longform_blueprint, validate_longform_project
from core.voice_engine.narrator import synthesize_longform_narration


def test_longform_config_is_strictly_16x9_and_isolated() -> None:
    cfg = load_longform_config()
    assert cfg.studio["studio"]["aspect_ratio"] == "16:9"
    assert cfg.studio["video"]["preview"]["width"] == 1280
    assert cfg.studio["video"]["preview"]["height"] == 720
    assert cfg.studio["video"]["final"]["width"] == 1920
    assert cfg.studio["video"]["final"]["height"] == 1080
    assert "Roblox-Story-Studio" not in str(cfg.paths.root)


def test_4min_blueprint_retention_validation() -> None:
    proj = generate_longform_blueprint(
        project_id="test_paradox",
        title="Why Great Systems Fail Silently",
        topic="Hidden feedback loops",
        target_duration_sec=260.0,
    )
    assert proj.validation_report["valid"] is True
    assert proj.validation_report["chapters"] >= 4
    assert proj.validation_report["estimated_duration_sec"] >= 240.0


def test_hybrid_remotion_blender_ffmpeg_16x9_end_to_end(tmp_path: Path, monkeypatch) -> None:
    cfg = load_longform_config()
    assert cfg.npx_executable is not None
    assert cfg.blender_executable is not None
    assert cfg.ffmpeg_executable is not None

    paths = replace(
        cfg.paths,
        projects_dir=tmp_path / "projects",
        output_dir=tmp_path / "output",
        previews_out_dir=tmp_path / "output" / "previews",
        final_videos_dir=tmp_path / "output" / "final_videos",
        renders_out_dir=tmp_path / "output" / "renders",
        audio_out_dir=tmp_path / "output" / "audio",
        thumbnails_out_dir=tmp_path / "output" / "thumbnails",
    )
    paths.ensure_all()
    monkeypatch.setattr(cfg, "paths", paths)

    beats = [
        VisualBeat(
            beat_number=1,
            chapter_index=1,
            chapter_title="The Hook",
            visual_mode="remotion_motion",
            narration_text="One tiny timing error breaks the whole pipeline.",
            headline="Tiny Timing Errors",
            subtitle="Framer motion primitives + grain + vignette",
            highlight_phrase="Timing Errors",
            theme_name="dark_atelier",
            sfx_cue="impact_boom",
            estimated_duration_sec=2.2,
        ),
        VisualBeat(
            beat_number=2,
            chapter_index=2,
            chapter_title="3D Scale",
            visual_mode="blender_3d",
            narration_text="And inside 3D environments, lighting reveals the structure.",
            headline="3D Architecture",
            blender_scene_preset="architect_monolith",
            camera_move="orbit_right",
            sfx_cue="whoosh_transition",
            estimated_duration_sec=2.0,
        ),
    ]
    proj = LongformProject(
        project_id="mini_16x9",
        title="Mini 16:9 Integration Test",
        thumbnail_hook_text="TIMING ERRORS",
        genre="explainer",
        aspect_ratio="16:9",
        target_duration_sec=4.2,
        lut_name="slay-04-film.cube",
        beats=beats,
        total_words=17,
    )
    assert validate_longform_project(proj, enforce_min_4min=False)["valid"] is True

    nar_wav, durations = synthesize_longform_narration(cfg, proj, paths.audio_out_dir / "mini_16x9", preferred_provider="sapi")
    assert nar_wav.is_file()

    w, h, fps = 1280, 720, 24
    c1 = renders_dir = paths.renders_out_dir / "mini_16x9"
    rem_mp4 = renders_dir / "beat_001.mp4"
    rem_png = renders_dir / "beat_001.png"
    props = beat_to_remotion_props(beats[0], width=w, height=h, fps=fps, duration_sec=durations[1])
    render_remotion_clip(cfg, props, rem_mp4, renders_dir / "beat_001.json", still_out_png=rem_png)
    assert rem_mp4.is_file() and rem_png.is_file()

    bl_mp4 = renders_dir / "beat_002.mp4"
    bl_png = renders_dir / "beat_002.png"
    render_blender_16x9_clip(
        cfg, beats[1], bl_mp4, renders_dir / "beat_002.json", width=w, height=h, fps=fps, samples=4, duration_sec=durations[2], still_preview_path=bl_png
    )
    assert bl_mp4.is_file() and bl_png.is_file()

    ass_p = generate_longform_ass(proj, durations, paths.previews_out_dir / "mini.ass", width=w, height=h)
    out_mp4 = paths.previews_out_dir / "mini_16x9.mp4"
    assemble_longform_video(
        cfg, proj, [rem_mp4, bl_mp4], [durations[1], durations[2]], nar_wav, out_mp4, width=w, height=h, fps=fps, captions_ass=ass_p
    )
    qc = probe_longform_video(cfg, out_mp4, expected_w=w, expected_h=h)
    assert qc["passed"] is True and qc["width"] == 1280 and qc["height"] == 720

    sheet = build_contact_sheet_16x9([rem_png, bl_png], paths.previews_out_dir / "sheet.png")
    assert sheet.is_file()
