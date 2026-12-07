"""7-beat fast-paced narration script generator with line-by-line visual cues."""

from __future__ import annotations

import json
import re
from pathlib import Path

from core.story_engine.loophole_validator import validate_story_script
from core.story_engine.models import NarrationLine, StoryIdea, StoryScript


def _short_name(desc: str, fallback: str) -> str:
    token = desc.split(",")[0].strip().split()[0] if desc.strip() else fallback
    cleaned = re.sub(r"[^A-Za-z0-9_]", "", token)
    return cleaned or fallback


def _estimate_sec(text: str, words_per_sec: float = 2.85) -> float:
    words = len(text.split())
    return round(max(1.5, words / words_per_sec), 2)


def write_story_script(story_id: str, idea: StoryIdea) -> StoryScript:
    """Convert an approved StoryIdea into a 2-3 minute 7-beat narration + visual script."""
    hero = _short_name(idea.protagonist, "Hero")
    loved = _short_name(idea.affected_person, "Friend")
    villain = _short_name(idea.antagonist, "Mayor")
    envs = idea.environments or ["residential_street", "house", "town_hall", "secret_room", "mansion"]
    props = idea.props or ["rule_sign", "ledger", "vault_door", "table", "chair"]

    env_street = envs[0]
    env_home = envs[1] if len(envs) > 1 else "house"
    env_public = envs[2] if len(envs) > 2 else "town_hall"
    env_secret = envs[3] if len(envs) > 3 else "secret_room"
    env_climax = envs[4] if len(envs) > 4 else env_public

    sign_prop = props[0] if props else "rule_sign"
    clue_prop = props[2] if len(props) > 2 else "ledger"
    vault_prop = props[3] if len(props) > 3 else "vault_door"

    raw_beats: list[tuple[str, str, str, list[str], dict[str, str], dict[str, str], str, list[str], str, str, str]] = [
        # 1. RULE (Opening hook + title + first visual align)
        (
            "RULE",
            idea.opening_narration_hook,
            f"Close-up of giant glowing {sign_prop} in {idea.town_name} displaying the rule while {hero} stares wide-eyed.",
            [hero],
            {hero: "surprised"},
            {hero: "point"},
            env_street,
            [sign_prop, "mailbox"],
            "low_angle_dramatic",
            "impact_boom",
            "suspense",
        ),
        (
            "RULE",
            f"Welcome to {idea.town_name}, where the law reads: {idea.rule_exact_wording}",
            f"Camera sweeps down {env_street} past engraved rule plaques bolted to every front porch.",
            [hero, villain],
            {hero: "suspicious", villain: "smiling"},
            {hero: "stand", villain: "point"},
            env_street,
            [sign_prop],
            "establishing_wide",
            "whoosh",
            "suspense",
        ),
        (
            "RULE",
            "Sounds fake, right? Watch what happens if you forget for even five seconds.",
            f"Quick snap zoom onto {hero} tapping a pocket rule card nervously.",
            [hero],
            {hero: "scared"},
            {hero: "react_shock"},
            env_street,
            [sign_prop],
            "closeup_face",
            "tick_tock",
            "suspense",
        ),
        # 2. NORMAL_LIFE
        (
            "NORMAL_LIFE",
            f"Every morning here feels like a bizarre obstacle course. {idea.rule_explanation}",
            f"Citizens awkwardly navigate {env_street} obeying the law in exaggerated comical ways.",
            [hero, loved],
            {hero: "confused", loved: "happy"},
            {hero: "walk", loved: "wave"},
            env_street,
            [sign_prop, "car"],
            "medium_action",
            "funny_boing",
            "playful",
        ),
        (
            "NORMAL_LIFE",
            f"Even {hero} has a whole survival routine just to get through breakfast without getting fined.",
            f"Inside {env_home}, {hero} uses goofy homemade tricks at the kitchen table.",
            [hero],
            {hero: "smiling"},
            {hero: "sit"},
            env_home,
            ["table", "chair", "food_plate"],
            "medium_action",
            "comedy_pop",
            "playful",
        ),
        (
            "NORMAL_LIFE",
            f"Meanwhile, {villain} watches from a shiny podium like the rule is the greatest invention ever.",
            f"{villain} waves smugly near {env_public} beside spotless golden banners.",
            [villain, hero],
            {villain: "smiling", hero: "suspicious"},
            {villain: "wave", hero: "stand"},
            env_public,
            [sign_prop, "pedestal"],
            "low_angle_dramatic",
            "crowd_murmur",
            "quirky",
        ),
        (
            "NORMAL_LIFE",
            "Everyone jokes about the law—until the day it traps someone you actually care about.",
            f"Warm sunset moment as {hero} and {loved} walk home laughing together.",
            [hero, loved],
            {hero: "happy", loved: "happy"},
            {hero: "walk", loved: "walk"},
            env_street,
            ["mailbox", sign_prop],
            "over_shoulder",
            "soft_chime",
            "warm",
        ),
        # 3. PERSONAL_STAKES
        (
            "PERSONAL_STAKES",
            f"Everything went sideways on Tuesday. {idea.emotional_conflict}",
            f"{loved} freezes in panic as warning sirens flash across {env_street}.",
            [hero, loved],
            {hero: "scared", loved: "crying"},
            {hero: "run", loved: "react_shock"},
            env_street,
            [sign_prop, "spotlight"],
            "closeup_face",
            "alarm_beep",
            "tense",
        ),
        (
            "PERSONAL_STAKES",
            f"{hero} sprinted across the block shouting to stop, but the town sirens had already locked on.",
            f"{hero} dashes down the street reaching toward {loved} under harsh red lights.",
            [hero, loved, villain],
            {hero: "scared", loved: "sad", villain: "angry"},
            {hero: "run", loved: "react_sad", villain: "point"},
            env_street,
            ["spotlight", sign_prop],
            "medium_action",
            "footsteps_fast",
            "tense",
        ),
        (
            "PERSONAL_STAKES",
            f"{villain} stepped up holding a clipboard with the coldest grin in town.",
            f"{villain} blocks the street holding an official violation stamp.",
            [villain, hero],
            {villain: "smiling", hero: "angry"},
            {villain: "stand", hero: "point"},
            env_street,
            ["ledger", sign_prop],
            "low_angle_dramatic",
            "stamp_slam",
            "tense",
        ),
        # 4. PRICE
        (
            "PRICE",
            f"The penalty hit immediately. {idea.consequences}",
            f"Enforcement drones lock down the area while {loved} looks heartbroken.",
            [loved, villain, hero],
            {loved: "crying", villain: "smiling", hero: "angry"},
            {loved: "react_sad", villain: "wave", hero: "react_shock"},
            env_public,
            [vault_prop, sign_prop],
            "establishing_wide",
            "heavy_lock",
            "sad",
        ),
        (
            "PRICE",
            f"Watching {loved} pay that unfair price broke {hero}'s heart—and made one thing crystal clear.",
            f"Close-up of {hero} clenching fists under dim dusk light.",
            [hero],
            {hero: "sad"},
            {hero: "stand"},
            env_home,
            ["table", "chair"],
            "closeup_face",
            "heartbeat",
            "sad",
        ),
        (
            "PRICE",
            "This law wasn't built to protect the town. Someone was profiting off every single punishment.",
            f"{hero} pins clues on a table and stares toward {villain}'s headquarters.",
            [hero],
            {hero: "suspicious"},
            {hero: "point"},
            env_home,
            ["book", "table", clue_prop],
            "over_shoulder",
            "suspense_riser",
            "suspense",
        ),
        # 5. DARK_SECRET
        (
            "DARK_SECRET",
            f"That night, {hero} slipped past the side gate and found a hidden basement door nobody was meant to see.",
            f"{hero} creeps quietly into {env_secret} carrying a flashlight beam.",
            [hero],
            {hero: "suspicious"},
            {hero: "walk"},
            env_secret,
            [vault_prop, "spotlight"],
            "over_shoulder",
            "creak_door",
            "dark_mystery",
        ),
        (
            "DARK_SECRET",
            f"Inside sat stacks of locked ledgers. Here was the ugly truth: {idea.hidden_secret}",
            f"Overhead shot of {hero} opening a glowing secret ledger beside stacked crates.",
            [hero],
            {hero: "surprised"},
            {hero: "pickup"},
            env_secret,
            ["ledger", vault_prop, "table"],
            "top_down_clue",
            "gasp_sting",
            "dark_mystery",
        ),
        (
            "DARK_SECRET",
            f"Footsteps echoed down the stairs! {villain} was coming to check the vault before morning.",
            f"{hero} ducks behind crates as {villain}'s shadow stretches across the floor.",
            [hero, villain],
            {hero: "scared", villain: "angry"},
            {hero: "sit", villain: "walk"},
            env_secret,
            [vault_prop, "spotlight"],
            "low_angle_dramatic",
            "footsteps_heavy",
            "suspense",
        ),
        (
            "DARK_SECRET",
            f"{hero} snapped a quick copy of the evidence and slipped out just before the vault clicked shut.",
            f"{hero} dashes out of {env_secret} clutching the proof.",
            [hero],
            {hero: "scared"},
            {hero: "run"},
            env_secret,
            ["ledger", vault_prop],
            "medium_action",
            "whoosh",
            "suspense",
        ),
        # 6. LOOPHOLE
        (
            "LOOPHOLE",
            f"Exposing the vault wasn't enough—{villain} would still hide behind the rulebook unless {hero} broke the law from the inside.",
            f"{hero} reads the framed town charter line by line under a desk lamp.",
            [hero],
            {hero: "confused"},
            {hero: "sit"},
            env_home,
            ["book", "table", sign_prop],
            "closeup_face",
            "page_flip",
            "thinking",
        ),
        (
            "LOOPHOLE",
            f"Wait a second! Look at the exact wording of the town law again: {idea.rule_exact_wording}",
            f"Zoom in on the highlighted words on the charter parchment.",
            [hero],
            {hero: "surprised"},
            {hero: "point"},
            env_home,
            [sign_prop, "book"],
            "top_down_clue",
            "lightbulb_ding",
            "clever",
        ),
        (
            "LOOPHOLE",
            f"That's when {hero} spotted the genius trap inside the Mayor's own words. {idea.clever_loophole}",
            f"{hero} grins widely and rapidly sketches a blueprint on the table.",
            [hero],
            {hero: "smiling"},
            {hero: "react_happy"},
            env_home,
            ["table", "book", clue_prop],
            "closeup_face",
            "sparkle_chime",
            "clever",
        ),
        (
            "LOOPHOLE",
            "No magic tricks. No rule-breaking. Just using their exact wording better than the people who wrote it.",
            f"{hero} gathers props from around the room and heads toward the square.",
            [hero, loved],
            {hero: "happy", loved: "confused"},
            {hero: "pickup", loved: "walk"},
            env_home,
            [clue_prop, sign_prop],
            "medium_action",
            "power_up_chime",
            "upbeat",
        ),
        # 7. SAVE
        (
            "SAVE",
            f"At noon, the entire town crowded into the square while {villain} tried to finalize the penalty.",
            f"Wide shot of citizens gathered in {env_climax} as {villain} raises the gavel.",
            [villain, loved, hero],
            {villain: "smiling", loved: "sad", hero: "smiling"},
            {villain: "stand", loved: "stand", hero: "walk"},
            env_climax,
            ["pedestal", sign_prop, "microphone"],
            "establishing_wide",
            "crowd_gasp",
            "climax",
        ),
        (
            "SAVE",
            f"Right before the timer hit zero, {hero} stepped onto the plaza and triggered the loophole live in front of everyone!",
            f"{hero} executes the clever loophole plan while cameras and neighbors stare in shock.",
            [hero, villain, loved],
            {hero: "happy", villain: "surprised", loved: "surprised"},
            {hero: "point", villain: "react_shock", loved: "react_happy"},
            env_climax,
            [sign_prop, clue_prop, "microphone"],
            "low_angle_dramatic",
            "impact_boom",
            "triumphant",
        ),
        (
            "SAVE",
            f"The rule sensors beeped green! By the exact wording of the law, {hero} hadn't broken a single syllable—and {villain}'s hidden ledger hit the big screen.",
            f"Green checkmark flashes above {sign_prop} as {villain}'s secret ledger displays to the crowd.",
            [hero, villain],
            {hero: "smiling", villain: "scared"},
            {hero: "wave", villain: "react_shock"},
            env_climax,
            ["ledger", sign_prop, "spotlight"],
            "medium_action",
            "victory_fanfare",
            "triumphant",
        ),
        (
            "SAVE",
            f"{idea.ending}",
            f"{hero} and {loved} celebrate with cheering neighbors as the unfair penalty is overturned forever.",
            [hero, loved, villain],
            {hero: "happy", loved: "happy", villain: "angry"},
            {hero: "react_happy", loved: "wave", villain: "turn"},
            env_climax,
            [sign_prop, "pedestal"],
            "establishing_wide",
            "crowd_cheer",
            "triumphant",
        ),
        (
            "SAVE",
            f"From that day on, {idea.town_name} learned the hardest lesson of all: always read the fine print before letting anyone write the rules!",
            f"Final sunset pullback over {idea.town_name} as {hero} and {loved} high-five near the town sign.",
            [hero, loved],
            {hero: "smiling", loved: "smiling"},
            {hero: "wave", loved: "wave"},
            env_street,
            [sign_prop, "mailbox"],
            "establishing_wide",
            "outro_chime",
            "triumphant",
        ),
    ]

    lines: list[NarrationLine] = []
    for idx, entry in enumerate(raw_beats, start=1):
        (
            beat,
            text,
            visual,
            chars,
            exprs,
            acts,
            env,
            line_props,
            cam,
            sfx,
            mood,
        ) = entry
        lines.append(
            NarrationLine(
                line_number=idx,
                beat=beat,
                narration_text=text,
                visual_instruction=visual,
                characters=chars,
                expressions=exprs,
                actions=acts,
                environment=env,
                props=line_props,
                camera_hint=cam,
                sfx_hint=sfx,
                music_mood=mood,
                estimated_duration_sec=_estimate_sec(text),
            )
        )

    total_words = sum(len(line.narration_text.split()) for line in lines)
    est_duration = round(sum(line.estimated_duration_sec for line in lines), 2)
    script = StoryScript(
        story_id=story_id,
        idea=idea,
        lines=lines,
        total_words=total_words,
        estimated_duration_sec=est_duration,
        approved=True,
    )
    script.validation_report = validate_story_script(script)
    return script


def save_story_script(script: StoryScript, story_dir: Path, scripts_out_dir: Path) -> Path:
    """Save script JSON + readable script markdown to stories/ and output/scripts/."""
    story_dir.mkdir(parents=True, exist_ok=True)
    scripts_out_dir.mkdir(parents=True, exist_ok=True)

    story_json = story_dir / "script.json"
    story_json.write_text(json.dumps(script.to_dict(), indent=2), encoding="utf-8")

    out_json = scripts_out_dir / f"{script.story_id}_script.json"
    out_json.write_text(json.dumps(script.to_dict(), indent=2), encoding="utf-8")

    md_lines = [
        f"# {script.idea.story_title}",
        f"- **Town:** {script.idea.town_name}",
        f"- **Words:** {script.total_words} | **Est. Narration Duration:** {script.estimated_duration_sec}s",
        f"- **Rule:** {script.idea.strange_rule}",
        "",
    ]
    for line in script.lines:
        md_lines.extend([
            f"### Line {line.line_number} [{line.beat}] (~{line.estimated_duration_sec}s)",
            f"**Narration:** {line.narration_text}",
            f"**Visual:** {line.visual_instruction}",
            f"*Env:* `{line.environment}` | *Camera:* `{line.camera_hint}` | *Props:* {', '.join(line.props)}",
            "",
        ])
    (scripts_out_dir / f"{script.story_id}_script.md").write_text("\n".join(md_lines), encoding="utf-8")
    return story_json
