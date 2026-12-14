"""Stage B: Gated, resumable 1080x1920 @ 30 FPS scene-by-scene final MP4 render."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from core.animation_engine.sequencer import build_shot_render_job
from core.character_engine.registry import CharacterRegistry
from core.config_loader import StudioConfig
from core.rendering_engine.blender_runner import run_blender_shot_job
from core.rendering_engine.captions import generate_ass_captions, generate_subscribe_badge
from core.rendering_engine.preview_pipeline import apply_shot_post_fx
from core.shot_engine.models import ShotList
from core.story_engine.models import StoryScript


def _is_video_valid(ffprobe_exe: str, video_path: Path) -> bool:
    if not video_path.is_file() or video_path.stat().st_size == 0:
        return False
    proc = subprocess.run(
        [
            ffprobe_exe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,nb_frames",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    if proc.returncode != 0:
        return False
    try:
        data = json.loads(proc.stdout)
        return bool(data.get("streams"))
    except json.JSONDecodeError:
        return False


def _create_thumbnail(
    frame_png: Path,
    out_png: Path,
    title: str,
    rule_text: str,
) -> Path:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(frame_png) as img:
        thumb = img.convert("RGB").resize((1080, 1920), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(thumb)
    font = ImageFont.load_default()
    draw.rectangle([40, 80, 1040, 320], fill=(16, 20, 32), outline=(255, 204, 40), width=6)
    draw.text((70, 115), title[:48].upper(), fill=(255, 220, 70), font=font)
    draw.text((70, 175), rule_text[:68], fill=(255, 255, 255), font=font)
    thumb.save(out_png, format="PNG")
    return out_png


def run_final_render_pipeline(
    config: StudioConfig,
    story_id: str,
    approve_preview: bool = False,
    max_shots_limit: int | None = None,
) -> dict[str, Any]:
    """Render 1080x1920 @ 30 FPS scene-by-scene with checkpoints after explicit preview approval."""
    if not config.ffmpeg_executable or not config.ffprobe_executable:
        raise RuntimeError("FFmpeg and FFprobe are required.")

    story_dir = config.paths.stories_dir / story_id
    approval_file = story_dir / "approval.json"
    if not approval_file.is_file():
        raise RuntimeError("Preview has not been generated yet. Run '--stage preview' first.")

    approval_data = json.loads(approval_file.read_text(encoding="utf-8"))
    if approve_preview:
        approval_data["preview_approved"] = True
        approval_file.write_text(json.dumps(approval_data, indent=2), encoding="utf-8")

    if not approval_data.get("preview_approved", False):
        raise PermissionError(
            "Final render blocked: preview has not been explicitly approved. "
            "Inspect the 480x854 preview and pass '--approve-preview' after user approval."
        )

    script = StoryScript.from_dict(json.loads((story_dir / "script.json").read_text(encoding="utf-8")))
    shot_list = ShotList.from_dict(json.loads((story_dir / "shot_list.json").read_text(encoding="utf-8")))
    char_reg = CharacterRegistry(config.paths.characters_dir)
    cast = char_reg.ensure_script_cast(script)

    audio_story_dir = config.paths.audio_out_dir / story_id
    narration_wav = audio_story_dir / f"{story_id}_narration.wav"
    mixed_wav = audio_story_dir / f"{story_id}_mixed.wav"
    if not mixed_wav.is_file():
        raise FileNotFoundError(f"Mixed audio WAV not found: {mixed_wav}")

    final_cfg = config.studio.get("video", {}).get("final", {})
    fw = int(final_cfg.get("width", 1080))
    fh = int(final_cfg.get("height", 1920))
    ffps = int(final_cfg.get("fps", 30))
    samples = int(config.studio.get("blender", {}).get("eevee_samples_final", 32))

    shots_dir = config.paths.renders_out_dir / story_id / "final_shots"
    jobs_dir = config.paths.renders_out_dir / story_id / "final_jobs"
    state_file = config.paths.renders_out_dir / story_id / "render_state.json"
    shots_dir.mkdir(parents=True, exist_ok=True)

    state = (
        json.loads(state_file.read_text(encoding="utf-8"))
        if state_file.is_file()
        else {"story_id": story_id, "completed_shots": []}
    )

    target_shots = shot_list.shots[:max_shots_limit] if max_shots_limit else shot_list.shots
    shot_clips: list[Path] = []
    for shot in target_shots:
        clip_path = shots_dir / f"shot_{shot.shot_number:03d}.mp4"
        if not _is_video_valid(config.ffprobe_executable, clip_path):
            job = build_shot_render_job(
                shot=shot,
                cast=cast,
                output_path=clip_path,
                fps=ffps,
                width=fw,
                height=fh,
                eevee_samples=samples,
                render_mode="video",
                audio_wav_path=narration_wav,
                story_rule_banner=script.idea.rule_exact_wording if len(script.idea.rule_exact_wording) <= 52 else (script.idea.town_name + ": " + script.idea.strange_rule[:42]),
            )
            run_blender_shot_job(config, job, jobs_dir / f"shot_{shot.shot_number:03d}.json", timeout_sec=600)
            apply_shot_post_fx(config.ffmpeg_executable, clip_path, shot)
            if shot.shot_number not in state["completed_shots"]:
                state["completed_shots"].append(shot.shot_number)
                state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        shot_clips.append(clip_path)

    concat_txt = shots_dir / "final_concat.txt"
    concat_txt.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in shot_clips) + "\n",
        encoding="utf-8",
    )

    captions_ass = config.paths.final_videos_dir / f"{story_id}.ass"
    is_ref_style = story_id == "fourth_floor_library"
    generate_ass_captions(
        shot_list,
        captions_ass,
        width=fw,
        height=fh,
        show_top_title=not is_ref_style,
        words_per_chunk=1 if is_ref_style else 2,
        center_reference_style=is_ref_style,
    )
    escaped_ass = captions_ass.resolve().as_posix().replace(":", "\\:")

    subscribe_badge_png = config.paths.final_videos_dir / f"{story_id}_subscribe_badge.png"
    generate_subscribe_badge(subscribe_badge_png, video_width=fw)
    outro_t = max(8.0, round(shot_list.total_duration_sec - 5.0, 2))
    fc = (
        f"[0:v]scale={fw}:{fh},fps={ffps},eq=saturation=1.18:contrast=1.06:brightness=0.02,ass='{escaped_ass}'[base];"
        f"[base][2:v]overlay=x=(W-w)/2:y=H*0.065:shortest=1:enable='between(t,2.0,6.2)+gte(t,{outro_t})',format=yuv420p[vout]"
    )

    final_mp4 = config.paths.final_videos_dir / f"{story_id}.mp4"
    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        config.ffmpeg_executable,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_txt),
        "-i",
        str(mixed_wav),
        "-loop",
        "1",
        "-i",
        str(subscribe_badge_png),
        "-filter_complex",
        fc,
        "-map",
        "[vout]",
        "-map",
        "1:a",
        "-c:v",
        str(final_cfg.get("video_codec", "libx264")),
        "-crf",
        str(final_cfg.get("crf", 20)),
        "-preset",
        str(final_cfg.get("preset", "medium")),
        "-c:a",
        str(final_cfg.get("audio_codec", "aac")),
        "-b:a",
        str(final_cfg.get("audio_bitrate", "192k")),
        "-movflags",
        "+faststart",
        "-shortest",
        str(final_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600, check=False)
    if proc.returncode != 0 or not final_mp4.is_file():
        raise RuntimeError(f"Final FFmpeg export failed: {proc.stderr[-600:]}")

    thumb_src = config.paths.renders_out_dir / story_id / "preview_frames" / "shot_001.png"
    thumb_out = config.paths.thumbnails_out_dir / f"{story_id}.png"
    if thumb_src.is_file():
        _create_thumbnail(thumb_src, thumb_out, script.idea.story_title, script.idea.strange_rule)

    return {
        "story_id": story_id,
        "status": "FINAL_RENDER_COMPLETE",
        "final_video": str(final_mp4),
        "thumbnail": str(thumb_out) if thumb_out.is_file() else None,
        "shots_rendered": len(shot_clips),
        "render_state": str(state_file),
    }
