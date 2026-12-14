"""Assemble the 4+ minute 1920x1080 cinema master for THE CHOSEN SWORDSMAN with LUT grading, film grain, J/L-style audio ducking, Remotion end card, subtitles, and -14 LUFS mastering."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.config_loader import load_longform_config
from core.editing_engine.timeline_assembler import build_contact_sheet_16x9, probe_longform_video

PROJ_DIR = Path(__file__).resolve().parent
RENDERS_DIR = PROJ_DIR / "renders"
AUDIO_DIR = PROJ_DIR / "audio"


def render_end_card(npx_exe: str, remotion_dir: Path, out_mp4: Path) -> Path:
    import os
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    node_dir = str(Path(npx_exe).parent)
    if node_dir not in env.get("PATH", ""):
        env["PATH"] = f"{node_dir}{os.pathsep}{env.get('PATH', '')}"
    proc = subprocess.run(
        [
            npx_exe, "remotion", "render", "src/index.ts", "ChosenEndCard", str(out_mp4),
            "--codec=h264", "--image-format=jpeg", "--crf=17", "--concurrency=4",
        ],
        cwd=str(remotion_dir),
        env=env,
        capture_output=True, text=True, check=False, timeout=180,
    )
    if proc.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"Remotion end card render failed: {proc.stderr[-600:] or proc.stdout[-600:]}")
    return out_mp4


def assemble_master() -> dict:
    cfg = load_longform_config()
    ffmpeg_exe = cfg.ffmpeg_executable
    ffprobe_exe = cfg.ffprobe_executable
    npx_exe = cfg.npx_executable
    if not ffmpeg_exe or not ffprobe_exe or not npx_exe:
        raise RuntimeError("FFmpeg, FFprobe, and npx are required.")

    timeline = json.loads((PROJ_DIR / "timeline.json").read_text(encoding="utf-8"))
    total_dur = float(timeline["total_duration_sec"])
    fps = int(timeline["fps"])

    # 1. Ensure Remotion End Card (4.5s @ 24fps)
    end_card_mp4 = RENDERS_DIR / "chosen_end_card.mp4"
    if not end_card_mp4.is_file() or end_card_mp4.stat().st_size < 10240:
        render_end_card(npx_exe, cfg.paths.remotion_dir, end_card_mp4)

    # 2. Trim Scene 8 slightly at tail so Scene 8 (first 8.2s) + fade + EndCard (4.5s) = exact scene 8 duration (~12.0s)
    scene8_raw = RENDERS_DIR / "scene_08_raw.mp4"
    s8_dur = float(timeline["scenes"][7]["duration"])
    s8_body_dur = max(5.0, round(s8_dur - 4.0, 3))
    scene8_final = RENDERS_DIR / "scene_08_with_card.mp4"
    xfade_offset = round(s8_body_dur - 0.5, 3)

    proc_s8 = subprocess.run(
        [
            ffmpeg_exe, "-y",
            "-i", str(scene8_raw),
            "-i", str(end_card_mp4),
            "-filter_complex",
            f"[0:v]fps={fps},setsar=1,format=yuv420p,settb=AVTB,trim=0:{s8_body_dur:.3f},setpts=PTS-STARTPTS[v0];"
            f"[1:v]fps={fps},setsar=1,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v1];"
            f"[v0][v1]xfade=transition=fadeblack:duration=0.50:offset={xfade_offset:.3f},trim=0:{s8_dur:.3f}[vo]",
            "-map", "[vo]", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            str(scene8_final),
        ],
        capture_output=True, text=True, check=False, timeout=180,
    )
    if proc_s8.returncode != 0 or not scene8_final.is_file():
        raise RuntimeError(f"Scene 8 + EndCard merge failed: {proc_s8.stderr[-500:]}")

    # 3. Concatenate Scenes 1..7 + Scene 8 With Card seamlessly (each scene already rendered to exact timeline duration!)
    scene_files = [RENDERS_DIR / f"scene_{i:02d}_raw.mp4" for i in range(1, 8)] + [scene8_final]
    for sf in scene_files:
        if not sf.is_file():
            raise RuntimeError(f"Missing rendered scene clip: {sf}")

    concat_list = RENDERS_DIR / "concat_scenes.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve()}'" for p in scene_files), encoding="utf-8")
    concat_raw = RENDERS_DIR / "all_scenes_raw.mp4"
    proc_cat = subprocess.run(
        [
            ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(fps), "-pix_fmt", "yuv420p",
            str(concat_raw),
        ],
        capture_output=True, text=True, check=False, timeout=300,
    )
    if proc_cat.returncode != 0 or not concat_raw.is_file():
        raise RuntimeError(f"Concat scenes failed: {proc_cat.stderr[-500:]}")

    # 4. Final Cinema Master: .cube LUT + film grain + lower-third ASS subtitles + 3-layer sidechain audio mix (-14 LUFS)
    lut_rel = "assets/luts/slay-04-film.cube"
    ass_rel = "projects/chosen_swordsman/subtitles.ass"

    voice_wav = AUDIO_DIR / "voice_master.wav"
    bgm_wav = AUDIO_DIR / "bgm_master.wav"
    sfx_wav = AUDIO_DIR / "sfx_master.wav"
    final_mp4 = cfg.paths.final_videos_dir / "THE_CHOSEN_SWORDSMAN_Part1_1080p.mp4"

    vf = (
        f"[0:v]scale=1920:1080:flags=lanczos,fps={fps},setsar=1,"
        f"lut3d=file='{lut_rel}',noise=c0s=6:c0f=t+u,"
        f"ass=filename='{ass_rel}',fade=t=in:st=0:d=0.6[v_out]"
    )
    af = (
        f"[1:a]volume=1.0,asplit=2[v_sc][v_mix];"
        f"[2:a]volume=0.82[bgm_raw];"
        f"[bgm_raw][v_sc]sidechaincompress=threshold=0.14:ratio=2.3:attack=25:release=320[bgm_duck];"
        f"[3:a]volume=0.90[sfx_v];"
        f"[v_mix][bgm_duck][sfx_v]amix=inputs=3:duration=first:normalize=0,"
        f"loudnorm=I=-14.0:TP=-1.0:LRA=9.0,afade=t=out:st={max(1.0, total_dur - 1.5):.2f}:d=1.5[a_out]"
    )

    proc_master = subprocess.run(
        [
            ffmpeg_exe, "-y",
            "-i", str(concat_raw),
            "-i", str(voice_wav),
            "-i", str(bgm_wav),
            "-i", str(sfx_wav),
            "-filter_complex", f"{vf};{af}",
            "-map", "[v_out]", "-map", "[a_out]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-t", f"{total_dur:.3f}", "-movflags", "+faststart",
            str(final_mp4),
        ],
        cwd=str(ROOT),
        capture_output=True, text=True, check=False, timeout=600,
    )
    if proc_master.returncode != 0 or not final_mp4.is_file():
        raise RuntimeError(f"Final master assembly failed: {proc_master.stderr[-800:]}")

    qc = probe_longform_video(cfg, final_mp4, expected_w=1920, expected_h=1080)
    still_list = sorted((RENDERS_DIR / "stills").glob("*.png"))
    sheet_path = RENDERS_DIR / "chosen_swordsman_storyboard.png"
    if still_list:
        build_contact_sheet_16x9(still_list, sheet_path, cols=4)
    return {"final_mp4": str(final_mp4), "end_card_mp4": str(end_card_mp4), "storyboard_png": str(sheet_path), "qc": qc}


if __name__ == "__main__":
    print(json.dumps(assemble_master(), indent=2))
