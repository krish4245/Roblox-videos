"""Stage A: 480x854 Preview, Storyboard, Audio Mix, and Explicit User Approval Gate."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from core.animation_engine.sequencer import build_shot_render_job
from core.asset_engine.library import AssetLibrary
from core.audio_engine.mixer import build_story_audio_mix
from core.character_engine.registry import CharacterRegistry
from core.config_loader import StudioConfig
from core.rendering_engine.blender_runner import is_image_blank, run_blender_shot_job
from core.rendering_engine.captions import generate_ass_captions
from core.shot_engine.planner import build_shot_list, save_shot_list
from core.shot_engine.storyboard import generate_storyboard_contact_sheet
from core.story_engine.models import StoryIdea, StoryScript
from core.story_engine.script_writer import save_story_script, write_story_script
from core.system_inspector import estimate_render_requirements
from core.voice_engine.narrator import synthesize_story_narration


def _assemble_animated_preview_video(
    ffmpeg_exe: str,
    shot_clips: list[Path],
    audio_wav: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    captions_ass: Path | None = None,
) -> Path:
    """Concatenate animated Blender preview clips, burn viral ASS captions, and mux audio."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    concat_file = out_mp4.with_suffix(".concat.txt")
    concat_file.write_text(
        "\n".join(f"file '{clip.resolve().as_posix()}'" for clip in shot_clips) + "\n",
        encoding="utf-8",
    )

    vf_chain = f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},eq=saturation=1.18:contrast=1.06:brightness=0.02"
    if captions_ass is not None and captions_ass.is_file():
        escaped = captions_ass.resolve().as_posix().replace(":", "\\:")
        vf_chain += f",ass='{escaped}'"
    vf_chain += ",format=yuv420p"

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file),
        "-i",
        str(audio_wav),
        "-vf",
        vf_chain,
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "26",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
    if proc.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"FFmpeg animated preview assembly failed: {proc.stderr[-600:]}")
    return out_mp4


def _assemble_preview_video(
    ffmpeg_exe: str,
    shot_frames: list[tuple[Path, float]],
    audio_wav: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    captions_ass: Path | None = None,
) -> Path:
    """Assemble 480x854 preview video with optional burned-in ASS captions and full audio mix."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    concat_file = out_mp4.with_suffix(".concat.txt")
    lines: list[str] = []
    for frame_path, dur in shot_frames:
        lines.append(f"file '{frame_path.resolve().as_posix()}'")
        lines.append(f"duration {dur:.3f}")
    if shot_frames:
        lines.append(f"file '{shot_frames[-1][0].resolve().as_posix()}'")
    concat_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    vf_chain = f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2"
    if captions_ass is not None and captions_ass.is_file():
        escaped = captions_ass.resolve().as_posix().replace(":", "\\:")
        vf_chain += f",ass='{escaped}'"
    vf_chain += ",format=yuv420p"

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file),
        "-i",
        str(audio_wav),
        "-vf",
        vf_chain,
        "-r",
        str(fps),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "28",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
    if proc.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"FFmpeg preview assembly failed: {proc.stderr[-600:]}")
    return out_mp4


def run_preview_pipeline(
    config: StudioConfig,
    story_id: str,
    voice_provider: str | None = None,
    force_rerender: bool = False,
) -> dict[str, Any]:
    """Run all Stage-A steps up to 480x854 preview and await explicit user approval."""
    if not config.ffmpeg_executable:
        raise RuntimeError("FFmpeg is missing.")
    if not config.blender_executable:
        raise RuntimeError("Blender is missing.")

    story_dir = config.paths.stories_dir / story_id
    idea_file = story_dir / "approved_idea.json"
    if not idea_file.is_file():
        raise FileNotFoundError(f"Approved idea not found: {idea_file}")

    raw_idea = json.loads(idea_file.read_text(encoding="utf-8"))["idea"]
    idea = StoryIdea.from_dict(raw_idea)

    # 1. Script generation (reuse existing script.json if user edited it, unless missing)
    script_file = story_dir / "script.json"
    if script_file.is_file() and not force_rerender:
        script = StoryScript.from_dict(json.loads(script_file.read_text(encoding="utf-8")))
    else:
        script = write_story_script(story_id, idea)
        save_story_script(script, story_dir, config.paths.scripts_out_dir)

    if not script.validation_report.get("valid", False):
        raise ValueError(f"Script validation failed: {script.validation_report.get('issues')}")

    # 2. Persistent Characters & Reusable Asset Manifest
    char_reg = CharacterRegistry(config.paths.characters_dir)
    cast = char_reg.ensure_script_cast(script)

    asset_lib = AssetLibrary(config.paths.environments_dir, config.paths.props_dir)
    asset_lib.ensure_baseline_library()
    manifest = asset_lib.resolve_story_assets(script)
    (story_dir / "asset_manifest.json").write_text(json.dumps(manifest.to_dict(), indent=2), encoding="utf-8")

    # 3. Synthesize Narration & Mix Audio
    audio_story_dir = config.paths.audio_out_dir / story_id
    narration_wav, line_durations, _ = synthesize_story_narration(
        config=config,
        script=script,
        out_dir=audio_story_dir,
        preferred_provider=voice_provider,
    )

    # 4. Plan 60-90 Shots aligned to actual narration line durations
    shot_cfg = config.studio.get("shots", {})
    shot_list = build_shot_list(
        script=script,
        target_min_shots=int(shot_cfg.get("min_shots", 60)),
        target_max_shots=int(shot_cfg.get("max_shots", 90)),
        line_durations=line_durations,
    )
    save_shot_list(shot_list, story_dir, config.paths.previews_out_dir)

    mixed_wav = audio_story_dir / f"{story_id}_mixed.wav"
    build_story_audio_mix(config, shot_list, narration_wav, mixed_wav)

    # 5. Render 480x854 Animated Eevee Shot Clips + Storyboard Keyframes (Resumable)
    prev_cfg = config.studio.get("video", {}).get("preview", {})
    pw = int(prev_cfg.get("width", 480))
    ph = int(prev_cfg.get("height", 854))
    pfps = int(prev_cfg.get("fps", 12))
    samples = int(config.studio.get("blender", {}).get("eevee_samples_preview", 6))

    frames_dir = config.paths.renders_out_dir / story_id / "preview_frames"
    clips_dir = config.paths.renders_out_dir / story_id / "preview_shots"
    jobs_dir = config.paths.renders_out_dir / story_id / "preview_jobs"
    frames_dir.mkdir(parents=True, exist_ok=True)
    clips_dir.mkdir(parents=True, exist_ok=True)

    shot_clips: list[Path] = []
    for shot in shot_list.shots:
        frame_path = frames_dir / f"shot_{shot.shot_number:03d}.png"
        clip_path = clips_dir / f"shot_{shot.shot_number:03d}.mp4"
        clip_ready = clip_path.is_file() and clip_path.stat().st_size > 2000
        if force_rerender or not clip_ready or is_image_blank(frame_path):
            job = build_shot_render_job(
                shot=shot,
                cast=cast,
                output_path=clip_path,
                fps=pfps,
                width=pw,
                height=ph,
                eevee_samples=samples,
                render_mode="video",
                audio_wav_path=narration_wav,
                story_rule_banner=idea.rule_exact_wording if len(idea.rule_exact_wording) <= 52 else (idea.town_name + ": " + idea.strange_rule[:42]),
            )
            job["still_preview_path"] = str(frame_path)
            run_blender_shot_job(config, job, jobs_dir / f"shot_{shot.shot_number:03d}.json", timeout_sec=300)
            if is_image_blank(frame_path):
                raise RuntimeError(f"Preview frame {shot.shot_number} rendered blank: {frame_path}")
        shot_clips.append(clip_path)

    # 6. Generate Storyboard Contact Sheet with Real Rendered Frames
    storyboard_path = config.paths.previews_out_dir / f"{story_id}_storyboard.png"
    generate_storyboard_contact_sheet(
        shot_list=shot_list,
        output_path=storyboard_path,
        rendered_frames_dir=frames_dir,
        columns=int(shot_cfg.get("storyboard_columns", 5)),
        cell_w=int(shot_cfg.get("storyboard_thumb_width", 240)),
        cell_h=int(shot_cfg.get("storyboard_thumb_height", 427)),
    )

    # 7. Generate Viral Roblox Captions & Assemble Animated 480x854 Preview MP4
    captions_ass = config.paths.previews_out_dir / f"{story_id}_preview.ass"
    generate_ass_captions(shot_list, captions_ass, width=pw, height=ph)
    preview_mp4 = config.paths.previews_out_dir / f"{story_id}_preview.mp4"
    _assemble_animated_preview_video(
        ffmpeg_exe=config.ffmpeg_executable,
        shot_clips=shot_clips,
        audio_wav=mixed_wav,
        out_mp4=preview_mp4,
        width=pw,
        height=ph,
        fps=pfps,
        captions_ass=captions_ass,
    )

    # Mark preview ready, awaiting explicit approval
    approval_file = story_dir / "approval.json"
    approval_file.write_text(
        json.dumps({"story_id": story_id, "preview_ready": True, "preview_approved": False}, indent=2),
        encoding="utf-8",
    )

    final_cfg = config.studio.get("video", {}).get("final", {})
    est = estimate_render_requirements(
        num_shots=shot_list.total_shots,
        width=int(final_cfg.get("width", 1080)),
        height=int(final_cfg.get("height", 1920)),
        fps=int(final_cfg.get("fps", 30)),
        duration_sec=shot_list.total_duration_sec,
    )

    return {
        "story_id": story_id,
        "status": "PREVIEW_READY_AWAITING_APPROVAL",
        "script_path": str(script_file),
        "shot_list_path": str(story_dir / "shot_list.json"),
        "storyboard_path": str(storyboard_path),
        "narration_wav": str(narration_wav),
        "mixed_audio_wav": str(mixed_wav),
        "preview_video": str(preview_mp4),
        "total_shots": shot_list.total_shots,
        "total_duration_sec": shot_list.total_duration_sec,
        "final_render_estimates": est,
    }
