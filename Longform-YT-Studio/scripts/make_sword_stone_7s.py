"""Render and master the 7-second 1920x1080 (16:9) Sword in the Stone cinema clip."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

STUDIO_ROOT = Path(__file__).resolve().parent.parent
if str(STUDIO_ROOT) not in sys.path:
    sys.path.insert(0, str(STUDIO_ROOT))

from core.config_loader import load_longform_config
from core.editing_engine.timeline_assembler import (
    ensure_longform_audio_assets,
    measure_sfx_peak_sec,
    probe_longform_video,
)


def main() -> None:
    cfg = load_longform_config()
    ensure_longform_audio_assets(cfg)
    if not cfg.blender_executable or not cfg.ffmpeg_executable:
        raise RuntimeError("Blender and FFmpeg are required.")

    work_dir = cfg.paths.renders_out_dir / "sword_stone_7s"
    work_dir.mkdir(parents=True, exist_ok=True)
    raw_mp4 = work_dir / "raw_1080p.mp4"
    still_walk = work_dir / "still_walk.png"
    still_pull = work_dir / "still_pull.png"
    still_lift = work_dir / "still_lift.png"
    job_json = work_dir / "job.json"

    job = {
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "duration_sec": 7.0,
        "eevee_samples": 10,
        "output_path": str(raw_mp4.resolve()),
        "still_walk": str(still_walk.resolve()),
        "still_pull": str(still_pull.resolve()),
        "still_lift": str(still_lift.resolve()),
    }
    job_json.write_text(json.dumps(job, indent=2), encoding="utf-8")

    script_p = cfg.paths.blender_scripts_dir / "render_sword_stone_7s.py"
    p_bl = subprocess.run(
        [cfg.blender_executable, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script_p), "--", "--job", str(job_json)],
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    if p_bl.returncode != 0 or not raw_mp4.is_file():
        raise RuntimeError(f"Blender failed: {p_bl.stderr[-600:] or p_bl.stdout[-600:]}")

    # Post-production: slay-04-film.cube LUT + subtle film grain + synced SFX + BGM + -14 LUFS
    out_mp4 = cfg.paths.final_videos_dir / "sword_in_stone_7s_1080p.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    lut_p = cfg.paths.luts_dir / "slay-04-film.cube"
    bgm_p = cfg.paths.music_dir / "custom_theme_bgm.wav"
    if not bgm_p.is_file():
        bgm_p = cfg.paths.music_dir / "ambient_drone.wav"
    whoosh_p = cfg.paths.sfx_dir / "whoosh_transition.wav"
    boom_p = cfg.paths.sfx_dir / "impact_boom.wav"

    # Sword grips at ~2.6s (whoosh), breaks free right at ~3.95s (u=0.56 -> impact_boom peak aligned!)
    whoosh_ms = max(0, int(round((2.60 - measure_sfx_peak_sec(whoosh_p)) * 1000)))
    boom_ms = max(0, int(round((3.95 - measure_sfx_peak_sec(boom_p)) * 1000)))

    vf_parts = ["scale=1920:1080,fps=30,setsar=1"]
    if lut_p.is_file():
        lut_esc = lut_p.resolve().as_posix().replace(":", "\\:")
        vf_parts.append(f"lut3d=file='{lut_esc}'")
    vf_parts.extend(["noise=c0s=7:c0f=t+u", "format=yuv420p"])

    fc = (
        f"[0:v]{','.join(vf_parts)}[vout];"
        f"[1:a]aresample=44100,aformat=channel_layouts=mono,volume=0.45,afade=t=in:st=0:d=0.6,afade=t=out:st=5.8:d=1.2[mus];"
        f"[2:a]aresample=44100,aformat=channel_layouts=mono,volume=0.65,adelay={whoosh_ms}|{whoosh_ms}[s1];"
        f"[3:a]aresample=44100,aformat=channel_layouts=mono,volume=0.85,adelay={boom_ms}|{boom_ms}[s2];"
        f"[mus][s1][s2]amix=inputs=3:duration=first:dropout_transition=2:normalize=0,loudnorm=I=-14.0:TP=-1.0:LRA=9.0[aout]"
    )

    p_ff = subprocess.run(
        [
            cfg.ffmpeg_executable,
            "-y",
            "-i",
            str(raw_mp4),
            "-stream_loop",
            "-1",
            "-t",
            "7.0",
            "-i",
            str(bgm_p),
            "-i",
            str(whoosh_p),
            "-i",
            str(boom_p),
            "-filter_complex",
            fc,
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "17",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(out_mp4),
        ],
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if p_ff.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"FFmpeg master failed: {p_ff.stderr[-600:]}")

    qc = probe_longform_video(cfg, out_mp4, expected_w=1920, expected_h=1080)
    print(json.dumps({"output_mp4": str(out_mp4), "stills": [str(still_walk), str(still_pull), str(still_lift)], "qc": qc}, indent=2))


if __name__ == "__main__":
    main()
