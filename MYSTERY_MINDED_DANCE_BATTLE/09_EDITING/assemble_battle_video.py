"""Assemble rendered PNG frames + -14 LUFS 180s audio master + neon LUT into preview/final MP4.

Adds clean broadcast title/round lower-third badges via FFmpeg drawbox/drawtext (with Arial font
fallback) or clean LUT grading without obscuring the full-body choreography.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent


def assemble_video(frames_dir: Path, audio_wav: Path, out_mp4: Path, width: int, height: int, use_lut: bool = True) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    lut_path = WORKSPACE_ROOT / "Longform-YT-Studio" / "assets" / "luts" / "slay-03-neon.cube"
    font_path = Path("C:/Windows/Fonts/arialbd.ttf")

    vf_parts = [f"scale={width}:{height}:flags=lanczos"]
    if use_lut and lut_path.exists():
        # Subtle neon LUT blend (35% strength via split/blend or direct gentle look)
        lut_esc = str(lut_path).replace("\\", "/").replace(":", "\\:")
        vf_parts.append(f"split[orig][lutsrc];[lutsrc]lut3d=file='{lut_esc}'[lutted];[orig][lutted]blend=all_expr='A*0.72+B*0.28'")

    if font_path.exists():
        f_esc = str(font_path).replace("\\", "/").replace(":", "\\:")
        badges = [
            (0.4, 5.5, "MYSTERY MINDED // BATTLE ARENA"),
            (20.0, 24.5, "ROUND 1 // HUSS HUSS HUSS"),
            (65.0, 69.5, "ROUND 2 // PATRICK (PETRYK)"),
            (110.0, 115.0, "FINAL ROUND // HEAD TO HEAD"),
            (155.0, 160.0, "JUDGES DECISION..."),
            (170.0, 179.8, "WINNER // HUSS HUSS HUSS!"),
        ]
        s = width / 1280.0
        bar_h = int(round(64 * s))
        vs_w = int(round(240 * s))
        vs_h = int(round(58 * s))
        vs_y_box = int(round(height - 94 * s))
        vs_y_txt = int(round(height - 80 * s))
        fs_vs = int(round(24 * s))
        bx_x, bx_y = int(round(36 * s)), int(round(34 * s))
        bx_w, bx_h = int(round(540 * s)), int(round(48 * s))
        ac_w = int(round(7 * s))
        tx_x, tx_y = int(round(58 * s)), int(round(47 * s))
        fs_badge = int(round(22 * s))

        # Bold YouTube-style VS Face-Off overlay (14.7s - 19.9s)
        vf_parts.append(
            f"drawbox=x=0:y=0:w={width}:h={bar_h}:color=black@0.82:t=fill:enable='between(t,14.7,19.9)',"
            f"drawbox=x=0:y={height-bar_h}:w={width}:h={bar_h}:color=black@0.82:t=fill:enable='between(t,14.7,19.9)',"
            f"drawbox=x={width//2-vs_w//2}:y={vs_y_box}:w={vs_w}:h={vs_h}:color=#FFB81C@0.95:t=fill:enable='between(t,14.7,19.9)',"
            f"drawtext=fontfile='{f_esc}':text='HUSS  VS  PATRICK':x=(w-text_w)/2:y={vs_y_txt}:fontsize={fs_vs}:fontcolor=black:enable='between(t,14.7,19.9)'"
        )
        # Impact white flash frames on spotlight reveals & drops
        for t_flash in (2.7, 8.8, 14.7, 20.0, 21.6, 65.0, 66.6, 110.0, 170.0):
            vf_parts.append(
                f"eq=brightness=0.35:enable='between(t,{t_flash:.2f},{t_flash+0.12:.2f})'"
            )
        for t0, t1, text in badges:
            safe_txt = text.replace(":", "\\:")
            vf_parts.append(
                f"drawbox=x={bx_x}:y={bx_y}:w={bx_w}:h={bx_h}:color=black@0.65:t=fill:enable='between(t,{t0},{t1})',"
                f"drawbox=x={bx_x}:y={bx_y}:w={ac_w}:h={bx_h}:color=#14D8FF:t=fill:enable='between(t,{t0},{t1})',"
                f"drawtext=fontfile='{f_esc}':text='{safe_txt}':x={tx_x}:y={tx_y}:fontsize={fs_badge}:fontcolor=white:enable='between(t,{t0},{t1})'"
            )

    vf_chain = ",".join(vf_parts)
    subprocess.run([
        "ffmpeg", "-y",
        "-framerate", "30",
        "-i", str(frames_dir / "frame_%04d.png"),
        "-i", str(audio_wav),
        "-vf", vf_chain,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium",
        "-c:a", "aac", "-b:a", "256k", "-shortest",
        str(out_mp4),
        "-loglevel", "warning",
    ], check=True)
    print(f"ASSEMBLED_VIDEO -> {out_mp4}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--frames-dir", type=Path, default=PROJECT_ROOT / "07_RENDER_PREVIEWS" / "battle_720p_frames")
    p.add_argument("--audio", type=Path, default=PROJECT_ROOT / "09_EDITING" / "battle_master_180s.wav")
    p.add_argument("--out", type=Path, default=PROJECT_ROOT / "07_RENDER_PREVIEWS" / "battle_preview_720p.mp4")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=720)
    p.add_argument("--no-lut", action="store_true")
    args = p.parse_args()
    assemble_video(args.frames_dir, args.audio, args.out, args.width, args.height, use_lut=not args.no_lut)


if __name__ == "__main__":
    main()
