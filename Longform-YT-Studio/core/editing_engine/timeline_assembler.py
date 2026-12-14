"""FFmpeg 16:9 cinema editorial assembler: xfade + J/L-cuts, .cube LUT grading, grain, earshot SFX sync, and -14 LUFS mastering."""

from __future__ import annotations

import json
import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from core.config_loader import LongformConfig
from core.story_engine.architect import LongformProject


def ensure_longform_audio_assets(config: LongformConfig) -> None:
    """Populate fallback procedural drone & reuse shared CC0 SFX/BGM cleanly if missing."""
    sibling_music = config.paths.root.parent / "Roblox-Story-Studio" / "assets" / "music" / "custom_theme_bgm.wav"
    local_bgm = config.paths.music_dir / "custom_theme_bgm.wav"
    if not local_bgm.is_file() and sibling_music.is_file():
        shutil.copy2(sibling_music, local_bgm)

    sibling_sfx = config.paths.root.parent / "Roblox-Story-Studio" / "assets" / "sound_effects"
    if sibling_sfx.is_dir():
        for name in ("impact_boom.wav", "whoosh_transition.wav", "comedy_pop.wav", "alarm_beep.wav"):
            src = sibling_sfx / name
            dst = config.paths.sfx_dir / name
            if src.is_file() and not dst.is_file():
                shutil.copy2(src, dst)

    # Procedural ambient drone bed if still missing
    drone = config.paths.music_dir / "ambient_drone.wav"
    if not drone.is_file():
        sr, dur = 44100, 12.0
        n = int(sr * dur)
        samples = [
            int(max(-0.9, min(0.9, (0.35 * math.sin(2 * math.pi * 110.0 * (i / sr)) + 0.22 * math.sin(2 * math.pi * 164.81 * (i / sr)) + 0.15 * math.sin(2 * math.pi * 220.0 * (i / sr))) * 0.45)) * 32767)
            for i in range(n)
        ]
        drone.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(drone), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def measure_sfx_peak_sec(wav_path: Path) -> float:
    """Measure loudest 5ms window apex (earshot metric) for exact micro-foley alignment."""
    try:
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            n = wf.getnframes()
            if wf.getsampwidth() != 2 or sr <= 0 or n <= 0:
                return 0.0
            raw = wf.readframes(n)
            samples = struct.unpack(f"<{len(raw) // 2}h", raw)
            if wf.getnchannels() > 1:
                samples = samples[:: wf.getnchannels()]
            win = max(1, int(sr * 0.005))
            hop = max(1, int(sr * 0.001))
            if len(samples) <= win:
                return 0.0
            best_e, best_i = -1.0, 0
            for i in range(0, len(samples) - win, hop):
                chunk = samples[i : i + win]
                e = sum(s * s for s in chunk) / win
                if e > best_e:
                    best_e, best_i = e, i
            return round(best_i / float(sr), 4)
    except (wave.Error, OSError, struct.error):
        return 0.0


def generate_longform_ass(
    project: LongformProject,
    clip_durations: dict[int, float],
    out_ass: Path,
    width: int,
    height: int,
) -> Path:
    """Generate clean, cinematic lower-third 16:9 YouTube subtitles (non-intrusive documentary style)."""
    font_size = max(24, int(round(height * 0.036)))
    margin_v = max(26, int(round(height * 0.048)))
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        f"PlayResX: {width}\n"
        f"PlayResY: {height}\n"
        "WrapStyle: 2\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: DocSub,Inter,{font_size},&H00F8FAFC,&H00F8FAFC,&H000A0C12,&HB0090B12,"
        f"0,0,0,0,100,100,0.4,0,3,2,0,2,120,120,{margin_v},1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    def _fmt(sec: float) -> str:
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = int(sec % 60)
        cs = int(round((sec - int(sec)) * 100)) % 100
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    events: list[str] = []
    t = 0.0
    for beat in project.beats:
        dur = float(clip_durations.get(beat.beat_number, beat.estimated_duration_sec))
        words = beat.narration_text.split()
        # Split cleanly into readable 10-word max lower-third lines
        chunks = [" ".join(words[i : i + 11]) for i in range(0, len(words), 11)] or [beat.narration_text]
        sub_d = dur / len(chunks)
        for idx, ch in enumerate(chunks):
            st = t + idx * sub_d
            en = st + max(0.35, sub_d - 0.04)
            events.append(f"Dialogue: 0,{_fmt(st)},{_fmt(en)},DocSub,,0,0,0,,{ch.replace('{', '').replace('}', '')}")
        t += dur

    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_ass


def assemble_longform_video(
    config: LongformConfig,
    project: LongformProject,
    clip_paths: list[Path],
    clip_durations: list[float],
    narration_wav: Path,
    out_mp4: Path,
    width: int,
    height: int,
    fps: int,
    crf: int = 20,
    captions_ass: Path | None = None,
) -> Path:
    """Stitch 16:9 clips with xfade transitions, .cube LUT grade, grain, SFX mix, and -14 LUFS master."""
    if not config.ffmpeg_executable:
        raise RuntimeError("FFmpeg required.")
    ensure_longform_audio_assets(config)
    ed_cfg = config.studio.get("editing", {})
    trans_sec = float(ed_cfg.get("transition_sec", 0.40))
    trans_type = str(ed_cfg.get("transition_type", "fade"))
    grain_s = int(ed_cfg.get("film_grain_strength", 8))
    target_lufs = float(ed_cfg.get("target_lufs", -14.0))

    lut_path = config.paths.luts_dir / str(ed_cfg.get("default_lut", "slay-04-film.cube"))
    if not lut_path.is_file():
        lut_candidates = sorted(config.paths.luts_dir.glob("*.cube"))
        lut_path = lut_candidates[0] if lut_candidates else None

    mix_cfg = config.voice.get("audio_mix", {})
    mus_vol = float(mix_cfg.get("music_base_volume", 0.38))
    sfx_vol = float(mix_cfg.get("sfx_volume", 0.52))
    amb_vol = float(mix_cfg.get("ambience_volume", 0.05))
    bgm_file = config.paths.music_dir / str(mix_cfg.get("default_bgm", "custom_theme_bgm.wav"))
    if not bgm_file.is_file():
        bgm_file = config.paths.music_dir / "ambient_drone.wav"
    amb_file = config.paths.music_dir / "ambient_drone.wav"

    # Build staggered timeline with xfade transitions
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd: list[str] = [config.ffmpeg_executable, "-y"]
    for cp in clip_paths:
        cmd.extend(["-i", str(cp)])

    n_clips = len(clip_paths)
    nar_idx = n_clips
    mus_idx = n_clips + 1
    amb_idx = n_clips + 2
    total_dur = max(2.0, sum(clip_durations) - max(0, n_clips - 1) * min(trans_sec, 0.35))

    cmd.extend(["-i", str(narration_wav)])
    cmd.extend(["-stream_loop", "-1", "-t", f"{total_dur:.2f}", "-i", str(bgm_file)])
    cmd.extend(["-stream_loop", "-1", "-t", f"{total_dur:.2f}", "-i", str(amb_file)])

    sfx_events: list[tuple[int, Path]] = []
    t_cursor = 0.0
    for idx, (beat, cdur) in enumerate(zip(project.beats, clip_durations)):
        if beat.sfx_cue:
            sp = config.paths.sfx_dir / f"{beat.sfx_cue}.wav"
            if sp.is_file() and len(sfx_events) < 20:
                peak_s = measure_sfx_peak_sec(sp)
                delay_ms = max(0, int(round((t_cursor - min(0.15, peak_s)) * 1000.0)))
                sfx_events.append((delay_ms, sp))
        t_cursor += max(0.5, cdur - (min(trans_sec, cdur * 0.25) if idx < n_clips - 1 else 0.0))

    for _, sp in sfx_events:
        cmd.extend(["-i", str(sp)])

    filter_parts: list[str] = []
    # Normalize each visual clip to exact 16:9 canvas + fps
    for idx in range(n_clips):
        filter_parts.append(
            f"[{idx}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},setsar=1,format=yuv420p[v{idx}]"
        )

    if n_clips == 1:
        v_chain = "[v0]"
    else:
        curr_tag = "[v0]"
        offset = max(0.2, clip_durations[0] - min(trans_sec, clip_durations[0] * 0.25))
        for idx in range(1, n_clips):
            dur_x = min(trans_sec, clip_durations[idx - 1] * 0.25, clip_durations[idx] * 0.25)
            out_tag = f"[vx{idx}]"
            filter_parts.append(f"{curr_tag}[v{idx}]xfade=transition={trans_type}:duration={dur_x:.3f}:offset={offset:.3f}{out_tag}")
            curr_tag = out_tag
            if idx < n_clips - 1:
                offset += max(0.2, clip_durations[idx] - dur_x)
        v_chain = curr_tag

    post_ops: list[str] = []
    if lut_path is not None and lut_path.is_file():
        lut_esc = lut_path.resolve().as_posix().replace(":", "\\:")
        post_ops.append(f"lut3d=file='{lut_esc}'")
    if grain_s > 0:
        post_ops.append(f"noise=c0s={grain_s}:c0f=t+u")
    if captions_ass is not None and captions_ass.is_file():
        ass_esc = captions_ass.resolve().as_posix().replace(":", "\\:")
        post_ops.append(f"ass='{ass_esc}'")
    post_ops.append("format=yuv420p")

    filter_parts.append(f"{v_chain}{','.join(post_ops)}[vfinal]")

    # 3-Layer Audio + J/L gentle fade-ins & ducking + -14 LUFS EBU R128 master
    filter_parts.append(f"[{nar_idx}:a]aresample=44100,aformat=channel_layouts=mono,volume=1.15,asplit=2[nar_sc][nar_mix]")
    filter_parts.append(
        f"[{mus_idx}:a]aresample=44100,aformat=channel_layouts=mono,volume={mus_vol:.3f},"
        f"afade=t=in:st=0:d=1.0,afade=t=out:st={max(0.0, total_dur - 1.5):.2f}:d=1.5[mus]"
    )
    filter_parts.append(f"[{amb_idx}:a]aresample=44100,aformat=channel_layouts=mono,volume={amb_vol:.3f}[amb]")
    filter_parts.append("[mus][nar_sc]sidechaincompress=threshold=0.14:ratio=2.2:attack=35:release=400[mus_d]")

    mix_tags = ["[nar_mix]", "[mus_d]", "[amb]"]
    base_sfx_idx = n_clips + 3
    for s_i, (delay_ms, _) in enumerate(sfx_events):
        in_i = base_sfx_idx + s_i
        stag = f"sfx{s_i}"
        filter_parts.append(f"[{in_i}:a]aresample=44100,aformat=channel_layouts=mono,volume={sfx_vol:.3f},adelay={delay_ms}|{delay_ms}[{stag}]")
        mix_tags.append(f"[{stag}]")

    filter_parts.append(
        f"{''.join(mix_tags)}amix=inputs={len(mix_tags)}:duration=first:dropout_transition=2:normalize=0,"
        f"loudnorm=I={target_lufs:.1f}:TP=-1.0:LRA=9.0[afinal]"
    )

    cmd.extend([
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[vfinal]",
        "-map",
        "[afinal]",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        str(crf),
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(out_mp4),
    ])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600, check=False)
    if proc.returncode != 0 or not out_mp4.is_file():
        raise RuntimeError(f"16:9 FFmpeg editorial assembly failed: {proc.stderr[-800:]}")
    return out_mp4


def probe_longform_video(config: LongformConfig, video_path: Path, expected_w: int, expected_h: int) -> dict[str, Any]:
    if not config.ffprobe_executable:
        raise RuntimeError("ffprobe missing.")
    proc = subprocess.run(
        [
            config.ffprobe_executable,
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate",
            "-show_entries",
            "format=duration,size",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        return {"passed": False, "error": proc.stderr}
    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    vs = next((s for s in streams if s.get("codec_type") == "video"), None)
    aus = next((s for s in streams if s.get("codec_type") == "audio"), None)
    w = int(vs.get("width", 0)) if vs else 0
    h = int(vs.get("height", 0)) if vs else 0
    dur = float(data.get("format", {}).get("duration", 0.0))
    ok = (vs is not None and aus is not None and w == expected_w and h == expected_h and dur > 1.0)
    return {"passed": ok, "width": w, "height": h, "duration_sec": round(dur, 2), "fps": vs.get("r_frame_rate") if vs else None}


def build_contact_sheet_16x9(still_paths: list[Path], out_png: Path, cols: int = 3) -> Path:
    valid = [p for p in still_paths if p.is_file()]
    if not valid:
        raise ValueError("No still images to build contact sheet.")
    cell_w, cell_h = 384, 216
    rows = max(1, (len(valid) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (12, 14, 20))
    draw = ImageDraw.Draw(sheet)
    for idx, p in enumerate(valid):
        r, c = divmod(idx, cols)
        with Image.open(p) as im:
            thumb = im.convert("RGB").resize((cell_w, cell_h))
        sheet.paste(thumb, (c * cell_w, r * cell_h))
        draw.rectangle([c * cell_w, r * cell_h, (c + 1) * cell_w - 1, (r + 1) * cell_h - 1], outline=(40, 46, 66))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    return out_png
