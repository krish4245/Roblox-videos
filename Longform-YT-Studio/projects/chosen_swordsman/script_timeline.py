"""Cast voices, synthesize all dialogue & narration for THE CHOSEN SWORDSMAN, and lock the master 4-minute timeline."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import wave
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.config_loader import load_longform_config

PROJ_DIR = Path(__file__).resolve().parent
AUDIO_DIR = PROJ_DIR / "audio"
LINES_DIR = AUDIO_DIR / "lines"

# User-provided ElevenLabs key (free-tier safe: falls back to free Edge-TTS on any quota/auth error)
ELEVENLABS_KEY = os.environ.get(
    "ELEVENLABS_API_KEY",
    "sk_e74281640815360eb6bfd8b54cb5f620722f1d4c12209dae",
)

# Character-matched casting
VOICE_CAST: dict[str, dict[str, Any]] = {
    "ALEX_NAR": {
        "speaker_label": "Alex (Narration)",
        "elevenlabs_id": "bIHbv24MWmeRgasZH58o",  # Will - Relaxed, warm youthful narrator
        "stability": 0.48,
        "similarity_boost": 0.78,
        "edge_voice": "en-US-AndrewMultilingualNeural",
        "edge_rate": "-2%",
        "edge_pitch": "-1Hz",
        "ffmpeg_fx": None,
    },
    "ALEX": {
        "speaker_label": "Alex",
        "elevenlabs_id": "TX3LPaxmHKxFdv7VOQHJ",  # Liam - Young, earnest, expressive character dialogue
        "stability": 0.42,
        "similarity_boost": 0.78,
        "edge_voice": "en-US-AndrewNeural",
        "edge_rate": "+2%",
        "edge_pitch": "+3Hz",
        "ffmpeg_fx": None,
    },
    "DARIUS": {
        "speaker_label": "Master Darius",
        "elevenlabs_id": "SOYHLrjzK2X1ezoPC6cr",  # Harry - Fierce, arrogant tribal warrior leader
        "stability": 0.38,
        "similarity_boost": 0.80,
        "edge_voice": "en-GB-RyanNeural",
        "edge_rate": "-4%",
        "edge_pitch": "-7Hz",
        "ffmpeg_fx": "acompressor=threshold=-16dB:ratio=2.4:attack=10:release=80",
    },
    "MARCUS": {
        "speaker_label": "Marcus",
        "elevenlabs_id": "N2lVS1w4EtoT3dr4eOWO",  # Callum - Husky trickster / sly advisor
        "stability": 0.45,
        "similarity_boost": 0.78,
        "edge_voice": "en-US-ChristopherNeural",
        "edge_rate": "-2%",
        "edge_pitch": "-3Hz",
        "ffmpeg_fx": None,
    },
    "ANCIENT_VOICE": {
        "speaker_label": "Ancient Voice",
        "elevenlabs_id": "nPczCjzI2devNBz1zQrb",  # Brian - Deep resonant voice + summit cavern reverb
        "stability": 0.62,
        "similarity_boost": 0.82,
        "edge_voice": "en-US-GuyNeural",
        "edge_rate": "-12%",
        "edge_pitch": "-9Hz",
        # Slight deeper pitch + dramatic mountain summit echo
        "ffmpeg_fx": "asetrate=44100*0.91,aresample=44100,aecho=0.82:0.72:75|140:0.42|0.26,lowpass=f=4800",
    },
}


@dataclass
class BeatLine:
    id: str
    scene: int
    role: str
    text: str
    pre_gap: float
    post_gap: float
    action_cue: str
    subtitle: bool = True
    duration: float = 0.0
    start_sec: float = 0.0
    end_sec: float = 0.0
    wav_path: str = ""


@dataclass
class ScenePlan:
    scene: int
    title: str
    target_min_dur: float
    start_sec: float = 0.0
    end_sec: float = 0.0
    duration: float = 0.0
    beats: list[dict[str, Any]] = field(default_factory=list)


SCENE_TITLES = {
    1: "SCENE 1 — THE STONE AGE WORLD",
    2: "SCENE 2 — LIFE AS A SERVANT",
    3: "SCENE 3 — THE LEGEND OF THE CHOSEN SWORD",
    4: "SCENE 4 — THE JOURNEY TO THE MOUNTAIN",
    5: "SCENE 5 — THE FAILED ATTEMPT",
    6: "SCENE 6 — THE SWORD CHOOSES ALEX",
    7: "SCENE 7 — THE TRANSFORMATION",
    8: "SCENE 8 — THE CLIFFHANGER",
}

SCENE_MIN_DURATIONS = {
    1: 30.0,
    2: 30.0,
    3: 40.0,
    4: 40.0,
    5: 35.0,
    6: 35.0,
    7: 26.0,
    8: 12.0,  # 6-7s scene + dramatic Remotion cliffhanger end card -> ~248s total
}


def get_script_beats() -> list[BeatLine]:
    return [
        # SCENE 1 (0:00 - ~0:30)
        BeatLine("s1_01", 1, "ALEX_NAR",
                 "Long before kingdoms, technology, and civilization, the world belonged to tribes.",
                 pre_gap=2.6, post_gap=0.9, action_cue="aerial_valley_reveal"),
        BeatLine("s1_02", 1, "ALEX_NAR",
                 "Everyone had a place in society. Some were hunters, some were warriors, and some were born to rule.",
                 pre_gap=0.4, post_gap=1.1, action_cue="village_life_pan"),
        BeatLine("s1_03", 1, "ALEX_NAR",
                 "Unfortunately, I was born into none of those positions.",
                 pre_gap=1.4, post_gap=1.2, action_cue="cut_to_alex_carrying_basket"),
        BeatLine("s1_04", 1, "ALEX_NAR",
                 "I was just a servant.",
                 pre_gap=1.2, post_gap=3.2, action_cue="alex_heavy_trudge"),

        # SCENE 2 (~0:30 - ~1:00)
        BeatLine("s2_01", 2, "DARIUS",
                 "Hey, servant! Where is my food? I've been waiting forever!",
                 pre_gap=3.6, post_gap=0.6, action_cue="darius_fire_shout"),
        BeatLine("s2_02", 2, "ALEX",
                 "I'm bringing it, Master.",
                 pre_gap=0.5, post_gap=0.7, action_cue="alex_struggling_basket"),
        BeatLine("s2_03", 2, "DARIUS",
                 "You're useless. Even a wild animal would be more helpful than you.",
                 pre_gap=0.6, post_gap=1.6, action_cue="darius_look_down_scoff"),
        BeatLine("s2_04", 2, "MARCUS",
                 "You really should get yourself a better servant.",
                 pre_gap=0.4, post_gap=0.6, action_cue="marcus_laughs"),
        BeatLine("s2_05", 2, "DARIUS",
                 "Why? This one is useful enough to carry my things.",
                 pre_gap=0.5, post_gap=3.8, action_cue="alex_lowers_head_walks_away"),

        # SCENE 3 (~1:00 - ~1:40)
        BeatLine("s3_01", 3, "MARCUS",
                 "Darius... do you remember the legend of the Chosen Swordsman?",
                 pre_gap=4.2, post_gap=0.6, action_cue="campfire_tablet_pickup"),
        BeatLine("s3_02", 3, "DARIUS",
                 "The old story? What about it?",
                 pre_gap=0.5, post_gap=0.6, action_cue="darius_drinks_glances"),
        BeatLine("s3_03", 3, "MARCUS",
                 "They say a legendary sword was buried inside a rock, at the very top of Mount Veyron.",
                 pre_gap=0.5, post_gap=2.6, action_cue="flashback_sword_rock"),
        BeatLine("s3_04", 3, "MARCUS",
                 "Only the true chosen warrior can pull it out. Whoever does will receive ancient armour and power beyond imagination.",
                 pre_gap=0.6, post_gap=1.4, action_cue="flashback_armor_glow"),
        BeatLine("s3_05", 3, "DARIUS",
                 "If that sword is real, it belongs to ME!",
                 pre_gap=0.8, post_gap=0.7, action_cue="darius_stands_up_fierce"),
        BeatLine("s3_06", 3, "MARCUS",
                 "Many warriors have tried. None have succeeded.",
                 pre_gap=0.5, post_gap=0.5, action_cue="marcus_warns"),
        BeatLine("s3_07", 3, "DARIUS",
                 "Then I'll be the first.",
                 pre_gap=0.4, post_gap=1.0, action_cue="darius_points_at_alex"),
        BeatLine("s3_08", 3, "DARIUS",
                 "You! Get our supplies ready. We're climbing that mountain tomorrow.",
                 pre_gap=0.5, post_gap=0.5, action_cue="darius_command_alex"),
        BeatLine("s3_09", 3, "ALEX",
                 "But Master, the mountain is extremely dangerous.",
                 pre_gap=0.4, post_gap=0.4, action_cue="alex_nervous_plea"),
        BeatLine("s3_10", 3, "DARIUS",
                 "Did I ask for your opinion?",
                 pre_gap=0.3, post_gap=2.2, action_cue="darius_glares_cut"),

        # SCENE 4 (~1:40 - ~2:20)
        BeatLine("s4_01", 4, "DARIUS",
                 "Hurry up! I didn't bring you here to admire the scenery!",
                 pre_gap=18.5, post_gap=0.7, action_cue="cliff_rope_climb_struggle"),
        BeatLine("s4_02", 4, "ALEX",
                 "I'm trying, Master!",
                 pre_gap=0.4, post_gap=11.5, action_cue="alex_rope_assist_summit_reveal"),

        # SCENE 5 (~2:20 - ~2:55)
        BeatLine("s5_01", 5, "DARIUS",
                 "Finally! The power of the chosen warrior will be mine!",
                 pre_gap=4.2, post_gap=4.5, action_cue="darius_approaches_grips_pull_1"),
        BeatLine("s5_02", 5, "MARCUS",
                 "Perhaps the legend is true. Perhaps you're not the chosen one.",
                 pre_gap=2.8, post_gap=0.4, action_cue="darius_strains_red_face"),
        BeatLine("s5_03", 5, "DARIUS",
                 "SILENCE!",
                 pre_gap=0.3, post_gap=4.2, action_cue="darius_scream_pull_kick_rock"),
        BeatLine("s5_04", 5, "DARIUS",
                 "Stupid weapon! This whole journey was a waste of time!",
                 pre_gap=0.6, post_gap=0.7, action_cue="darius_kicks_rock_rage"),
        BeatLine("s5_05", 5, "DARIUS",
                 "We're leaving. Now!",
                 pre_gap=0.6, post_gap=1.1, action_cue="darius_turns_to_marcus"),
        BeatLine("s5_06", 5, "DARIUS",
                 "You stay here and collect our remaining supplies. Don't waste my time.",
                 pre_gap=0.8, post_gap=3.5, action_cue="darius_marcus_descend"),

        # SCENE 6 (~2:55 - ~3:30)
        BeatLine("s6_01", 6, "ALEX",
                 "What a beautiful sword...",
                 pre_gap=3.2, post_gap=2.4, action_cue="alex_approaches_sword_glows"),
        BeatLine("s6_02", 6, "ALEX",
                 "Wait... is it reacting to me?",
                 pre_gap=0.6, post_gap=2.4, action_cue="eye_closeup_step_back_reach"),
        BeatLine("s6_03", 6, "ANCIENT_VOICE",
                 "At last... the chosen one has arrived.",
                 pre_gap=1.2, post_gap=0.8, action_cue="mountain_tremble_runes_light"),
        BeatLine("s6_04", 6, "ALEX",
                 "Who's there?",
                 pre_gap=0.4, post_gap=0.6, action_cue="alex_looks_around_fear"),
        BeatLine("s6_05", 6, "ANCIENT_VOICE",
                 "The sword does not choose the strongest. It chooses the worthy.",
                 pre_gap=0.5, post_gap=1.2, action_cue="summit_aura_swirl"),
        BeatLine("s6_06", 6, "ALEX",
                 "Then... let me try.",
                 pre_gap=0.5, post_gap=8.2, action_cue="alex_pull_crack_slowmo_eruption"),

        # SCENE 7 (~3:30 - ~3:55)
        BeatLine("s7_01", 7, "ALEX_NAR",
                 "For my entire life, everyone had told me that I was nothing.",
                 pre_gap=15.0, post_gap=0.9, action_cue="armor_7stages_float_transform"),
        BeatLine("s7_02", 7, "ALEX_NAR",
                 "But that day... the mountain told me otherwise.",
                 pre_gap=0.6, post_gap=2.2, action_cue="hero_lands_glowing_eyes"),

        # SCENE 8 (~3:55 - ~4:08)
        BeatLine("s8_01", 8, "DARIUS",
                 "What... was that?",
                 pre_gap=3.2, post_gap=7.2, action_cue="golden_sky_flash_horizon_endcard"),
    ]


def _wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as wf:
        return round(wf.getnframes() / float(wf.getframerate()), 3)


def _synth_elevenlabs(text: str, out_mp3: Path, cfg: dict[str, Any]) -> bool:
    if not ELEVENLABS_KEY:
        return False
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['elevenlabs_id']}"
    try:
        resp = requests.post(
            url,
            headers={"xi-api-key": ELEVENLABS_KEY, "Content-Type": "application/json"},
            json={
                "text": text,
                "model_id": "eleven_turbo_v2_5",
                "voice_settings": {
                    "stability": cfg["stability"],
                    "similarity_boost": cfg["similarity_boost"],
                },
            },
            timeout=30,
        )
        if resp.status_code == 200 and len(resp.content) > 512:
            out_mp3.write_bytes(resp.content)
            return True
        print(f"ElevenLabs fallback ({resp.status_code}): {resp.text[:180]}")
        return False
    except Exception as exc:
        print(f"ElevenLabs error fallback: {exc}")
        return False


def _synth_edge(text: str, out_mp3: Path, cfg: dict[str, Any]) -> None:
    import edge_tts

    async def _run() -> None:
        comm = edge_tts.Communicate(
            text=text,
            voice=cfg["edge_voice"],
            rate=cfg["edge_rate"],
            pitch=cfg["edge_pitch"],
        )
        await comm.save(str(out_mp3))

    asyncio.run(_run())


def _normalize_to_wav(ffmpeg_exe: str, src_audio: Path, dst_wav: Path, fx: str | None) -> None:
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    filters = ["loudnorm=I=-16.0:TP=-1.5:LRA=9.0"]
    if fx:
        filters.insert(0, fx)
    proc = subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(src_audio),
            "-af", ",".join(filters),
            "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
            str(dst_wav),
        ],
        capture_output=True, text=True, check=False, timeout=60,
    )
    if proc.returncode != 0 or not dst_wav.is_file():
        raise RuntimeError(f"FFmpeg normalize failed on {src_audio}: {proc.stderr[-300:]}")


def build_timeline_and_voices() -> dict[str, Any]:
    cfg = load_longform_config()
    ffmpeg_exe = cfg.ffmpeg_executable
    if not ffmpeg_exe:
        raise RuntimeError("FFmpeg required.")

    LINES_DIR.mkdir(parents=True, exist_ok=True)
    beats = get_script_beats()

    provider_counts = {"elevenlabs": 0, "edge_tts": 0, "cached": 0}
    eleven_alive = True

    for b in beats:
        wav_path = LINES_DIR / f"{b.id}.wav"
        raw_mp3 = LINES_DIR / f"{b.id}_raw.mp3"
        vcfg = VOICE_CAST[b.role]

        if wav_path.is_file() and wav_path.stat().st_size > 1024:
            provider_counts["cached"] += 1
        else:
            used_el = False
            if eleven_alive and not raw_mp3.is_file():
                used_el = _synth_elevenlabs(b.text, raw_mp3, vcfg)
                if used_el:
                    provider_counts["elevenlabs"] += 1
                else:
                    eleven_alive = False  # Stop hitting EL if quota exhausted
            elif raw_mp3.is_file() and raw_mp3.stat().st_size > 512:
                used_el = True

            if not raw_mp3.is_file():
                _synth_edge(b.text, raw_mp3, vcfg)
                provider_counts["edge_tts"] += 1

            _normalize_to_wav(ffmpeg_exe, raw_mp3, wav_path, vcfg.get("ffmpeg_fx"))

        b.wav_path = str(wav_path)
        b.duration = _wav_duration(wav_path)

    # Group into Scenes and enforce minimum cinematic visual duration per scene
    scenes: list[ScenePlan] = []
    cursor = 0.0
    for sc_num in range(1, 9):
        sc_beats = [b for b in beats if b.scene == sc_num]
        sc_start = round(cursor, 3)
        local_t = 0.0
        for b in sc_beats:
            local_t += b.pre_gap
            b.start_sec = round(sc_start + local_t, 3)
            local_t += b.duration
            b.end_sec = round(sc_start + local_t, 3)
            local_t += b.post_gap

        min_d = SCENE_MIN_DURATIONS[sc_num]
        if local_t < min_d:
            # Absorb extra breathing room into final post_gap so visuals breathe
            extra = round(min_d - local_t, 3)
            sc_beats[-1].post_gap = round(sc_beats[-1].post_gap + extra, 3)
            local_t = min_d

        sc_dur = round(local_t, 3)
        sc_end = round(sc_start + sc_dur, 3)
        cursor = sc_end
        scenes.append(
            ScenePlan(
                scene=sc_num,
                title=SCENE_TITLES[sc_num],
                target_min_dur=min_d,
                start_sec=sc_start,
                end_sec=sc_end,
                duration=sc_dur,
                beats=[asdict(x) for x in sc_beats],
            )
        )

    timeline = {
        "title": "THE CHOSEN SWORDSMAN",
        "fps": 24,
        "width": 1920,
        "height": 1080,
        "total_duration_sec": round(cursor, 3),
        "provider_counts": provider_counts,
        "scenes": [asdict(s) for s in scenes],
    }

    out_json = PROJ_DIR / "timeline.json"
    out_json.write_text(json.dumps(timeline, indent=2), encoding="utf-8")

    # Build clean cinema ASS subtitle file
    _write_cinema_subtitles(timeline, PROJ_DIR / "subtitles.ass")

    # Also stitch master voice track WAV of exact total_duration_sec via FFmpeg adelay/amix
    _build_master_voice_track(ffmpeg_exe, timeline, AUDIO_DIR / "voice_master.wav")
    return timeline


def _fmt_ass_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def _write_cinema_subtitles(timeline: dict[str, Any], out_ass: Path) -> None:
    w, h = timeline["width"], timeline["height"]
    fs = int(round(h * 0.034))
    mv = int(round(h * 0.048))
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Dialogue,Inter,{fs},&H00F8FAFC,&H00F8FAFC,&H00080A10,&HB006080E,0,0,0,0,100,100,0.4,0,1,2.5,1,2,140,140,{mv},1\n"
        f"Style: Ancient,Inter,{fs},&H0078E6FF,&H0078E6FF,&H000A1420,&HB006080E,1,1,0,0,100,100,0.6,0,1,2.8,2,2,140,140,{mv},1\n"
        f"Style: Narrator,Inter,{fs},&H00D8E2F0,&H00D8E2F0,&H00080A10,&HB006080E,0,1,0,0,100,100,0.4,0,1,2.2,1,2,140,140,{mv},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events: list[str] = []
    for sc in timeline["scenes"]:
        for b in sc["beats"]:
            if not b.get("subtitle", True):
                continue
            role = b["role"]
            style = "Ancient" if role == "ANCIENT_VOICE" else ("Narrator" if role == "ALEX_NAR" else "Dialogue")
            prefix = f"{VOICE_CAST[role]['speaker_label'].upper()}: " if role in {"DARIUS", "MARCUS"} else ""
            events.append(
                f"Dialogue: 0,{_fmt_ass_time(b['start_sec'])},{_fmt_ass_time(b['end_sec'])},{style},,0,0,0,,{prefix}{b['text']}"
            )
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def _build_master_voice_track(ffmpeg_exe: str, timeline: dict[str, Any], out_wav: Path) -> None:
    total = timeline["total_duration_sec"]
    beats = [b for sc in timeline["scenes"] for b in sc["beats"]]
    # Base silence + delayed speech inputs
    cmd = [ffmpeg_exe, "-y", "-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=44100:cl=mono"]
    filters: list[str] = []
    mix_pads = ["[0:a]"]
    for idx, b in enumerate(beats, start=1):
        cmd.extend(["-i", b["wav_path"]])
        delay_ms = int(round(b["start_sec"] * 1000))
        pad = f"[v{idx}]"
        filters.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms}{pad}")
        mix_pads.append(pad)
    filters.append(f"{''.join(mix_pads)}amix=inputs={len(mix_pads)}:duration=first:normalize=0[outv]")
    cmd.extend(["-filter_complex", ";".join(filters), "-map", "[outv]", "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)])
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)
    if proc.returncode != 0 or not out_wav.is_file():
        raise RuntimeError(f"Master voice track build failed: {proc.stderr[-400:]}")


if __name__ == "__main__":
    tl = build_timeline_and_voices()
    print(json.dumps({
        "total_duration_sec": tl["total_duration_sec"],
        "provider_counts": tl["provider_counts"],
        "scenes": [{"scene": s["scene"], "start": s["start_sec"], "end": s["end_sec"], "dur": s["duration"], "lines": len(s["beats"])} for s in tl["scenes"]],
    }, indent=2))
