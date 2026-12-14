"""Synthesize free Edge-TTS thriller narration lines for fourth_floor_library (zero paid API cost)."""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path

import edge_tts

STUDIO_DIR = Path(__file__).resolve().parents[1]
SCRIPT_JSON = STUDIO_DIR / "stories" / "fourth_floor_library" / "script.json"
OUT_DIR = STUDIO_DIR / "output" / "audio" / "fourth_floor_library"
LINES_DIR = OUT_DIR / "lines"


async def synth_all(lines: list[dict]) -> None:
    LINES_DIR.mkdir(parents=True, exist_ok=True)
    for item in lines:
        num = int(item["line_number"])
        text = str(item["narration_text"]).strip()
        raw_mp3 = LINES_DIR / f"line_{num:03d}.raw.mp3"
        out_wav = LINES_DIR / f"line_{num:03d}.wav"
        voice = "en-US-AndrewMultilingualNeural"
        # Slightly deeper ominous pitch on twist & scary lines; fast crisp pacing throughout
        pitch = "-4Hz" if item.get("beat") in ("DARK_SECRET", "LOOPHOLE", "SAVE") else "-2Hz"
        comm = edge_tts.Communicate(text=text, voice=voice, rate="+14%", pitch=pitch)
        await asyncio.wait_for(comm.save(str(raw_mp3)), timeout=20.0)
        print(f"Synthesized line {num:02d}/{len(lines)}", flush=True)
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(raw_mp3),
                "-af",
                "silenceremove=start_periods=1:start_duration=0:start_threshold=-42dB:stop_periods=-1:stop_duration=0.12:stop_threshold=-42dB",
                "-ar",
                "44100",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(out_wav),
            ],
            check=True,
            capture_output=True,
        )
        raw_mp3.unlink(missing_ok=True)


def main() -> None:
    data = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    lines = data["lines"]
    asyncio.run(synth_all(lines))

    concat_txt = OUT_DIR / "narration_concat.txt"
    concat_lines: list[str] = []
    for it in lines:
        ln_num = int(it["line_number"])
        p = (LINES_DIR / f"line_{ln_num:03d}.wav").resolve().as_posix()
        concat_lines.append(f"file '{p}'")
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    master_wav = OUT_DIR / "fourth_floor_library_narration.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-ar",
            "44100",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(master_wav),
        ],
        check=True,
        capture_output=True,
    )
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(master_wav)],
        text=True,
    ).strip()
    print(json.dumps({"master_wav": str(master_wav), "duration_sec": float(dur), "lines": len(lines)}, indent=2))


if __name__ == "__main__":
    main()
