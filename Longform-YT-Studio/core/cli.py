"""CLI for Longform-YT-Studio (16:9 4+ min Explainers & Short Movies, isolated from Shorts)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from core.cinema_engine.blender_16x9 import render_blender_16x9_clip
from core.config_loader import load_longform_config
from core.editing_engine.timeline_assembler import (
    assemble_longform_video,
    build_contact_sheet_16x9,
    generate_longform_ass,
    probe_longform_video,
)
from core.motion_engine.remotion_builder import beat_to_remotion_props, render_remotion_clip
from core.story_engine.architect import LongformProject, generate_longform_blueprint, save_longform_project
from core.voice_engine.narrator import synthesize_longform_narration


def cmd_setup_check(_args: argparse.Namespace) -> int:
    cfg = load_longform_config()
    luts = [p.name for p in sorted(cfg.paths.luts_dir.glob("*.cube"))]
    report = {
        "studio_root": str(cfg.paths.root),
        "aspect_ratio": cfg.studio.get("studio", {}).get("aspect_ratio"),
        "node": cfg.node_executable,
        "npx": cfg.npx_executable,
        "blender": cfg.blender_executable,
        "ffmpeg": cfg.ffmpeg_executable,
        "ffprobe": cfg.ffprobe_executable,
        "remotion_node_modules": (cfg.paths.remotion_dir / "node_modules").is_dir(),
        "luts_available": luts,
        "ready": all([cfg.npx_executable, cfg.blender_executable, cfg.ffmpeg_executable, (cfg.paths.remotion_dir / "node_modules").is_dir()]),
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ready"] else 1


def cmd_plan_longform(args: argparse.Namespace) -> int:
    cfg = load_longform_config()
    proj = generate_longform_blueprint(
        project_id=args.project_id,
        title=args.title,
        topic=args.topic,
        genre=args.genre,
        target_duration_sec=args.duration,
    )
    bp = save_longform_project(proj, cfg.paths.projects_dir)
    print(json.dumps({"blueprint_path": str(bp), "validation": proj.validation_report}, indent=2))
    return 0 if proj.validation_report.get("valid") else 1


def cmd_render_longform(args: argparse.Namespace) -> int:
    cfg = load_longform_config()
    if args.stage == "final" and not args.approve_preview:
        raise RuntimeError("Final 1920x1080 export requires explicit --approve-preview confirmation.")

    bp_path = cfg.paths.projects_dir / args.project_id / "blueprint.json"
    proj = LongformProject.from_dict(json.loads(bp_path.read_text(encoding="utf-8")))
    beats = proj.beats[: args.max_beats] if args.max_beats else proj.beats
    active_proj = LongformProject(
        project_id=proj.project_id,
        title=proj.title,
        thumbnail_hook_text=proj.thumbnail_hook_text,
        genre=proj.genre,
        aspect_ratio=proj.aspect_ratio,
        target_duration_sec=proj.target_duration_sec,
        lut_name=proj.lut_name,
        beats=beats,
        total_words=sum(len(b.narration_text.split()) for b in beats),
        validation_report=proj.validation_report,
    )

    audio_dir = cfg.paths.audio_out_dir / args.project_id
    nar_wav, durations = synthesize_longform_narration(cfg, active_proj, audio_dir, preferred_provider=args.voice_provider)

    v_cfg = cfg.studio["video"][args.stage]
    w, h, fps, crf = int(v_cfg["width"]), int(v_cfg["height"]), int(v_cfg["fps"]), int(v_cfg["crf"])
    samples = int(cfg.studio["blender"]["eevee_samples_preview" if args.stage == "preview" else "eevee_samples_final"])

    renders_dir = cfg.paths.renders_out_dir / args.project_id / args.stage
    clips: list[Path] = []
    clip_durs: list[float] = []
    stills: list[Path] = []

    for beat in beats:
        dur = float(durations.get(beat.beat_number, beat.estimated_duration_sec))
        clip_p = renders_dir / f"beat_{beat.beat_number:03d}.mp4"
        still_p = renders_dir / f"beat_{beat.beat_number:03d}.png"
        if args.force or not (clip_p.is_file() and clip_p.stat().st_size > 2000):
            if beat.visual_mode == "blender_3d":
                render_blender_16x9_clip(
                    cfg,
                    beat,
                    clip_p,
                    renders_dir / f"beat_{beat.beat_number:03d}_blender.json",
                    width=w,
                    height=h,
                    fps=fps,
                    samples=samples,
                    duration_sec=dur,
                    still_preview_path=still_p,
                )
            else:
                props = beat_to_remotion_props(beat, width=w, height=h, fps=fps, duration_sec=dur)
                render_remotion_clip(
                    cfg,
                    props,
                    clip_p,
                    renders_dir / f"beat_{beat.beat_number:03d}_remotion.json",
                    still_out_png=still_p,
                    crf=crf,
                )
        clips.append(clip_p)
        clip_durs.append(dur)
        if still_p.is_file():
            stills.append(still_p)

    ass_path = cfg.paths.previews_out_dir / f"{args.project_id}_{args.stage}.ass"
    if cfg.studio.get("editing", {}).get("burn_subtitles", True):
        generate_longform_ass(active_proj, durations, ass_path, width=w, height=h)
    else:
        ass_path = None

    out_dir = cfg.paths.previews_out_dir if args.stage == "preview" else cfg.paths.final_videos_dir
    out_mp4 = out_dir / f"{args.project_id}_{args.stage}.mp4"
    assemble_longform_video(
        cfg,
        active_proj,
        clips,
        clip_durs,
        nar_wav,
        out_mp4,
        width=w,
        height=h,
        fps=fps,
        crf=crf,
        captions_ass=ass_path,
    )

    sheet_p = cfg.paths.previews_out_dir / f"{args.project_id}_contact_sheet.png"
    if stills:
        build_contact_sheet_16x9(stills, sheet_p)

    qc = probe_longform_video(cfg, out_mp4, expected_w=w, expected_h=h)
    print(json.dumps({"output_mp4": str(out_mp4), "contact_sheet": str(sheet_p) if stills else None, "qc": qc}, indent=2))
    return 0 if qc.get("passed") else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="longform-cli", description="Longform-YT-Studio 16:9 CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_chk = sub.add_parser("setup-check")
    p_chk.set_defaults(func=cmd_setup_check)

    p_plan = sub.add_parser("plan-longform")
    p_plan.add_argument("--project-id", required=True)
    p_plan.add_argument("--title", required=True)
    p_plan.add_argument("--topic", required=True)
    p_plan.add_argument("--genre", default="explainer")
    p_plan.add_argument("--duration", type=float, default=260.0)
    p_plan.set_defaults(func=cmd_plan_longform)

    p_ren = sub.add_parser("render-longform")
    p_ren.add_argument("--project-id", required=True)
    p_ren.add_argument("--stage", choices=["preview", "final"], default="preview")
    p_ren.add_argument("--approve-preview", action="store_true")
    p_ren.add_argument("--voice-provider", default=None)
    p_ren.add_argument("--max-beats", type=int, default=None)
    p_ren.add_argument("--force", action="store_true")
    p_ren.set_defaults(func=cmd_render_longform)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
