"""Synthesize the beat-synced 'In This Town' POV script using Fish Audio ('roblox rant' voice)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
STUDIO_ROOT = PROJ_DIR.parents[1]
sys.path.insert(0, str(STUDIO_ROOT))

from core.voice_engine.providers import synthesize_with_fish_audio  # noqa: E402


def load_env(env_path: Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    if not env_path.is_file():
        return vals
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


STORY_LINES = [
    {
        "id": 1,
        "beat": "RULE",
        "target_object": "sofa",
        "window_start": 0.12,
        "window_end": 5.20,
        "point_sec": 1.43,
        "snap_sec": 2.13,
        "text": "In this town, pointing turns things into Roblox, like my sofa right here, locked into plastic bricks forever!",
    },
    {
        "id": 2,
        "beat": "NORMAL_LIFE",
        "target_object": "coffee_table",
        "window_start": 5.30,
        "window_end": 9.65,
        "point_sec": 5.83,
        "snap_sec": 6.47,
        "text": "Look, one touch locked my coffee table into wooden studs, with zero refunds allowed.",
    },
    {
        "id": 3,
        "beat": "PERSONAL_STAKES",
        "target_object": "diwan",
        "window_start": 9.75,
        "window_end": 13.55,
        "point_sec": 10.30,
        "snap_sec": 10.97,
        "text": "Even my diwan, bam, sixty boxy cushions snapped onto the frame in one second.",
    },
    {
        "id": 4,
        "beat": "PRICE",
        "target_object": "armchair",
        "window_start": 13.65,
        "window_end": 17.35,
        "point_sec": 14.10,
        "snap_sec": 14.80,
        "text": "I reached for my backpack on the armchair to run, too late, Roblox swallowed both.",
    },
    {
        "id": 5,
        "beat": "DARK_SECRET",
        "target_object": "curtains",
        "window_start": 17.45,
        "window_end": 20.95,
        "point_sec": 17.90,
        "snap_sec": 18.57,
        "text": "So I aimed through the curtains to find help, and even the night moon turned square!",
    },
    {
        "id": 6,
        "beat": "LOOPHOLE",
        "target_object": "room_shell",
        "window_start": 20.80,
        "window_end": 24.55,
        "point_sec": 21.50,
        "snap_sec": 22.37,
        "text": "Wait, if I hit the wall, does it reset? Nope, one shockwave rewrote my whole apartment!",
    },
    {
        "id": 7,
        "beat": "SAVE",
        "target_object": "chair",
        "window_start": 24.68,
        "window_end": 27.55,
        "point_sec": 25.40,
        "snap_sec": 26.10,
        "text": "Only this chair was left, now I live in Roblox forever. Part two?",
    },
]


def main() -> None:
    env = load_env(STUDIO_ROOT / ".env")
    api_key = os.environ.get("FISH_API_KEY") or env.get("FISH_API_KEY", "")
    voice_id = os.environ.get("FISH_VOICE_ID") or env.get("FISH_VOICE_ID", "5355e61fa47849b4bac5a3417837eb58")
    if not api_key:
        raise RuntimeError("FISH_API_KEY not found in environment or .env")

    only_ids = {int(a) for a in sys.argv[1:] if a.isdigit()}
    out_dir = PROJ_DIR / "rant_audio"
    out_dir.mkdir(parents=True, exist_ok=True)
    (PROJ_DIR / "rant_story_script.json").write_text(
        json.dumps({"voice": "roblox rant", "reference_id": voice_id, "lines": STORY_LINES}, indent=2),
        encoding="utf-8",
    )

    for item in STORY_LINES:
        if only_ids and item["id"] not in only_ids:
            continue
        raw_mp3 = out_dir / f"raw_line_{item['id']:02d}.mp3"
        print(f"Synthesizing line {item['id']} ({item['target_object']}) via Fish Audio ({voice_id})...", flush=True)
        synthesize_with_fish_audio(
            text=item["text"],
            out_audio_path=raw_mp3,
            api_key=api_key,
            reference_id=voice_id,
            model="",
            audio_format="mp3",
        )
        print(f"  Saved {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)", flush=True)


if __name__ == "__main__":
    main()
