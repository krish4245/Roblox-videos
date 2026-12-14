"""Render and assemble the 16:9 Live Title Explainer video (1280x720 preview or 1920x1080 final)."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

PROJ_DIR = Path(__file__).resolve().parent
STUDIO_ROOT = PROJ_DIR.parents[1]
if str(STUDIO_ROOT) not in sys.path:
    sys.path.insert(0, str(STUDIO_ROOT))

from core.config_loader import load_longform_config  # noqa: E402
from core.editing_engine.timeline_assembler import build_contact_sheet_16x9, probe_longform_video  # noqa: E402


def render_remotion_explainer(
    npx_exe: str,
    remotion_dir: Path,
    timeline: dict[str, Any],
    out_video_only: Path,
    width: int,
    height: int,
    crf: int,
    alex_folder: str = "alex_live_title",
) -> Path:
    out_video_only.parent.mkdir(parents=True, exist_ok=True)
    props_path = PROJ_DIR / "renders" / f"remotion_props_{width}x{height}.json"
    props = {
        "scenes": [
            {
                "index": s["index"],
                "scene_id": s["scene_id"],
                "title": s["title"],
                "start_sec": s["start_sec"],
                "duration_sec": s["duration_sec"],
                "frames": s["frames"],
                "lead_pad_sec": s["lead_pad_sec"],
                "speech_dur_sec": s["speech_dur_sec"],
                "gesture": s["gesture"],
                "expression": s["expression"],
            }
            for s in timeline["scenes"]
        ],
        "totalFrames": int(timeline["total_frames"]),
        "fps": int(timeline["fps"]),
        "width": width,
        "height": height,
        "showAlex": True,
        "alexFolder": alex_folder,
    }
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    env = os.environ.copy()
    node_dir = str(Path(npx_exe).parent)
    if node_dir not in env.get("PATH", ""):
        env["PATH"] = f"{node_dir}{os.pathsep}{env.get('PATH', '')}"

    cmd = [
        npx_exe,
        "remotion",
        "render",
        "src/index.ts",
        "LiveTitleExplainer",
        str(out_video_only.resolve()),
        f"--props={props_path.resolve()}",
        "--concurrency=4",
        "--image-format=jpeg",
        "--codec=h264",
        f"--crf={crf}",
        "--overwrite",
    ]
    proc = subprocess.run(cmd, cwd=str(remotion_dir), env=env, capture_output=True, text=True, check=False, timeout=900)
    if proc.returncode != 0 or not out_video_only.is_file():
        raise RuntimeError(f"Remotion render failed (rc={proc.returncode}): {proc.stderr[-800:] or proc.stdout[-800:]}")
    return out_video_only


def master_audio_and_subtitles(
    cfg: Any,
    video_only_mp4: Path,
    final_mp4: Path,
    width: int,
    height: int,
    fps: int,
    crf: int,
) -> dict[str, Any]:
    ffmpeg_exe = cfg.ffmpeg_executable
    audio_dir = PROJ_DIR / "audio"
    voice_wav = audio_dir / "voice_master.wav"
    bgm_wav = audio_dir / "bgm_master.wav"
    sfx_wav = audio_dir / "sfx_master.wav"
    ass_rel = "projects/live_title_explainer/subtitles.ass"

    vf = (
        f"[0:v]scale={width}:{height}:flags=lanczos,fps={fps},setsar=1,"
        f"ass=filename='{ass_rel}',fade=t=in:st=0:d=0.35[v_out]"
    )
    af = (
        "[1:a]volume=1.0,asplit=2[v_sc][v_mix];"
        "[2:a]volume=0.85[bgm_raw];"
        "[bgm_raw][v_sc]sidechaincompress=threshold=0.05:ratio=3.2:attack=25:release=320[bgm_ducked];"
        "[3:a]volume=0.95[sfx];"
        "[v_mix][bgm_ducked][sfx]amix=inputs=3:duration=first:normalize=0,"
        "loudnorm=I=-14.0:TP=-1.0:LRA=9[a_out]"
    )

    final_mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(video_only_mp4),
            "-i",
            str(voice_wav),
            "-i",
            str(bgm_wav),
            "-i",
            str(sfx_wav),
            "-filter_complex",
            f"{vf};{af}",
            "-map",
            "[v_out]",
            "-map",
            "[a_out]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(final_mp4),
        ],
        cwd=str(STUDIO_ROOT),
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    if proc.returncode != 0 or not final_mp4.is_file():
        raise RuntimeError(f"FFmpeg master failed: {proc.stderr[-800:]}")

    probe = probe_longform_video(cfg, final_mp4, width, height)
    stills_dir = PROJ_DIR / "renders" / f"qc_{width}x{height}"
    stills_dir.mkdir(parents=True, exist_ok=True)
    duration = float(probe.get("duration_sec", 80.0))
    frame_paths: list[Path] = []
    for idx, frac in enumerate((0.04, 0.14, 0.34, 0.56, 0.78, 0.94), start=1):
        ts = max(0.5, min(duration - 0.5, duration * frac))
        out_png = stills_dir / f"qc_{idx:02d}_{int(ts)}s.png"
        subprocess.run(
            [ffmpeg_exe, "-y", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(out_png)],
            capture_output=True,
            text=True,
            check=False,
        )
        if out_png.is_file():
            frame_paths.append(out_png)

    sheet_path = stills_dir / f"storyboard_{width}x{height}.png"
    if frame_paths:
        build_contact_sheet_16x9(frame_paths, sheet_path, cols=3)

    return {"output": str(final_mp4), "probe": probe, "storyboard": str(sheet_path), "stills": [str(p) for p in frame_paths]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("preview", "final"), default="preview")
    parser.add_argument("--approve-preview", action="store_true")
    parser.add_argument("--force", action="store_true", help="Re-render Remotion clip even if cached")
    args = parser.parse_args()

    if args.stage == "final" and not args.approve_preview:
        raise RuntimeError("Final 1920x1080 export requires --approve-preview after inspecting the 720p preview.")

    cfg = load_longform_config()
    if not cfg.npx_executable or not cfg.ffmpeg_executable or not cfg.ffprobe_executable:
        raise RuntimeError("Missing npx, ffmpeg, or ffprobe.")

    timeline = json.loads((PROJ_DIR / "timeline.json").read_text(encoding="utf-8"))
    v_cfg = cfg.studio["video"][args.stage]
    w, h, fps, crf = int(v_cfg["width"]), int(v_cfg["height"]), int(timeline["fps"]), int(v_cfg["crf"])

    video_only = PROJ_DIR / "renders" / f"remotion_{args.stage}_{w}x{h}.mp4"
    if args.force or not (video_only.is_file() and video_only.stat().st_size > 10_240):
        render_remotion_explainer(cfg.npx_executable, cfg.paths.remotion_dir, timeline, video_only, w, h, crf)

    out_dir = cfg.paths.previews_out_dir if args.stage == "preview" else cfg.paths.final_videos_dir
    out_name = f"Live_Title_Explainer_{args.stage}_{w}x{h}.mp4"
    res = master_audio_and_subtitles(cfg, video_only, out_dir / out_name, w, h, fps, crf)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
