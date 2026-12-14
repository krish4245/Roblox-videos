"""Automated quality control checking story logic, assets, continuity, blanks, and AV specs."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat

from core.asset_engine.library import AssetLibrary
from core.character_engine.registry import CharacterRegistry
from core.config_loader import StudioConfig
from core.rendering_engine.blender_runner import is_image_blank
from core.shot_engine.models import ShotList
from core.story_engine.loophole_validator import validate_story_script
from core.story_engine.models import StoryScript


def _probe_video_and_audio(
    ffmpeg_exe: str,
    ffprobe_exe: str,
    video_path: Path,
) -> dict[str, Any]:
    probe_cmd = [
        ffprobe_exe,
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,r_frame_rate,duration",
        "-show_entries",
        "format=duration,size",
        "-of",
        "json",
        str(video_path),
    ]
    p1 = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=30, check=False)
    if p1.returncode != 0:
        return {"ok": False, "error": p1.stderr}
    info = json.loads(p1.stdout)
    streams = info.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    vol_cmd = [
        ffmpeg_exe,
        "-i",
        str(video_path),
        "-af",
        "volumedetect",
        "-f",
        "null",
        "-",
    ]
    p2 = subprocess.run(vol_cmd, capture_output=True, text=True, timeout=60, check=False)
    mean_db = None
    m = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", p2.stderr)
    if m:
        mean_db = float(m.group(1))

    return {
        "ok": v_stream is not None and a_stream is not None,
        "video": v_stream,
        "audio": a_stream,
        "format": info.get("format", {}),
        "mean_volume_db": mean_db,
    }


def run_quality_control(
    config: StudioConfig,
    story_id: str,
    target_stage: str = "preview",
) -> dict[str, Any]:
    """Run all automated QC checks and return structured pass/fail report."""
    story_dir = config.paths.stories_dir / story_id
    script = StoryScript.from_dict(json.loads((story_dir / "script.json").read_text(encoding="utf-8")))
    shot_list = ShotList.from_dict(json.loads((story_dir / "shot_list.json").read_text(encoding="utf-8")))

    checks: dict[str, dict[str, Any]] = {}

    # 1-3. Hook, 7 beats, and loophole validity
    val = validate_story_script(script)
    checks["story_structure_and_loophole"] = {
        "passed": bool(val["valid"]),
        "detail": f"Beats={val['beats_found']}, Words={val['total_words']}, Issues={val['issues']}",
    }

    # 4. Character consistency
    char_reg = CharacterRegistry(config.paths.characters_dir)
    missing_chars = [
        c for shot in shot_list.shots for c in shot.characters if char_reg.load(c) is None
    ]
    checks["character_consistency"] = {
        "passed": len(missing_chars) == 0,
        "detail": "All shot characters persisted in registry." if not missing_chars else f"Missing: {set(missing_chars)}",
    }

    # 5. Asset completeness
    asset_lib = AssetLibrary(config.paths.environments_dir, config.paths.props_dir)
    missing_assets: list[str] = []
    for shot in shot_list.shots:
        if not asset_lib.exists("environment", shot.environment):
            missing_assets.append(f"env:{shot.environment}")
        for prop in shot.props:
            if not asset_lib.exists("prop", prop):
                missing_assets.append(f"prop:{prop}")
    checks["missing_assets"] = {
        "passed": len(missing_assets) == 0,
        "detail": "Zero missing assets." if not missing_assets else f"Missing: {sorted(set(missing_assets))}",
    }

    # 6. Shots match narration & pacing count (30-55 for 60s Shorts, 60-90 for 2-3m stories)
    shot_cfg = config.studio.get("shots", {})
    is_short = shot_list.total_duration_sec <= 80.0 or len(script.lines) < 20
    min_s = 30 if is_short else int(shot_cfg.get("min_shots", 60))
    max_s = 55 if is_short else int(shot_cfg.get("max_shots", 90))
    empty_shot_nar = [s.shot_number for s in shot_list.shots if not s.narration_text.strip() or not s.visual_description.strip()]
    checks["shots_match_narration"] = {
        "passed": (min_s <= shot_list.total_shots <= max_s) and len(empty_shot_nar) == 0,
        "detail": f"Shot count={shot_list.total_shots} (target {min_s}-{max_s}), Empty shots={empty_shot_nar}",
    }

    # 7. Blank / broken preview frames
    frames_dir = config.paths.renders_out_dir / story_id / "preview_frames"
    blank_frames = [
        s.shot_number
        for s in shot_list.shots
        if is_image_blank(frames_dir / f"shot_{s.shot_number:03d}.png")
    ]
    checks["no_blank_or_broken_shots"] = {
        "passed": len(blank_frames) == 0,
        "detail": "All shot frames non-blank." if not blank_frames else f"Blank/missing shots: {blank_frames[:10]}",
    }

    # 7b. Animation richness QC (camera movement, coordinated object/env interactions)
    static_cams = [
        s.shot_number for s in shot_list.shots if not s.camera_movement or s.camera_movement == "static"
    ]
    interactive_env_shots = sum(1 for s in shot_list.shots if getattr(s, "env_actions", []))
    transformed_shots = sum(1 for s in shot_list.shots if getattr(s, "body_states", {}))
    checks["animation_richness"] = {
        "passed": len(static_cams) == 0,
        "detail": (
            f"All {shot_list.total_shots} shots have active camera movement; "
            f"env_action_shots={interactive_env_shots}, transformation_shots={transformed_shots}"
        ),
    }

    # 8. Video resolution, aspect ratio, audio sync & audibility
    video_path = (
        config.paths.final_videos_dir / f"{story_id}.mp4"
        if target_stage == "final"
        else config.paths.previews_out_dir / f"{story_id}_preview.mp4"
    )
    expected_w, expected_h = (1080, 1920) if target_stage == "final" else (480, 854)

    if not config.ffmpeg_executable or not config.ffprobe_executable or not video_path.is_file():
        checks["video_specs_and_audio"] = {
            "passed": False,
            "detail": f"Video file or FFmpeg missing: {video_path}",
        }
    else:
        av = _probe_video_and_audio(config.ffmpeg_executable, config.ffprobe_executable, video_path)
        v = av.get("video") or {}
        fmt = av.get("format") or {}
        w = int(v.get("width", 0))
        h = int(v.get("height", 0))
        vid_dur = float(fmt.get("duration") or v.get("duration") or 0.0)
        dur_ok = abs(vid_dur - shot_list.total_duration_sec) <= 2.5
        mean_db = av.get("mean_volume_db")
        audible = mean_db is not None and mean_db > -55.0
        dims_ok = (w == expected_w and h == expected_h)
        checks["video_specs_and_audio"] = {
            "passed": bool(av.get("ok")) and dims_ok and audible and dur_ok,
            "detail": f"Res={w}x{h} (expected {expected_w}x{expected_h}), Dur={vid_dur:.2f}s (shot_list={shot_list.total_duration_sec:.2f}s), MeanAudio={mean_db} dB",
        }

    all_passed = all(c["passed"] for c in checks.values())
    report = {
        "story_id": story_id,
        "stage": target_stage,
        "passed": all_passed,
        "checks": checks,
    }
    out_json = config.paths.output_dir / f"{story_id}_{target_stage}_qc.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def check_temporal_motion(start_png: Path, mid_png: Path, end_png: Path, min_mean_diff: float = 1.5) -> dict[str, Any]:
    """Compare start/mid/end frames of a shot to confirm genuine motion (no static slideshow)."""
    for p in (start_png, mid_png, end_png):
        if not p.is_file() or is_image_blank(p):
            return {"passed": False, "detail": f"Missing or blank check frame: {p}"}
    with Image.open(start_png) as a, Image.open(mid_png) as b, Image.open(end_png) as c:
        ra, rb, rc = a.convert("RGB"), b.convert("RGB"), c.convert("RGB")
        diff_sm = sum(ImageStat.Stat(ImageChops.difference(ra, rb)).mean) / 3.0
        diff_me = sum(ImageStat.Stat(ImageChops.difference(rb, rc)).mean) / 3.0
        diff_se = sum(ImageStat.Stat(ImageChops.difference(ra, rc)).mean) / 3.0
    passed = diff_sm >= min_mean_diff and diff_me >= min_mean_diff
    return {
        "passed": passed,
        "diff_start_mid": round(diff_sm, 2),
        "diff_mid_end": round(diff_me, 2),
        "diff_start_end": round(diff_se, 2),
        "detail": f"start->mid={diff_sm:.2f}, mid->end={diff_me:.2f}, start->end={diff_se:.2f}",
    }
