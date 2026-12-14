"""Generate expressive 'roblox rant' (Fish Audio) non-dance commentary + Petryk FiMXMHDpJrU music bed -> 180s -14 LUFS master.

Rules enforced:
- Uses Fish Audio 'roblox rant' voice (5355e61fa47849b4bac5a3417837eb58) with expressive phrasing/punctuation.
- Zero commentary during ALL active dance windows:
  * Round 1 (Huss dancing):   20.0s .. 55.0s
  * Round 2 (Patrick dancing): 65.0s .. 100.0s
  * Round 3 (Final duel):     110.0s .. 155.0s
- Uses user's exact Petryk song (petryk_song_FiMXMHDpJrU.wav) looped seamlessly on its 120 BPM phrase grid.

Run with:
    Roblox-Story-Studio\\.venv\\Scripts\\python.exe MYSTERY_MINDED_DANCE_BATTLE\\09_EDITING\\build_audio_master.py
"""

from __future__ import annotations

import argparse
import json
import math
import os
import struct
import subprocess
import wave
from pathlib import Path

import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
EDIT_DIR = PROJECT_ROOT / "09_EDITING"
VO_DIR = EDIT_DIR / "voice_lines_rant"
ASSETS_ROBLOX = WORKSPACE_ROOT / "Roblox-Story-Studio" / "assets"

FISH_VOICE_ID = "5355e61fa47849b4bac5a3417837eb58"  # 'roblox rant'

# Strictly confined to NON-DANCING segments so zero voiceover plays while dancing
COMMENTARY_LINES: list[dict] = [
    # Intro / Blackout -> Walkouts -> Face-off (0.0s .. 19.7s, strict cutoff before R1 @ 20.0s)
    {
        "id": "01_intro_rule",
        "start": 0.35,
        "max_end": 3.00,
        "text": "ONE rule in this town! WIN... or get EXPOSED!",
    },
    {
        "id": "02_walk_huss",
        "start": 3.15,
        "max_end": 8.60,
        "text": "WAIT— look at that CYAN spotlight! Coming STRAIGHT out of the dark... it's HUSS! HUSS! HUSS!",
    },
    {
        "id": "03_walk_patrick",
        "start": 8.80,
        "max_end": 14.40,
        "text": "Hold on, HOLD ON! Stepping into the pink beam with ZERO hesitation... PATRICK the Rabbit is HERE!",
    },
    {
        "id": "04_faceoff",
        "start": 14.65,
        "max_end": 19.65,
        "text": "Nose to NOSE! Crowd locked IN! Round ONE... STARTS RIGHT NOW!",
    },
    # Crowd & Judge Reaction A (55.0s .. 64.6s, strict cutoff before R2 @ 65.0s)
    {
        "id": "05_react_a",
        "start": 55.30,
        "max_end": 64.55,
        "text": "OHHHH!! Did you SEE THAT?! The CROWD just LOST IT, and the judges ALREADY grabbed TEN scorecards! Patrick... GOOD LUCK beating THAT!",
    },
    # Crowd & Judge Reaction B (100.0s .. 109.6s, strict cutoff before R3 @ 110.0s)
    {
        "id": "06_react_b",
        "start": 100.30,
        "max_end": 109.55,
        "text": "WAIT A SECOND— NO WAY!! Even the JUDGES are SHOOK! Listen to Patrick's crowd ERUPT! FINAL ROUND... BOTH DANCERS, AT ONCE!",
    },
    # Judges' Decision (155.0s .. 169.6s)
    {
        "id": "07_decision_1",
        "start": 155.30,
        "max_end": 161.80,
        "text": "TIME IS UP!! Lights DOWN... the WHOLE arena is DEAD SILENT!",
    },
    {
        "id": "08_decision_2",
        "start": 162.10,
        "max_end": 169.55,
        "text": "EVERY single move counted tonight. The judges are locking IN... the OFFICIAL FINAL SCORE!",
    },
    # Winner Reveal (170.0s .. 179.4s)
    {
        "id": "09_winner_1",
        "start": 170.20,
        "max_end": 174.60,
        "text": "AND YOUR MYSTERY MINDED CHAMPION... HUSS! HUSS! HUSS!!",
    },
    {
        "id": "10_winner_2",
        "start": 174.85,
        "max_end": 179.40,
        "text": "CYAN CONFETTI EVERYWHERE! HUSS TAKES THE CROWN!",
    },
]

DANCE_SILENCE_WINDOWS = [
    (20.10, 54.90),
    (65.10, 99.90),
    (110.10, 154.90),
]


def _load_fish_api_key() -> str:
    env_file = WORKSPACE_ROOT / "Roblox-Story-Studio" / ".env"
    vals: dict[str, str] = {}
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    key = os.environ.get("FISH_API_KEY") or vals.get("FISH_API_KEY", "")
    if not key:
        raise RuntimeError("FISH_API_KEY not found in environment or Roblox-Story-Studio/.env")
    return key


def _synth_fish_line(text: str, out_mp3: Path, api_key: str) -> None:
    url = "https://api.fish.audio/v1/tts"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"text": text, "reference_id": FISH_VOICE_ID, "format": "mp3"}
    resp = requests.post(url, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(resp.content)


def _ffprobe_dur(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def fetch_raw_fish_lines(resynth: bool = False) -> None:
    """Download raw expressive 'roblox rant' MP3 clips from Fish Audio API."""
    VO_DIR.mkdir(parents=True, exist_ok=True)
    api_key = _load_fish_api_key()
    for item in COMMENTARY_LINES:
        raw_mp3 = VO_DIR / f"{item['id']}_raw.mp3"
        if resynth or not raw_mp3.is_file() or raw_mp3.stat().st_size < 1000:
            _synth_fish_line(item["text"], raw_mp3, api_key)
            print(f"FETCHED_FISH -> {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)")


def tune_local_lines() -> list[dict]:
    """Locally trim, EQ, time-fit, and verify all downloaded Fish Audio clips."""
    results: list[dict] = []

    for item in COMMENTARY_LINES:
        raw_mp3 = VO_DIR / f"{item['id']}_raw.mp3"
        trim_wav = VO_DIR / f"{item['id']}_trim.wav"
        proc_wav = VO_DIR / f"{item['id']}.wav"
        if not raw_mp3.is_file():
            raise FileNotFoundError(f"Missing raw Fish Audio clip: {raw_mp3}")

        # Strip dead air cleanly so cues hit immediately
        subprocess.run([
            "ffmpeg", "-y", "-i", str(raw_mp3),
            "-af", "silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-40dB:start_silence=0.04,areverse",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(trim_wav),
            "-loglevel", "error",
        ], check=True)

        raw_dur = _ffprobe_dur(trim_wav)
        avail = item["max_end"] - item["start"] - 0.05
        # Keep natural pacing (~1.03x energetic) or tighten smoothly only if needed to fit window cleanly
        tempo = max(1.03, min(1.38, raw_dur / max(0.8, avail))) if raw_dur > avail else 1.03

        subprocess.run([
            "ffmpeg", "-y", "-i", str(trim_wav),
            "-af", (
                f"atempo={tempo:.4f},"
                "highpass=f=75,"
                "equalizer=f=145:width_type=o:width=1.2:g=4.0,"
                "equalizer=f=3200:width_type=o:width=1.2:g=3.6,"
                "acompressor=threshold=-17dB:ratio=3.5:attack=6:release=90,"
                "aresample=48000"
            ),
            "-ac", "2", "-c:a", "pcm_s16le", str(proc_wav),
            "-loglevel", "error",
        ], check=True)

        dur = _ffprobe_dur(proc_wav)
        end_sec = item["start"] + dur
        if end_sec > item["max_end"]:
            raise RuntimeError(f"Line {item['id']} spills past max_end: {end_sec:.2f}s > {item['max_end']:.2f}s")
        results.append({**item, "wav": str(proc_wav), "duration": dur, "end": round(end_sec, 3)})
        print(f"RANT_VOX {item['id']}: {item['start']:.2f}s..{end_sec:.2f}s (dur={dur:.2f}s, tempo={tempo:.2f}x)")
    return results


def build_petryk_seamless_loop(tmp_dir: Path) -> Path:
    """Create a seamless 45s musical loop of user's FiMXMHDpJrU Petryk track (beat-aligned 0.24..7.88s)."""
    src = PROJECT_ROOT / "01_REFERENCES" / "PATRICK" / "petryk_song_FiMXMHDpJrU.wav"
    if not src.is_file():
        raise FileNotFoundError(f"Missing Petryk song: {src}")

    cycle_wav = tmp_dir / "petryk_cycle.wav"
    subprocess.run([
        "ffmpeg", "-y", "-ss", "0.24", "-to", "7.88", "-i", str(src),
        "-af", "aresample=48000,aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.015,afade=t=out:st=7.625:d=0.015",
        "-c:a", "pcm_s16le", str(cycle_wav), "-loglevel", "error",
    ], check=True)

    loop_wav = tmp_dir / "petryk_loop_46s.wav"
    concat_txt = tmp_dir / "petryk_loop.txt"
    concat_txt.write_text("\n".join([f"file '{cycle_wav.as_posix()}'"] * 6), encoding="utf-8")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c:a", "pcm_s16le", str(loop_wav), "-loglevel", "error",
    ], check=True)
    return loop_wav


def build_music_bed(out_wav: Path) -> None:
    """Assemble seamless 180.0s battle music stem with FiMXMHDpJrU Petryk song + Huss Phonk."""
    tmp = EDIT_DIR / "_audio_tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    huss_full = PROJECT_ROOT / "01_REFERENCES" / "HUSS" / "huss_phonk_full.wav"
    pat_loop = build_petryk_seamless_loop(tmp)
    tense_wav = ASSETS_ROBLOX / "music" / "tense.wav"
    suspense_wav = ASSETS_ROBLOX / "music" / "suspense.wav"
    amb_wav = ASSETS_ROBLOX / "music" / "ambience_town.wav"

    # Non-repeating segment slices matching visual timeline exactly
    seg_files = []
    specs = [
        ("seg1_intro.wav", tense_wav, 0.0, 20.0, 0.56, 0.4, 0.5),
        ("seg2_huss.wav", huss_full, 2.0, 35.0, 0.88, 0.25, 0.5),
        ("seg3_react_a.wav", amb_wav, 0.0, 10.0, 0.42, 0.3, 0.4),
        ("seg4_patrick.wav", pat_loop, 0.0, 35.0, 2.15, 0.20, 0.5),
        ("seg5_react_b.wav", amb_wav, 0.0, 10.0, 0.42, 0.3, 0.4),
        ("seg6_final_a.wav", huss_full, 40.0, 11.0, 0.90, 0.15, 0.25),
        ("seg6_final_b.wav", pat_loop, 15.28, 11.0, 2.15, 0.15, 0.25),
        ("seg6_final_sync.wav", huss_full, 55.0, 23.0, 0.92, 0.15, 0.5),
        ("seg7_decision.wav", suspense_wav, 0.0, 15.0, 0.60, 0.3, 0.4),
        ("seg8_winner.wav", huss_full, 82.0, 10.0, 0.92, 0.1, 1.0),
    ]
    for fname, src, ss, dur, vol, fin, fout in specs:
        p = tmp / fname
        subprocess.run([
            "ffmpeg", "-y", "-stream_loop", "-1", "-ss", f"{ss:.2f}", "-i", str(src),
            "-t", f"{dur:.3f}",
            "-af", f"aresample=48000,aformat=channel_layouts=stereo,volume={vol},afade=t=in:st=0:d={fin},afade=t=out:st={max(0.0, dur-fout):.3f}:d={fout}",
            "-c:a", "pcm_s16le", str(p), "-loglevel", "error",
        ], check=True)
        seg_files.append(p)

    concat_txt = tmp / "music_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in seg_files), encoding="utf-8")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c:a", "pcm_s16le", str(out_wav), "-loglevel", "error",
    ], check=True)
    print(f"MUSIC_BED -> {out_wav}")


def _verify_dance_silence(vo_stem: Path) -> None:
    """Assert zero vocal energy exists inside all three dance performance windows."""
    with wave.open(str(vo_stem), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    samples = struct.unpack(f"<{len(raw) // 2}h", raw)
    for t0, t1 in DANCE_SILENCE_WINDOWS:
        i0 = int(t0 * sr) * ch
        i1 = int(t1 * sr) * ch
        peak = max(abs(x) for x in samples[i0:i1]) if i1 > i0 else 0
        if peak > 0:
            raise RuntimeError(f"Vocal bleed detected in dance window {t0}..{t1}s: peak={peak}")
    print("DANCE_SILENCE_CHECK -> PASSED (0 vocal bleed across all 3 dance rounds)")


def mix_final_audio(vo_items: list[dict], music_bed: Path, out_master: Path) -> None:
    """Mix music bed + arena SFX + non-dance expressive Roblox Rant commentary -> -14 LUFS master."""
    sfx_events = [
        (0.2, ASSETS_ROBLOX / "sfx" / "crowd_cheer.wav", 0.42),
        (2.7, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.85),
        (8.6, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.85),
        (14.7, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.90),
        (19.9, ASSETS_ROBLOX / "sfx" / "whoosh.wav", 0.70),
        (20.05, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.80),
        (55.0, ASSETS_ROBLOX / "sfx" / "crowd_cheer.wav", 0.80),
        (64.9, ASSETS_ROBLOX / "sfx" / "whoosh.wav", 0.70),
        (65.05, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.80),
        (100.0, ASSETS_ROBLOX / "sfx" / "crowd_gasp.wav", 0.65),
        (101.5, ASSETS_ROBLOX / "sfx" / "crowd_cheer.wav", 0.80),
        (109.9, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.85),
        (120.8, ASSETS_ROBLOX / "sfx" / "whoosh.wav", 0.70),
        (131.8, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.85),
        (155.0, ASSETS_ROBLOX / "sfx" / "suspense_riser.wav", 0.70),
        (158.0, ASSETS_ROBLOX / "sfx" / "heartbeat.wav", 0.70),
        (163.0, ASSETS_ROBLOX / "sfx" / "heartbeat.wav", 0.75),
        (168.5, ASSETS_ROBLOX / "sfx" / "suspense_riser.wav", 0.80),
        (170.0, ASSETS_ROBLOX / "sfx" / "impact_boom.wav", 0.90),
        (170.3, ASSETS_ROBLOX / "sfx" / "victory_fanfare.wav", 0.82),
        (171.2, ASSETS_ROBLOX / "sfx" / "crowd_cheer.wav", 0.88),
    ]

    vo_stem = EDIT_DIR / "_audio_tmp" / "vo_stem.wav"
    cmd_vo = ["ffmpeg", "-y", "-f", "lavfi", "-t", "180.0", "-i", "anullsrc=r=48000:cl=stereo"]
    filters_vo = []
    mix_labels = ["[0:a]"]
    for idx, item in enumerate(vo_items, start=1):
        cmd_vo.extend(["-i", item["wav"]])
        ms = int(round(item["start"] * 1000))
        filters_vo.append(f"[{idx}:a]adelay={ms}|{ms}[v{idx}]")
        mix_labels.append(f"[v{idx}]")
    filters_vo.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:normalize=0:duration=first[vout]")
    cmd_vo.extend(["-filter_complex", ";".join(filters_vo), "-map", "[vout]", "-c:a", "pcm_s16le", str(vo_stem), "-loglevel", "error"])
    subprocess.run(cmd_vo, check=True)
    _verify_dance_silence(vo_stem)

    sfx_stem = EDIT_DIR / "_audio_tmp" / "sfx_stem.wav"
    cmd_sfx = ["ffmpeg", "-y", "-f", "lavfi", "-t", "180.0", "-i", "anullsrc=r=48000:cl=stereo"]
    filters_sfx = []
    sfx_labels = ["[0:a]"]
    for idx, (t_sec, path, vol) in enumerate(sfx_events, start=1):
        cmd_sfx.extend(["-i", str(path)])
        ms = int(round(t_sec * 1000))
        filters_sfx.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[s{idx}]")
        sfx_labels.append(f"[s{idx}]")
    filters_sfx.append(f"{''.join(sfx_labels)}amix=inputs={len(sfx_labels)}:normalize=0:duration=first[sout]")
    cmd_sfx.extend(["-filter_complex", ";".join(filters_sfx), "-map", "[sout]", "-c:a", "pcm_s16le", str(sfx_stem), "-loglevel", "error"])
    subprocess.run(cmd_sfx, check=True)

    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(music_bed),
        "-i", str(vo_stem),
        "-i", str(sfx_stem),
        "-filter_complex",
        "[1:a]asplit=2[vo_sc][vo_mix];"
        "[0:a][vo_sc]sidechaincompress=threshold=0.028:ratio=4.8:attack=12:release=240[mus_duck];"
        "[mus_duck][2:a][vo_mix]amix=inputs=3:normalize=0:duration=first,"
        "loudnorm=I=-14:TP=-1.5:LRA=9[out]",
        "-map", "[out]", "-ar", "48000", "-c:a", "pcm_s16le", str(out_master),
        "-loglevel", "error",
    ], check=True)
    print(f"MASTER_AUDIO -> {out_master}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--fetch-only", action="store_true")
    p.add_argument("--resynth", action="store_true")
    p.add_argument("--mix-only", action="store_true")
    args = p.parse_args()

    meta_json = EDIT_DIR / "commentary_timeline.json"
    if args.fetch_only:
        fetch_raw_fish_lines(resynth=args.resynth)
        return
    if not args.mix_only:
        fetch_raw_fish_lines(resynth=args.resynth)
    vo_items = tune_local_lines()
    meta_json.write_text(json.dumps(vo_items, indent=2), encoding="utf-8")
    music_bed = EDIT_DIR / "_audio_tmp" / "music_bed.wav"
    build_music_bed(music_bed)
    mix_final_audio(vo_items, music_bed, EDIT_DIR / "battle_master_180s.wav")


if __name__ == "__main__":
    main()
