"""Pass 2 Render & Verification Pipeline (Preview Stills / 720p Preview / 1080p 30fps Final)."""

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


def write_props(timeline: dict[str, Any], width: int, height: int) -> Path:
    props_path = PROJ_DIR / "renders_v2" / f"props_{width}x{height}.json"
    props_path.parent.mkdir(parents=True, exist_ok=True)
    props = {
        "scenes": [
            {
                "index": s["index"],
                "scene_id": s["scene_id"],
                "title": s["title"],
                "start_sec": s["start_sec"],
                "duration_sec": s["duration_sec"],
                "frames": s["frames"],
                "alex_range": s["alex_range"],
            }
            for s in timeline["scenes"]
        ],
        "allWords": timeline["all_words"],
        "totalFrames": int(timeline["total_frames"]),
        "transitionFrames": int(timeline.get("transition_frames", 14)),
        "fps": int(timeline["fps"]),
        "width": width,
        "height": height,
        "showAlex": True,
        "alexFolder": "alex_live_title",
    }
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")
    return props_path


def _remotion_env(npx_exe: str) -> dict[str, str]:
    env = os.environ.copy()
    node_dir = str(Path(npx_exe).parent)
    if node_dir not in env.get("PATH", ""):
        env["PATH"] = f"{node_dir}{os.pathsep}{env.get('PATH', '')}"
    return env


def render_per_scene_stills(
    npx_exe: str,
    remotion_dir: Path,
    timeline: dict[str, Any],
    width: int,
    height: int,
) -> dict[str, Any]:
    props_path = write_props(timeline, width, height)
    stills_dir = PROJ_DIR / "renders_v2" / f"stills_{width}x{height}"
    stills_dir.mkdir(parents=True, exist_ok=True)
    env = _remotion_env(npx_exe)

    cursor = 0
    still_paths: list[Path] = []
    for sc in timeline["scenes"]:
        # Sample near 65% into each scene so kinetic definitions & focus states are visible
        sample_f = min(int(timeline["total_frames"]) - 2, cursor + int(sc["frames"] * 0.65))
        cursor += int(sc["frames"])
        out_png = stills_dir / f"{sc['scene_id']}_f{sample_f:04d}.png"
        proc = subprocess.run(
            [
                npx_exe,
                "remotion",
                "still",
                "src/index.ts",
                "LiveTitleExplainer",
                str(out_png.resolve()),
                f"--props={props_path.resolve()}",
                f"--frame={sample_f}",
                "--overwrite",
            ],
            cwd=str(remotion_dir),
            env=env,
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )
        if proc.returncode != 0 or not out_png.is_file():
            raise RuntimeError(f"Still failed at frame {sample_f}: {proc.stderr[-600:] or proc.stdout[-600:]}")
        still_paths.append(out_png)

    sheet = stills_dir / f"storyboard_v2_{width}x{height}.png"
    build_contact_sheet_16x9(still_paths, sheet, cols=3)
    return {"storyboard": str(sheet), "stills": [str(p) for p in still_paths]}


def render_full_video(
    cfg: Any,
    timeline: dict[str, Any],
    stage: str,
    width: int,
    height: int,
    crf: int,
    force: bool = False,
) -> dict[str, Any]:
    npx_exe = cfg.npx_executable
    ffmpeg_exe = cfg.ffmpeg_executable
    props_path = write_props(timeline, width, height)
    video_only = PROJ_DIR / "renders_v2" / f"remotion_{stage}_{width}x{height}.mp4"
    video_only.parent.mkdir(parents=True, exist_ok=True)

    if force or not (video_only.is_file() and video_only.stat().st_size > 10_240):
        proc = subprocess.run(
            [
                npx_exe,
                "remotion",
                "render",
                "src/index.ts",
                "LiveTitleExplainer",
                str(video_only.resolve()),
                f"--props={props_path.resolve()}",
                "--concurrency=4",
                "--image-format=jpeg",
                "--codec=h264",
                f"--crf={crf}",
                "--overwrite",
            ],
            cwd=str(cfg.paths.remotion_dir),
            env=_remotion_env(npx_exe),
            capture_output=True,
            text=True,
            check=False,
            timeout=1200,
        )
        if proc.returncode != 0 or not video_only.is_file():
            raise RuntimeError(f"Remotion render failed: {proc.stderr[-800:] or proc.stdout[-800:]}")

    audio_dir = PROJ_DIR / "audio_v2"
    voice_wav = audio_dir / "voice_master.wav"
    custom_bgm = cfg.paths.music_dir / "custom_theme_bgm.wav"
    bgm_wav = custom_bgm if custom_bgm.is_file() else (audio_dir / "bgm_master.wav")
    sfx_wav = audio_dir / "sfx_master.wav"
    total_dur = float(timeline.get("total_duration_sec", 79.93))
    fade_out_st = max(1.0, total_dur - 2.2)

    out_dir = cfg.paths.previews_out_dir if stage == "preview" else cfg.paths.final_videos_dir
    out_mp4 = out_dir / f"Live_Title_Explainer_v2_{stage}_{width}x{height}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # Subtle hearable background BGM (~14-17 dB below voice, gentle sidechain ducking & fade)
    bgm_vol = 0.14 if custom_bgm.is_file() else 0.80
    af = (
        "[1:a]volume=1.0,asplit=2[v_sc][v_mix];"
        f"[2:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
        f"lowpass=f=6500,volume={bgm_vol},afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out_st:.2f}:d=2.2[bgm_raw];"
        "[bgm_raw][v_sc]sidechaincompress=threshold=0.04:ratio=2.4:attack=30:release=350[bgm_ducked];"
        "[3:a]volume=1.0[sfx];"
        "[v_mix][bgm_ducked][sfx]amix=inputs=3:duration=first:normalize=0,"
        "loudnorm=I=-14.0:TP=-1.0:LRA=9[a_out]"
    )

    proc_m = subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(video_only),
            "-i",
            str(voice_wav),
            "-stream_loop",
            "-1",
            "-i",
            str(bgm_wav),
            "-i",
            str(sfx_wav),
            "-filter_complex",
            af,
            "-map",
            "0:v:0",
            "-map",
            "[a_out]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=300,
    )
    if proc_m.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"FFmpeg audio mux failed: {proc_m.stderr[-600:]}")

    probe = probe_longform_video(cfg, out_mp4, width, height)
    return {"output": str(out_mp4), "probe": probe}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("stills", "preview", "final"), default="stills")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    cfg = load_longform_config()
    timeline = json.loads((PROJ_DIR / "timeline_v2.json").read_text(encoding="utf-8"))

    if args.mode == "stills":
        res = render_per_scene_stills(cfg.npx_executable, cfg.paths.remotion_dir, timeline, 1280, 720)
        print(json.dumps(res, indent=2))
        return 0

    v_cfg = cfg.studio["video"][args.mode]
    res = render_full_video(
        cfg,
        timeline,
        args.mode,
        int(v_cfg["width"]),
        int(v_cfg["height"]),
        int(v_cfg["crf"]),
        force=args.force,
    )
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
