"""Converts a StoryScript into 60-90 dynamic, continuous shots (1-2.5s pacing)."""

from __future__ import annotations

import json
from pathlib import Path

from core.shot_engine.models import Shot, ShotList
from core.story_engine.models import StoryScript


_CAMERA_ANGLES = (
    "establishing_wide",
    "medium_action",
    "closeup_face",
    "low_angle_dramatic",
    "over_shoulder",
    "top_down_clue",
)

_CAMERA_MOVEMENTS = (
    "slow_push_in",
    "pan_across",
    "orbit_left",
    "orbit_right",
    "pull_back",
    "whip_tilt",
    "whip_pan",
    "dolly_in",
    "dolly_zoom",
    "crash_zoom",
    "snorricam",
    "drone_orbit",
    "crane_up",
    "handheld_tense",
    "snap_zoom",
)

_BEAT_CINEMA_MOVES: dict[str, tuple[str, ...]] = {
    "RULE": ("slow_push_in", "crane_up"),
    "NORMAL_LIFE": ("pan_across", "orbit_left"),
    "PERSONAL_STAKES": ("snorricam", "handheld_tense"),
    "PRICE": ("crash_zoom", "whip_tilt"),
    "DARK_SECRET": ("dolly_zoom", "orbit_right"),
    "LOOPHOLE": ("crash_zoom", "dolly_in"),
    "SAVE": ("drone_orbit", "crane_up"),
}

_BEAT_LIGHTING = {
    "RULE": "sunny_day",
    "NORMAL_LIFE": "sunny_day",
    "PERSONAL_STAKES": "tense_dusk",
    "PRICE": "tense_dusk",
    "DARK_SECRET": "dark_secret",
    "LOOPHOLE": "warm_interior",
    "SAVE": "triumphant_dawn",
}

_MIDNIGHT_LIGHTING = {
    "RULE": "dark_secret",
    "NORMAL_LIFE": "tense_dusk",
    "PERSONAL_STAKES": "dark_secret",
    "PRICE": "dark_secret",
    "DARK_SECRET": "dark_secret",
    "LOOPHOLE": "dark_secret",
    "SAVE": "triumphant_dawn",
}

_SHADOW_LIGHTING = {
    "RULE": "sunny_day",
    "NORMAL_LIFE": "sunny_day",
    "PERSONAL_STAKES": "tense_dusk",
    "PRICE": "dark_secret",
    "DARK_SECRET": "dark_secret",
    "LOOPHOLE": "dark_secret",
    "SAVE": "triumphant_dawn",
}

_TOFFEE_LIGHTING = {
    "RULE": "sunny_day",
    "NORMAL_LIFE": "sunny_day",
    "PERSONAL_STAKES": "sunny_day",
    "PRICE": "tense_dusk",
    "DARK_SECRET": "tense_dusk",
    "LOOPHOLE": "dark_secret",
    "SAVE": "dark_secret",
}

_DVD_LIGHTING = {
    "RULE": "sunny_day",
    "NORMAL_LIFE": "warm_interior",
    "PERSONAL_STAKES": "tense_dusk",
    "PRICE": "dark_secret",
    "DARK_SECRET": "warm_interior",
    "LOOPHOLE": "tense_dusk",
    "SAVE": "triumphant_dawn",
}

_SUB_VARIANTS = (
    ("Focus on action & reaction", "closeup_face", "dolly_in"),
    ("Cutaway to key prop & environment", "top_down_clue", "pan_follow"),
    ("Dynamic counter-angle reveal", "low_angle_dramatic", "orbit_right"),
)


def _split_text_for_subshots(text: str, parts: int) -> list[str]:
    words = text.split()
    if parts <= 1 or len(words) < parts * 2:
        return [text]
    chunk_size = max(1, len(words) // parts)
    chunks: list[str] = []
    idx = 0
    for part_i in range(parts):
        if part_i == parts - 1:
            chunks.append(" ".join(words[idx:]))
        else:
            chunks.append(" ".join(words[idx : idx + chunk_size]))
            idx += chunk_size
    return [c for c in chunks if c.strip()] or [text]


def build_shot_list(
    script: StoryScript,
    target_min_shots: int = 60,
    target_max_shots: int = 90,
    line_durations: dict[int, float] | None = None,
) -> ShotList:
    """Expand script lines into 60-90 visually varied shots with continuity."""
    num_lines = max(1, len(script.lines))
    # Support both ~60s viral Shorts (30-50 shots @ ~1.3s) and 2-3m stories (60-90 shots)
    if num_lines < 20 or script.estimated_duration_sec <= 75.0:
        desired_total = max(32, min(50, num_lines * 2))
    else:
        desired_total = max(target_min_shots, min(target_max_shots, num_lines * 3))
    base_sub = max(1, desired_total // num_lines)
    remainder = max(0, desired_total - base_sub * num_lines)

    shots: list[Shot] = []
    shot_num = 1
    current_time = 0.0
    prev_angle = ""
    prev_move = ""

    is_dvd = "dvd" in script.story_id or "brainwash" in script.idea.strange_rule.lower()
    is_toffee = ("toffee" in script.story_id or "luckiest" in script.idea.strange_rule.lower()) and not is_dvd
    is_shadow = ("shadow" in script.story_id or "detach" in script.idea.strange_rule.lower()) and not is_toffee and not is_dvd
    is_midnight = ("midnight" in script.story_id or "monster" in script.idea.strange_rule.lower()) and not is_shadow and not is_toffee and not is_dvd
    lighting_map = _DVD_LIGHTING if is_dvd else (_TOFFEE_LIGHTING if is_toffee else (_SHADOW_LIGHTING if is_shadow else (_MIDNIGHT_LIGHTING if is_midnight else _BEAT_LIGHTING)))

    for line_idx, line in enumerate(script.lines):
        sub_count = base_sub + (1 if line_idx < remainder else 0)
        sub_count = max(2, min(4, sub_count))
        if line_durations and line.line_number in line_durations:
            line_dur = line_durations[line.line_number]
            # Never inflate sub-shot durations past the actual audio line duration
            sub_count = max(1, min(sub_count, max(1, int(line_dur / 0.85))))
        else:
            line_dur = max(3.2, line.estimated_duration_sec)
        single_gag = (
            bool({"earth_planet_boom", "the_end_skull_card", "black_tbc_card", "town_launch_space", "aliens_smelled_card", "prison_bars", "shoe_closeup_stage", "burger_one_inch_tag", "floorboard_wall_hideout"} & set(line.props))
            or any(act in ("step_boom", "door_stuck_bounce") for act in line.actions.values())
            or "mayor_rumble" in line.body_states.values()
        )
        if single_gag:
            sub_count = 1
        sub_dur = round(line_dur / sub_count, 3) if (line_durations and line.line_number in line_durations) else round(max(1.2, line_dur / sub_count), 2)
        text_chunks = _split_text_for_subshots(line.narration_text, sub_count)

        for sub_i in range(sub_count):
            if sub_i == 0:
                angle = line.camera_hint if line.camera_hint in _CAMERA_ANGLES else "medium_action"
                beat_pool = _BEAT_CINEMA_MOVES.get(line.beat, _CAMERA_MOVEMENTS)
                move = beat_pool[(shot_num - 1) % len(beat_pool)]
                desc = line.visual_instruction
                sfx = [line.sfx_hint] if line.sfx_hint else []
            else:
                v_label, v_angle, v_move = _SUB_VARIANTS[(sub_i - 1) % len(_SUB_VARIANTS)]
                if line.environment == "bank_cctv" and v_angle == "closeup_face":
                    v_angle = "top_down_clue"
                    v_move = "pan_across"
                angle = v_angle
                move = v_move
                desc = f"{line.visual_instruction} ({v_label})"
                sfx = []

            # Prevent consecutive identical camera angle + movement
            if angle == prev_angle:
                angle = _CAMERA_ANGLES[(_CAMERA_ANGLES.index(angle) + 1) % len(_CAMERA_ANGLES)]
            if move == prev_move:
                move = _CAMERA_MOVEMENTS[(_CAMERA_MOVEMENTS.index(move) + 1) % len(_CAMERA_MOVEMENTS)]
            prev_angle, prev_move = angle, move

            # Ensure Shot 1 explicitly frames the rule sign & hook
            if shot_num == 1:
                if "superpower_town" in line.env_actions or line.environment == "library_plaza":
                    angle = "establishing_wide"
                    move = "crane_down" if line.environment == "library_plaza" else "pan_across"
                else:
                    angle = "low_angle_dramatic"
                    move = "slow_push_in"
            if {"black_tbc_card", "the_end_skull_card", "earth_planet_boom", "town_launch_space", "aliens_smelled_card", "burger_one_inch_tag", "floorboard_wall_hideout", "shoe_closeup_stage"} & set(line.props):
                is_space_wide = bool({"earth_planet_boom", "town_launch_space", "aliens_smelled_card", "burger_one_inch_tag", "floorboard_wall_hideout"} & set(line.props))
                angle = "medium_action" if is_space_wide else "closeup_face"
                move = "crane_up" if "town_launch_space" in line.props else ("crash_zoom" if ("earth_planet_boom" in line.props or "burger_one_inch_tag" in line.props) else "slow_push_in")

            narration_part = text_chunks[sub_i] if sub_i < len(text_chunks) else line.narration_text
            shot = Shot(
                shot_number=shot_num,
                line_number=line.line_number,
                beat=line.beat,
                narration_text=narration_part,
                visual_description=desc,
                characters=list(line.characters),
                character_expressions=dict(line.expressions),
                character_actions=dict(line.actions),
                environment=line.environment,
                props=list(line.props),
                camera_angle=angle,
                camera_movement=move,
                lighting=getattr(line, "lighting_hint", "") or lighting_map.get(line.beat, "sunny_day"),
                sound_effects=sfx,
                music_mood=line.music_mood,
                duration_sec=sub_dur,
                start_time_sec=round(current_time, 2),
                sub_shot_index=sub_i + 1,
                sub_shot_total=sub_count,
                env_actions=list(getattr(line, "env_actions", [])),
                body_states=dict(getattr(line, "body_states", {})),
            )
            shots.append(shot)
            current_time += sub_dur
            shot_num += 1

    return ShotList(
        story_id=script.story_id,
        story_title=script.idea.story_title,
        total_shots=len(shots),
        total_duration_sec=round(current_time, 2),
        shots=shots,
    )


def save_shot_list(shot_list: ShotList, story_dir: Path, previews_dir: Path) -> Path:
    """Save shot list JSON to story directory and output/previews/."""
    story_dir.mkdir(parents=True, exist_ok=True)
    previews_dir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(shot_list.to_dict(), indent=2)
    path = story_dir / "shot_list.json"
    path.write_text(payload, encoding="utf-8")
    (previews_dir / f"{shot_list.story_id}_shot_list.json").write_text(payload, encoding="utf-8")
    return path
