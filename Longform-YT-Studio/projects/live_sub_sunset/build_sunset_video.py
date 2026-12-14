"""Build the seamless 24s Live Subscriber Sunset Loop video (1920x1080) & Thumbnail (1280x720)."""

from __future__ import annotations

import argparse
import array
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
LONGFORM_ROOT = PROJ_DIR.parents[1]
REMOTION_DIR = LONGFORM_ROOT / "remotion_app"
OUTPUT_VIDEO_DIR = LONGFORM_ROOT / "output" / "final_videos"
OUTPUT_THUMB_DIR = LONGFORM_ROOT / "output" / "thumbnails"
BGM_SOURCE = PROJ_DIR / "sunset_bgm_source.mp3"

FPS = 30
TOTAL_FRAMES = 720
DURATION_SEC = TOTAL_FRAMES / float(FPS)  # 24.000s


def build_seamless_sunset_audio(
    out_wav: Path,
    bgm_path: Path,
    duration_sec: float = 24.0,
    start_sec: float = 30.0,
) -> dict[str, float]:
    """Create a sample-accurate seamless 24.000s loop from the main climax of bgm_path via equal-power wrap crossfade."""
    sr = 48000
    channels = 2
    target_frames = int(round(duration_sec * sr))
    xfade_sec = 2.0
    xfade_frames = int(round(xfade_sec * sr))

    with tempfile.TemporaryDirectory() as tmpdir:
        bgm_48k = Path(tmpdir) / "bgm_48k.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(bgm_path),
                "-ar",
                str(sr),
                "-ac",
                str(channels),
                "-af",
                "highpass=f=35,lowpass=f=14500,acompressor=threshold=-20dB:ratio=2.2:attack=12:release=180:makeup=2.5",
                str(bgm_48k),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        with wave.open(str(bgm_48k), "rb") as wf:
            assert wf.getframerate() == sr
            assert wf.getnchannels() == channels
            assert wf.getsampwidth() == 2
            raw_frames = wf.readframes(wf.getnframes())

    pcm = array.array("h")
    pcm.frombytes(raw_frames)
    total_src_frames = len(pcm) // channels

    # Start right on the requested main emotional section (30.0s = cello + strings entrance)
    start_frame = max(0, min(total_src_frames - (target_frames + xfade_frames) - 1, int(round(start_sec * sr))))
    needed_frames = target_frames + xfade_frames

    # Float buffer wrapped cleanly if ever needed
    samples: list[float] = []
    for f_i in range(needed_frames):
        src_i = (start_frame + f_i) % total_src_frames
        base = src_i * channels
        samples.append(pcm[base] / 32768.0)
        samples.append(pcm[base + 1] / 32768.0)

    head_len = target_frames * channels
    out_floats = samples[:head_len]
    tail_floats = samples[head_len:]

    # Equal-power sine/cosine crossfade of tail onto start of head
    for f_i in range(xfade_frames):
        ang = (f_i / float(max(1, xfade_frames - 1))) * (math.pi * 0.5)
        w_head = math.sin(ang)
        w_tail = math.cos(ang)
        idx = f_i * channels
        out_floats[idx] = out_floats[idx] * w_head + tail_floats[idx] * w_tail
        out_floats[idx + 1] = out_floats[idx + 1] * w_head + tail_floats[idx + 1] * w_tail

    # Normalize to warm cozy listening loudness (~ -15.5 dB RMS, peak <= -2.0 dB)
    sum_sq = sum(s * s for s in out_floats)
    rms = math.sqrt(sum_sq / max(1, len(out_floats)) + 1e-12)
    max_abs = max(abs(s) for s in out_floats) + 1e-12
    gain = min(0.168 / rms, 0.78 / max_abs)

    out_pcm = array.array("h")
    scaled: list[float] = []
    for s in out_floats:
        v = max(-0.88, min(0.88, s * gain))
        scaled.append(v)
        out_pcm.append(int(round(v * 32767.0)))

    seam_diff = max(
        abs(scaled[0] - scaled[-2]),
        abs(scaled[1] - scaled[-1]),
    )
    rms_out = math.sqrt(sum(s * s for s in scaled) / max(1, len(scaled)) + 1e-12)
    peak_out = max(abs(s) for s in scaled) + 1e-12

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out_pcm.tobytes())

    return {
        "duration_sec": target_frames / float(sr),
        "rms_db": round(20.0 * math.log10(rms_out), 2),
        "peak_db": round(20.0 * math.log10(peak_out), 2),
        "seam_diff": round(seam_diff, 6),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--subs", type=int, default=33)
    parser.add_argument("--start-sec", type=float, default=30.0)
    parser.add_argument("--skip-remotion", action="store_true")
    parser.add_argument("--audio-mux-only", action="store_true")
    parser.add_argument("--preview-still", action="store_true")
    args = parser.parse_args()

    alex_dir = REMOTION_DIR / "public" / "alex_sunset_loop"
    renders_dir = PROJ_DIR / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    OUTPUT_VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_THUMB_DIR.mkdir(parents=True, exist_ok=True)

    if args.preview_still:
        still_out = renders_dir / "preview_sunset_f0195.png"
        props = {
            "totalFrames": TOTAL_FRAMES,
            "fps": FPS,
            "width": 1920,
            "height": 1080,
            "subscriberCount": args.subs,
            "goalCount": 1_000_000,
            "alexFolder": "alex_sunset_loop",
        }
        subprocess.run(
            [
                r"C:\Program Files\nodejs\npx.cmd",
                "remotion",
                "still",
                "LiveSubSunset",
                str(still_out),
                "--frame=195",
                f"--props={json.dumps(props)}",
            ],
            cwd=str(REMOTION_DIR),
            check=True,
        )
        print(f"Rendered preview still -> {still_out}")
        return

    missing = [f for f in range(TOTAL_FRAMES) if not (alex_dir / f"frame_{f:04d}.png").is_file()]
    if missing:
        print(f"ERROR: Missing {len(missing)} Alex frames (first few: {missing[:5]})", file=sys.stderr)
        sys.exit(1)

    raw_video = renders_dir / "LiveSubSunset_silent_1920x1080.mp4"
    loop_wav = renders_dir / "sunset_loop_24s.wav"
    final_video = OUTPUT_VIDEO_DIR / "Live_Sub_Sunset_Loop_1920x1080.mp4"
    final_thumb = OUTPUT_THUMB_DIR / "Live_Sub_Sunset_Thumbnail_1280x720.png"

    props = {
        "totalFrames": TOTAL_FRAMES,
        "fps": FPS,
        "width": 1920,
        "height": 1080,
        "subscriberCount": args.subs,
        "goalCount": 1_000_000,
        "alexFolder": "alex_sunset_loop",
    }

    if not args.skip_remotion and not args.audio_mux_only:
        print("[1/4] Rendering 1920x1080 seamless Remotion video...")
        subprocess.run(
            [
                r"C:\Program Files\nodejs\npx.cmd",
                "remotion",
                "render",
                "LiveSubSunset",
                str(raw_video),
                "--codec=h264",
                "--crf=17",
                f"--props={json.dumps(props)}",
            ],
            cwd=str(REMOTION_DIR),
            check=True,
        )

    if not args.audio_mux_only:
        print("[2/4] Rendering 1280x720 sunset thumbnail...")
        thumb_props = {
            "mainNumber": "1M",
            "subLabel": "SUBSCRIBERS",
        }
        subprocess.run(
            [
                r"C:\Program Files\nodejs\npx.cmd",
                "remotion",
                "still",
                "LiveSubSunsetThumbnail",
                str(final_thumb),
                f"--props={json.dumps(thumb_props)}",
            ],
            cwd=str(REMOTION_DIR),
            check=True,
        )

    print("[3/4] Mastering seamless 24.000s sunset audio loop...")
    audio_stats = build_seamless_sunset_audio(loop_wav, BGM_SOURCE, DURATION_SEC, start_sec=args.start_sec)
    print("Audio loop stats:", json.dumps(audio_stats, indent=2))

    print("[4/4] Muxing final MP4...")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_video),
            "-i",
            str(loop_wav),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(final_video),
        ],
        check=True,
    )

    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height,r_frame_rate,duration",
            "-of",
            "json",
            str(final_video),
        ],
        text=True,
    )
    print(f"DONE: {final_video}")
    print(f"THUMB: {final_thumb}")
    print(probe)


if __name__ == "__main__":
    main()
