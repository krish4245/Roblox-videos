"""Creates custom user-authored 7-beat town-rule stories (e.g. 60s Shorts)."""

from __future__ import annotations

import json
from pathlib import Path

from core.story_engine.loophole_validator import validate_story_script
from core.story_engine.models import NarrationLine, StoryIdea, StoryScore, StoryScript
from core.story_engine.script_writer import save_story_script


def create_one_million_heartbeats_story(stories_dir: Path, scripts_out_dir: Path) -> tuple[str, StoryScript]:
    """Build and approve the user's 60-second '1 Million Heartbeats' mystery-thriller short."""
    story_id = "one_million_heartbeats"
    idea = StoryIdea(
        idea_id=story_id,
        story_title="In This Town, You Only Have 1 Million Heartbeats",
        town_name="Pulsehaven",
        strange_rule="Everyone is born with exactly one million heartbeats—and when your counter hits zero, you die.",
        rule_exact_wording="Every citizen receives one million heartbeats at birth, and reaching zero ends your life.",
        rule_explanation="People never run, never dance, and never get excited; even falling in love wastes precious heartbeats.",
        consequences="When your wrist counter reaches zero, your heart stops forever.",
        protagonist="Ethan, a protective older brother",
        affected_person="Lily, Ethan's little sister born with a weak heart",
        antagonist="Dr. Thorne, the strict town clinic director",
        emotional_conflict="Lily's heartbeat counter drops twice as fast as everyone else's, leaving her only one day to live.",
        hidden_secret="The town's oldest charter says everyone gets one million heartbeats, but never forbids transferring or sharing them between two people.",
        clever_loophole="The law states everyone gets one million heartbeats—it never says those heartbeats belong to only one person, so connecting two wrist counters transfers half!",
        ending="Ethan connects their wrist counters, transfers half his heartbeats to save Lily, looks down at his own wrist reading ZERO, and hears her heart beating for both of them.",
        opening_narration_hook="In this town, everyone is born with exactly one million heartbeats. And when your heart stops… you die.",
        loophole_keywords=["one million", "heartbeats", "one person", "half", "law"],
        environments=["residential_street", "park", "hospital", "town_hall", "secret_room"],
        props=["wrist_counter", "heartbeat_monitor", "bed", "archive_book", "heartbeat_monitor_zero"],
        scores=StoryScore(10, 10, 10, 10, 10, 10, 10),
        rank=1,
        recommended=True,
    )

    lines_spec: list[tuple[str, str, str, list[str], dict[str, str], dict[str, str], str, list[str], str, str, str]] = [
        # 1. RULE [0-5s | HOOK]
        (
            "RULE",
            "In this town, everyone is born with exactly one million heartbeats.",
            "Player-camera opening on Ethan in Pulsehaven street pointing to his glowing wrist heartbeat counter.",
            ["Ethan"],
            {"Ethan": "scared"},
            {"Ethan": "point"},
            "residential_street",
            ["wrist_counter", "rule_sign"],
            "medium_action",
            "heartbeat",
            "suspense",
        ),
        (
            "RULE",
            "And when your heart stops… you die.",
            "Tight dramatic push-in onto Ethan's shocked eyes beside the pulsing red counter.",
            ["Ethan"],
            {"Ethan": "surprised"},
            {"Ethan": "react_shock"},
            "residential_street",
            ["wrist_counter"],
            "closeup_face",
            "impact_boom",
            "tense",
        ),
        # 2. NORMAL_LIFE [5-13s | WORLD]
        (
            "NORMAL_LIFE",
            "People never ran, never danced, and never got excited.",
            "Wide street shot as stiff, anxious citizens tiptoe slowly past each other protecting their counters.",
            ["Ethan", "Lily"],
            {"Ethan": "suspicious", "Lily": "smiling"},
            {"Ethan": "walk", "Lily": "walk"},
            "residential_street",
            ["wrist_counter", "mailbox"],
            "establishing_wide",
            "tick_tock",
            "dark_mystery",
        ),
        (
            "NORMAL_LIFE",
            "Even falling in love was dangerous. Because every emotion wasted precious heartbeats.",
            "Two-shot in the park as Ethan keeps Lily calm, checking her glowing wrist band carefully.",
            ["Ethan", "Lily"],
            {"Ethan": "confused", "Lily": "sad"},
            {"Ethan": "stand", "Lily": "stand"},
            "park",
            ["wrist_counter"],
            "over_shoulder",
            "heartbeat",
            "sad",
        ),
        # 3. PERSONAL_STAKES [13-22s | PROBLEM]
        (
            "PERSONAL_STAKES",
            "But my little sister had a problem. She was born with a weak heart,",
            "Inside the clinic room, Lily sits weakly beside a glowing hospital monitor while Ethan rushes to her side.",
            ["Lily", "Ethan"],
            {"Lily": "sad", "Ethan": "scared"},
            {"Lily": "sit", "Ethan": "run"},
            "hospital",
            ["bed", "heartbeat_monitor"],
            "medium_action",
            "alarm_beep",
            "sad",
        ),
        (
            "PERSONAL_STAKES",
            "and her heartbeat counter was dropping twice as fast as everyone else's.",
            "Low-angle tense framing as the red heartbeat monitor flashes rapidly beside Lily's wrist.",
            ["Lily", "Ethan"],
            {"Lily": "crying", "Ethan": "scared"},
            {"Lily": "react_sad", "Ethan": "react_shock"},
            "hospital",
            ["heartbeat_monitor_zero", "bed"],
            "low_angle_dramatic",
            "heartbeat",
            "tense",
        ),
        # 4. PRICE [22-32s | DESPERATION]
        (
            "PRICE",
            "Doctors said she had only one day left.",
            "Dr. Thorne stands grimly in front of the clinic monitor shaking his head while Ethan stares in disbelief.",
            ["Doctor", "Ethan", "Lily"],
            {"Doctor": "sad", "Ethan": "scared", "Lily": "crying"},
            {"Doctor": "stand", "Ethan": "react_shock", "Lily": "sit"},
            "hospital",
            ["heartbeat_monitor_zero", "bed"],
            "medium_action",
            "gasp_sting",
            "sad",
        ),
        (
            "PRICE",
            "I begged them to save her, but they said there was nothing they could do.",
            "Close-up of Ethan pleading desperately as Dr. Thorne turns away coldly.",
            ["Ethan", "Doctor"],
            {"Ethan": "crying", "Doctor": "suspicious"},
            {"Ethan": "point", "Doctor": "turn"},
            "hospital",
            ["heartbeat_monitor"],
            "closeup_face",
            "suspense_riser",
            "sad",
        ),
        # 5. DARK_SECRET [32-43s | DISCOVERY]
        (
            "DARK_SECRET",
            "Then I discovered something hidden in the town's oldest records.",
            "Ethan slips into the shadowy secret archive room and opens the glowing ancient law book.",
            ["Ethan"],
            {"Ethan": "surprised"},
            {"Ethan": "pickup"},
            "secret_room",
            ["archive_book", "spotlight"],
            "top_down_clue",
            "page_flip",
            "dark_mystery",
        ),
        (
            "DARK_SECRET",
            "The law said everyone gets one million heartbeats… but it never said those heartbeats had to belong to only one person.",
            "Dramatic low-angle push-in as Ethan points excitedly at the exact loophole line in the town charter!",
            ["Ethan"],
            {"Ethan": "happy"},
            {"Ethan": "point"},
            "secret_room",
            ["archive_book", "wrist_counter"],
            "low_angle_dramatic",
            "lightbulb_ding",
            "clever",
        ),
        # 6. LOOPHOLE [43-53s | THE LOOPHOLE]
        (
            "LOOPHOLE",
            "I held my sister's hand and connected our heartbeat counters.",
            "Ethan dashes back beside Lily's hospital bed, reaching out to hold her hand tightly.",
            ["Ethan", "Lily"],
            {"Ethan": "smiling", "Lily": "scared"},
            {"Ethan": "hold_hands", "Lily": "hold_hands"},
            "hospital",
            ["bed", "heartbeat_monitor"],
            "medium_action",
            "power_up_chime",
            "climax",
        ),
        (
            "LOOPHOLE",
            "I gave her half of mine.",
            "Close two-shot as glowing cyan energy transfers between Ethan and Lily's wrists!",
            ["Ethan", "Lily"],
            {"Ethan": "happy", "Lily": "surprised"},
            {"Ethan": "hold_hands", "Lily": "hold_hands"},
            "hospital",
            ["wrist_counter", "heartbeat_monitor"],
            "closeup_face",
            "sparkle_chime",
            "warm",
        ),
        # 7. SAVE [53-60s | TWIST]
        (
            "SAVE",
            "Her counter started rising. She was saved.",
            "Lily jumps up happily smiling as the hospital monitor turns bright green!",
            ["Lily", "Ethan"],
            {"Lily": "happy", "Ethan": "smiling"},
            {"Lily": "react_happy", "Ethan": "stand"},
            "hospital",
            ["heartbeat_monitor", "bed"],
            "medium_action",
            "soft_chime",
            "warm",
        ),
        (
            "SAVE",
            "But then I looked at my own wrist. My counter read… ZERO.",
            "Sudden shocking zoom onto Ethan looking down in quiet peace as the monitor beside him flashes ZERO.",
            ["Ethan", "Lily"],
            {"Ethan": "sad", "Lily": "scared"},
            {"Ethan": "react_sad", "Lily": "react_shock"},
            "hospital",
            ["heartbeat_monitor_zero"],
            "low_angle_dramatic",
            "impact_boom",
            "sad",
        ),
        (
            "SAVE",
            "And for the first time in my life, I heard my sister's heart beating for both of us.",
            "Emotional final pullback in golden light as Lily hugs/stands beside Ethan peacefully.",
            ["Lily", "Ethan"],
            {"Lily": "crying", "Ethan": "smiling"},
            {"Lily": "react_sad", "Ethan": "wave"},
            "hospital",
            ["heartbeat_monitor", "bed"],
            "establishing_wide",
            "heartbeat",
            "warm",
        ),
    ]

    lines: list[NarrationLine] = []
    for idx, entry in enumerate(lines_spec, start=1):
        beat, text, visual, chars, exprs, acts, env, line_props, cam, sfx, mood = entry
        words = len(text.split())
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
                estimated_duration_sec=round(max(1.8, words / 3.4), 2),
            )
        )

    total_words = sum(len(l.narration_text.split()) for l in lines)
    est_dur = round(sum(l.estimated_duration_sec for l in lines), 2)
    script = StoryScript(
        story_id=story_id,
        idea=idea,
        lines=lines,
        total_words=total_words,
        estimated_duration_sec=est_dur,
        approved=True,
    )
    script.validation_report = validate_story_script(script)

    story_dir = stories_dir / story_id
    story_dir.mkdir(parents=True, exist_ok=True)
    (story_dir / "approved_idea.json").write_text(
        json.dumps({"story_id": story_id, "approved": True, "idea": idea.to_dict()}, indent=2),
        encoding="utf-8",
    )
    save_story_script(script, story_dir, scripts_out_dir)
    return story_id, script



def create_midnight_monster_story(stories_dir: Path, scripts_out_dir: Path) -> tuple[str, StoryScript]:
    """Build and approve the 50-second 'Monster Calls You Out' short following laSenu story rules."""
    story_id = "midnight_question"
    idea = StoryIdea(
        idea_id=story_id,
        story_title="In This Town, A Monster Calls Your Name Every Midnight",
        town_name="Shadowbrook",
        strange_rule="Every midnight, a towering Shadow Monster calls one person outside and asks one question—answer wrong, and you vanish.",
        rule_exact_wording="Tell me what happens to you in the next ten seconds. If your answer comes true, you go free; if it is false, you vanish into the dark.",
        rule_explanation="Every night before twelve, families lock their doors and stay silent while hoping the monster never shouts their name.",
        consequences="Guess wrong or lie, and the Shadow Monster drags you into the dark forever.",
        protagonist="Noah, a sharp-thinking teenager in a bright yellow hoodie",
        affected_person="Leo, Noah's vanished best friend (and Noah himself when called out)",
        antagonist="Monster, the towering crimson-eyed Shadow Monster",
        emotional_conflict="After Leo vanished last month, the Shadow Monster stops outside Noah's porch and booms Noah's name across the street.",
        hidden_secret="The town gate charter proves the Shadow Monster is strictly rule-bound—it cannot break the logic of its own question.",
        clever_loophole="When asked what will happen in the next ten seconds, Noah answers: 'You are going to take me into the shadows.' Taking him makes it TRUE so he must go free!",
        ending="The Monster's logic crashes in a glowing red-and-blue paradox glitch, shattering into sparks and freeing Leo and everyone else forever.",
        opening_narration_hook="In Shadowbrook, a giant monster walks the street every midnight, calls out your name, and asks you one question.",
        loophole_keywords=["true", "free", "shadows", "law", "rule"],
        environments=["residential_street", "house", "town_hall"],
        props=["rule_sign", "charter_stone", "spotlight", "mailbox", "glitch_sparks"],
        scores=StoryScore(10, 10, 10, 9, 10, 10, 10),
        rank=1,
        recommended=True,
    )

    # All numbers written as words per laSenu story.md (better TTS + clean 1-2 word captions)
    lines_spec: list[tuple[str, str, str, list[str], dict[str, str], dict[str, str], str, list[str], str, str, str]] = [
        # 1. RULE [0-9s]
        (
            "RULE",
            "In Shadowbrook, a giant monster walks the street every midnight, calls out your name, and asks you one question.",
            "Player-camera opening on Noah in front of the glowing rule sign as the towering Shadow Monster looms behind.",
            ["Noah", "Monster"],
            {"Noah": "scared", "Monster": "angry"},
            {"Noah": "point", "Monster": "stand"},
            "residential_street",
            ["rule_sign", "spotlight"],
            "medium_action",
            "impact_boom",
            "suspense",
        ),
        (
            "RULE",
            "If your answer comes true, you walk free. If you lie or guess wrong, you vanish forever.",
            "Low-angle shot looking up at the carved charter stone while red streetlights glow.",
            ["Noah", "Monster"],
            {"Noah": "suspicious", "Monster": "angry"},
            {"Noah": "stand", "Monster": "point"},
            "residential_street",
            ["charter_stone", "spotlight"],
            "low_angle_dramatic",
            "tick_tock",
            "tense",
        ),
        # 2. NORMAL_LIFE [9-20s]
        (
            "NORMAL_LIFE",
            "Every night before twelve, families lock every window and hide in total silence.",
            "Wide shot of Shadowbrook street at dusk as citizens hurry indoors and Noah bolts his porch.",
            ["Noah", "Chloe"],
            {"Noah": "scared", "Chloe": "scared"},
            {"Noah": "run", "Chloe": "walk"},
            "residential_street",
            ["mailbox", "rule_sign"],
            "establishing_wide",
            "creak_door",
            "dark_mystery",
        ),
        (
            "NORMAL_LIFE",
            "Last month, the monster called my best friend Leo onto his porch. He yelled, I will escape! And he disappeared in seconds.",
            "Leo panicking in the street under red spotlight while the giant Monster steps forward.",
            ["Leo", "Monster"],
            {"Leo": "scared", "Monster": "angry"},
            {"Leo": "react_shock", "Monster": "point"},
            "residential_street",
            ["spotlight", "mailbox"],
            "medium_action",
            "gasp_sting",
            "dark_mystery",
        ),
        # 3. PERSONAL_STAKES [20-30s]
        (
            "PERSONAL_STAKES",
            "Then tonight, the streetlights flickered out. Heavy footsteps stopped right outside my front door.",
            "Inside the house, Noah and Chloe freeze in alarm as red shadows fall across the window.",
            ["Noah", "Chloe"],
            {"Noah": "scared", "Chloe": "crying"},
            {"Noah": "react_shock", "Chloe": "react_sad"},
            "house",
            ["table", "chair"],
            "over_shoulder",
            "footsteps_heavy",
            "tense",
        ),
        (
            "PERSONAL_STAKES",
            "Red eyes glowed through the fog, and a booming voice shouted my name across the street: NOAH!",
            "Dramatic low-angle reveal of the towering Monster glaring straight down at Noah outside.",
            ["Noah", "Monster"],
            {"Noah": "surprised", "Monster": "angry"},
            {"Noah": "react_shock", "Monster": "point"},
            "residential_street",
            ["spotlight", "charter_stone"],
            "low_angle_dramatic",
            "alarm_beep",
            "tense",
        ),
        # 4. PRICE [30-35s]
        (
            "PRICE",
            "My little sister cried behind the glass as I stepped out alone. Nobody had ever beaten the monster.",
            "Close shot of Noah turning back toward Chloe before facing the street bravely.",
            ["Noah", "Chloe"],
            {"Noah": "sad", "Chloe": "crying"},
            {"Noah": "turn", "Chloe": "react_sad"},
            "residential_street",
            ["mailbox"],
            "closeup_face",
            "heartbeat",
            "sad",
        ),
        # 5. DARK_SECRET [35-40s]
        (
            "DARK_SECRET",
            "Then I remembered the exact words carved on the town gate: the monster is bound by logic—it cannot break its own rule.",
            "Overhead shot of the glowing golden charter stone reading TRUE = FREE, FALSE = VANISH.",
            ["Noah"],
            {"Noah": "surprised"},
            {"Noah": "point"},
            "residential_street",
            ["charter_stone", "spotlight"],
            "top_down_clue",
            "lightbulb_ding",
            "clever",
        ),
        # 6. LOOPHOLE [40-48s]
        (
            "LOOPHOLE",
            "The monster leaned down and roared: Tell me, Noah! What happens to you in the next ten seconds?",
            "Three-quarter face-off as the giant Monster towers over Noah waiting for his answer.",
            ["Noah", "Monster"],
            {"Noah": "smiling", "Monster": "angry"},
            {"Noah": "stand", "Monster": "point"},
            "residential_street",
            ["charter_stone", "spotlight"],
            "over_shoulder",
            "suspense_riser",
            "climax",
        ),
        (
            "LOOPHOLE",
            "I looked straight into its glowing red eyes and smiled. You are going to take me into the shadows.",
            "Confident close-up of Noah smirking calmly right into the camera line.",
            ["Noah"],
            {"Noah": "smiling"},
            {"Noah": "point"},
            "residential_street",
            ["charter_stone"],
            "closeup_face",
            "sparkle_chime",
            "clever",
        ),
        # 7. SAVE [48-55s]
        (
            "SAVE",
            "Wait. If it took me, my answer was TRUE—so by its own law, it had to set me free!",
            "The Monster jerks back in confusion as blue and red glitch sparks erupt around it!",
            ["Monster", "Noah"],
            {"Monster": "confused", "Noah": "happy"},
            {"Monster": "react_shock", "Noah": "wave"},
            "residential_street",
            ["glitch_sparks", "charter_stone"],
            "medium_action",
            "power_up_chime",
            "triumphant",
        ),
        (
            "SAVE",
            "The monster glitched into glowing sparks, shattered on the street, and freed Leo and everyone else forever!",
            "Golden dawn victory as Noah, Leo, and Chloe cheer together in Shadowbrook square!",
            ["Noah", "Leo", "Chloe"],
            {"Noah": "happy", "Leo": "happy", "Chloe": "happy"},
            {"Noah": "react_happy", "Leo": "react_happy", "Chloe": "wave"},
            "residential_street",
            ["glitch_sparks", "rule_sign"],
            "establishing_wide",
            "victory_fanfare",
            "triumphant",
        ),
    ]

    lines: list[NarrationLine] = []
    for idx, entry in enumerate(lines_spec, start=1):
        beat, text, visual, chars, exprs, acts, env, line_props, cam, sfx, mood = entry
        words = len(text.split())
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
                estimated_duration_sec=round(max(2.0, words / 3.7), 2),
            )
        )

    total_words = sum(len(l.narration_text.split()) for l in lines)
    est_dur = round(sum(l.estimated_duration_sec for l in lines), 2)
    script = StoryScript(
        story_id=story_id,
        idea=idea,
        lines=lines,
        total_words=total_words,
        estimated_duration_sec=est_dur,
        approved=True,
    )
    script.validation_report = validate_story_script(script)

    story_dir = stories_dir / story_id
    story_dir.mkdir(parents=True, exist_ok=True)
    (story_dir / "approved_idea.json").write_text(
        json.dumps({"story_id": story_id, "approved": True, "idea": idea.to_dict()}, indent=2),
        encoding="utf-8",
    )
    save_story_script(script, story_dir, scripts_out_dir)
    return story_id, script



def create_detached_shadow_story(stories_dir: Path, scripts_out_dir: Path) -> tuple[str, StoryScript]:
    """Build and approve the 60-second 'In This Town, You Can Detach Your Shadow' horror short."""
    story_id = "detached_shadow"
    idea = StoryIdea(
        idea_id=story_id,
        story_title="In This Town, You Can Detach Your Shadow",
        town_name="Shadehaven",
        strange_rule="You can detach your shadow and make it do all your work—never leave it detached for more than twenty four hours.",
        rule_exact_wording="Detach your shadow to do your work, but never leave it detached for more than twenty four hours.",
        rule_explanation="Everyone in town used their shadows as free workers to clean houses, go to school, work night shifts, and do homework.",
        consequences="Leave a shadow detached past twenty four hours and it claims your body while turning you into someone else's shadow.",
        protagonist="Alex, a lazy teenager in a bright hoodie",
        affected_person="Citizen, a town neighbor whose shadow sweeps the street",
        antagonist="Shadow, Alex's overworked pitch-black shadow with glowing eyes",
        emotional_conflict="Alex gets greedy and sends his shadow to work for twenty three hours straight until it refuses to reconnect.",
        hidden_secret="At the twenty fourth hour, a detached shadow can steal its owner's physical body in the sunlight.",
        clever_loophole="HORROR_TWIST: Alex loses his feet, hands, and body color while his shadow steps into the sunlight and claims his body.",
        ending="The shadow steps into the sunlight with Alex's body while Alex becomes someone else's shadow.",
        opening_narration_hook="In this town, you can detach your shadow and make it do all your work.",
        loophole_keywords=["shadow", "twenty", "four", "hours", "body"],
        environments=["residential_street", "house", "warehouse", "school"],
        props=["rule_sign", "shadow_clock", "broom", "homework_desk", "night_shift_crate", "clock_23h", "sunlight_spot"],
        scores=StoryScore(10, 10, 10, 10, 9, 10, 10),
        rank=1,
        recommended=True,
    )

    # (beat, text, visual, chars, exprs, acts, env, props, cam, sfx, mood, env_actions, body_states)
    lines_spec: list[
        tuple[str, str, str, list[str], dict[str, str], dict[str, str], str, list[str], str, str, str, list[str], dict[str, str]]
    ] = [
        # 1. RULE [0-5s | OPENING HOOK]
        (
            "RULE",
            "In this town, you can detach your shadow and make it do all your work.",
            "Vibrant sunny street as Alex points smugly at his detached Shadow sweeping with an animated broom.",
            ["Alex", "Shadow"],
            {"Alex": "happy", "Shadow": "suspicious"},
            {"Alex": "point", "Shadow": "sweep"},
            "residential_street",
            ["rule_sign", "broom"],
            "medium_action",
            "whoosh",
            "suspense",
            [],
            {"Shadow": "shadow_entity"},
        ),
        (
            "RULE",
            "But there is one rule… Never leave it detached for more than twenty four hours.",
            "Dramatic low-angle push onto the glowing 24-hour shadow clock beside the town rule sign.",
            ["Alex", "Shadow"],
            {"Alex": "surprised", "Shadow": "angry"},
            {"Alex": "react_shock", "Shadow": "stand"},
            "residential_street",
            ["shadow_clock", "rule_sign"],
            "low_angle_dramatic",
            "impact_boom",
            "tense",
            [],
            {"Shadow": "shadow_entity"},
        ),
        # 2. NORMAL_LIFE [5-16s]
        (
            "NORMAL_LIFE",
            "Everyone in town used their shadows as free workers. They cleaned houses, went to school, worked night shifts, and even did their homework.",
            "Busy bright town street as Citizen walks past open house door while Shadow carries boxes and sweeps.",
            ["Citizen", "Shadow"],
            {"Citizen": "happy", "Shadow": "sad"},
            {"Citizen": "wave", "Shadow": "carry_box"},
            "residential_street",
            ["broom", "homework_desk"],
            "establishing_wide",
            "footsteps_fast",
            "playful",
            ["door_open"],
            {"Shadow": "shadow_entity"},
        ),
        (
            "NORMAL_LIFE",
            "One day, a lazy boy named Alex detached his shadow and made it do everything.",
            "Inside Alex's colorful bedroom: Alex chills in his scooting chair while Shadow closes the sliding window and opens the desk drawer.",
            ["Alex", "Shadow"],
            {"Alex": "smiling", "Shadow": "sad"},
            {"Alex": "sit", "Shadow": "close_window"},
            "house",
            ["homework_desk", "broom"],
            "medium_action",
            "comedy_pop",
            "quirky",
            ["window_close", "drawer_open", "chair_scoot"],
            {"Shadow": "shadow_entity"},
        ),
        # 3. PERSONAL_STAKES [16-25s]
        (
            "PERSONAL_STAKES",
            "But Alex got greedy. He sent his shadow to work for twenty three hours straight.",
            "Dusk warehouse shift under flickering hazard lights as exhausted Shadow hauls crates beneath the pulsing 23-hour clock.",
            ["Shadow", "Alex"],
            {"Shadow": "angry", "Alex": "smiling"},
            {"Shadow": "carry_box", "Alex": "wave"},
            "warehouse",
            ["night_shift_crate", "clock_23h"],
            "low_angle_dramatic",
            "tick_tock",
            "tense",
            ["light_flicker"],
            {"Shadow": "shadow_entity"},
        ),
        # 4. PRICE [25-35s]
        (
            "PRICE",
            "When it finally returned, it refused to reconnect.",
            "Inside dark flickering house: the hinged door slams shut as Shadow stands defiantly across from Alex.",
            ["Shadow", "Alex"],
            {"Shadow": "angry", "Alex": "confused"},
            {"Shadow": "reach_door", "Alex": "stand"},
            "house",
            ["clock_23h"],
            "over_shoulder",
            "heavy_lock",
            "dark_mystery",
            ["door_slam", "light_flicker"],
            {"Shadow": "shadow_entity"},
        ),
        (
            "PRICE",
            "Alex laughed and said, You do not get a choice. You are MY shadow!",
            "Close-up on arrogant Alex pointing and laughing while lights flicker ominously behind him.",
            ["Alex", "Shadow"],
            {"Alex": "happy", "Shadow": "angry"},
            {"Alex": "point", "Shadow": "stand"},
            "house",
            ["clock_23h"],
            "closeup_face",
            "suspense_riser",
            "tense",
            ["light_flicker"],
            {"Shadow": "shadow_entity"},
        ),
        # 5. DARK_SECRET [35-44s]
        (
            "DARK_SECRET",
            "But the shadow slowly stood up, looked him in the eyes, and whispered… Not anymore.",
            "Sudden snap zoom as the Shadow rises slowly from the floor, leans forward with glowing eyes and whispers.",
            ["Shadow", "Alex"],
            {"Shadow": "smiling", "Alex": "scared"},
            {"Shadow": "shadow_rise", "Alex": "react_shock"},
            "house",
            ["clock_23h"],
            "closeup_face",
            "gasp_sting",
            "dark_mystery",
            ["light_flicker", "light_off"],
            {"Shadow": "shadow_entity"},
        ),
        # 6. LOOPHOLE [44-52s | TERRIFYING TRANSFORMATION]
        (
            "LOOPHOLE",
            "Alex suddenly noticed something terrifying. His feet were becoming transparent.",
            "Handheld tense shot as Alex panics looking down while his legs visibly fade into ghostly transparency.",
            ["Alex"],
            {"Alex": "scared"},
            {"Alex": "panic_look"},
            "house",
            ["clock_23h"],
            "medium_action",
            "heartbeat",
            "tense",
            ["light_flicker"],
            {"Alex": "transparent_feet"},
        ),
        (
            "LOOPHOLE",
            "His hands disappeared.",
            "Dramatic close snap-zoom onto Alex screaming in terror as his hands fade and vanish.",
            ["Alex"],
            {"Alex": "surprised"},
            {"Alex": "react_shock"},
            "house",
            ["clock_23h"],
            "closeup_face",
            "gasp_sting",
            "climax",
            ["light_flicker"],
            {"Alex": "no_hands"},
        ),
        (
            "LOOPHOLE",
            "His entire body was turning black.",
            "Tense low-angle shot as Alex's bright hoodie and skin gradually darken into pure pitch-black shadow.",
            ["Alex", "Shadow"],
            {"Alex": "scared", "Shadow": "smiling"},
            {"Alex": "panic_look", "Shadow": "whisper_lean"},
            "house",
            ["clock_23h"],
            "low_angle_dramatic",
            "impact_boom",
            "climax",
            ["light_flicker"],
            {"Alex": "turning_black", "Shadow": "shadow_entity"},
        ),
        # 7. SAVE [52-60s | FINAL HORROR TWIST]
        (
            "SAVE",
            "The shadow stepped into the sunlight, smiled, and said: Thanks for giving me a body.",
            "Golden sunlight pours through the open door as the Shadow walks into the bright beam wearing Alex's body and smiling!",
            ["Alex", "Shadow"],
            {"Alex": "scared", "Shadow": "happy"},
            {"Alex": "react_sad", "Shadow": "step_sunlight"},
            "house",
            ["sunlight_spot"],
            "medium_action",
            "sparkle_chime",
            "climax",
            ["door_open", "sunlight_beam"],
            {"Alex": "shadow_entity", "Shadow": "shadow_human"},
        ),
        (
            "SAVE",
            "The next morning, everyone in town had a new shadow. Except Alex.",
            "Bright sunny morning street with vibrant neighbors walking happily alongside their shadows—while dark Alex watches in despair.",
            ["Citizen", "Alex"],
            {"Citizen": "happy", "Alex": "sad"},
            {"Citizen": "wave", "Alex": "react_sad"},
            "residential_street",
            ["rule_sign", "broom"],
            "establishing_wide",
            "heartbeat",
            "dark_mystery",
            [],
            {"Alex": "shadow_entity"},
        ),
        (
            "SAVE",
            "Because now… Alex was someone else's shadow.",
            "Final chilling pullback on pitch-black Alex forced to sweep behind Citizen in the bright town square.",
            ["Alex", "Citizen"],
            {"Alex": "scared", "Citizen": "smiling"},
            {"Alex": "sweep", "Citizen": "walk"},
            "residential_street",
            ["broom", "shadow_clock"],
            "low_angle_dramatic",
            "impact_boom",
            "dark_mystery",
            [],
            {"Alex": "shadow_entity"},
        ),
    ]

    lines: list[NarrationLine] = []
    for idx, entry in enumerate(lines_spec, start=1):
        beat, text, visual, chars, exprs, acts, env, line_props, cam, sfx, mood, env_acts, b_states = entry
        words = len(text.split())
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
                estimated_duration_sec=round(max(1.8, words / 3.6), 2),
                env_actions=env_acts,
                body_states=b_states,
            )
        )

    total_words = sum(len(l.narration_text.split()) for l in lines)
    est_dur = round(sum(l.estimated_duration_sec for l in lines), 2)
    script = StoryScript(
        story_id=story_id,
        idea=idea,
        lines=lines,
        total_words=total_words,
        estimated_duration_sec=est_dur,
        approved=True,
    )
    script.validation_report = validate_story_script(script)

    story_dir = stories_dir / story_id
    story_dir.mkdir(parents=True, exist_ok=True)
    (story_dir / "approved_idea.json").write_text(
        json.dumps({"story_id": story_id, "approved": True, "idea": idea.to_dict()}, indent=2),
        encoding="utf-8",
    )
    save_story_script(script, story_dir, scripts_out_dir)
    return story_id, script



def create_lucky_toffee_story(stories_dir: Path, scripts_out_dir: Path) -> tuple[str, StoryScript]:
    """Build and approve the 60-second 'One Toffee Makes You The Luckiest Person Alive' horror/comedy short."""
    story_id = "lucky_toffee"
    idea = StoryIdea(
        idea_id=story_id,
        story_title="In This Town, One Toffee Makes You The Luckiest Person Alive",
        town_name="Luckford",
        strange_rule="One magical golden toffee makes you the luckiest person alive—but only for one hour.",
        rule_exact_wording="Eat this golden toffee, and nothing bad will happen to you for sixty minutes.",
        rule_explanation="For sixty minutes, cars miss you, money falls into your hands, and every game turns into a jackpot.",
        consequences="The toffee doesn't stop bad luck—it transfers all your bad luck onto everyone standing around you.",
        protagonist="Alex, a poor teenager in a bright cyan hoodie",
        affected_person="Bystander, an innocent neighbor standing behind Alex",
        antagonist="Stranger, a mysterious dark-coated figure offering another golden toffee",
        emotional_conflict="As Alex's sixty minutes run down to two minutes, his invincible streak turns deadly for those around him.",
        hidden_secret="The golden toffee never erases bad luck—it redirects every disaster onto the people behind you.",
        clever_loophole="HORROR_TWIST: A falling billboard misses Alex by inches and crushes the bystander behind him right before his watch hits 00:00.",
        ending="His watch hits 00:00 and a smiling stranger offers him another golden toffee: Want to be lucky too?",
        opening_narration_hook="In this town, there is one magical toffee that makes you the luckiest person alive… but only for one hour.",
        loophole_keywords=["toffee", "luck", "sixty", "minutes", "lucky"],
        environments=["residential_street", "park", "rooftop_pool", "casino"],
        props=[
            "rule_sign",
            "golden_toffee",
            "mysterious_note",
            "wallet_money",
            "lottery_ticket",
            "heart_prop",
            "slot_machine",
            "lucky_watch",
            "falling_billboard",
            "billboard_crash",
            "bad_luck_waves",
            "watch_zero",
        ],
        scores=StoryScore(10, 10, 10, 10, 9, 10, 10),
        rank=1,
        recommended=True,
    )

    # (beat, text, visual, chars, exprs, acts, env, props, cam, sfx, mood, env_actions, body_states)
    lines_spec: list[
        tuple[str, str, str, list[str], dict[str, str], dict[str, str], str, list[str], str, str, str, list[str], dict[str, str]]
    ] = [
        # 1. RULE [0-5s | HOOK]
        (
            "RULE",
            "In this town, there is one magical toffee that makes you the luckiest person alive… but only for one hour.",
            "Vibrant sunny town square as Alex stares in awe at a spinning glowing Golden Toffee floating beside the rule sign.",
            ["Alex"],
            {"Alex": "surprised"},
            {"Alex": "point"},
            "residential_street",
            ["golden_toffee", "rule_sign"],
            "medium_action",
            "sparkle_chime",
            "quirky",
            [],
            {},
        ),
        # 2. NORMAL_LIFE [5-16s | DISCOVERY & MIRACLES]
        (
            "NORMAL_LIFE",
            "One day, a poor boy named Alex finds a golden toffee outside his house. A mysterious note says: Eat this, and nothing bad will ever happen to you for the next sixty minutes.",
            "Alex's blue house door swings open as Alex spots the glowing golden toffee and floating mysterious note on his porch.",
            ["Alex"],
            {"Alex": "happy"},
            {"Alex": "pickup"},
            "residential_street",
            ["golden_toffee", "mysterious_note"],
            "medium_action",
            "lightbulb_ding",
            "playful",
            ["door_open"],
            {},
        ),
        (
            "NORMAL_LIFE",
            "Alex eats it. Suddenly, a car almost hits him, but misses by an inch.",
            "Alex pops the toffee into his mouth and dodges smugly as a speeding red car swerves past him by an inch!",
            ["Alex"],
            {"Alex": "smiling"},
            {"Alex": "eat_toffee"},
            "residential_street",
            ["golden_toffee"],
            "low_angle_dramatic",
            "whoosh",
            "upbeat",
            ["car_swerve"],
            {},
        ),
        (
            "NORMAL_LIFE",
            "He finds a wallet full of money. He wins the lottery. Even his crush asks him out!",
            "Flying cash bills and a spinning Jackpot lottery ticket float as Crush walks up smiling with glowing pink hearts!",
            ["Alex", "Crush"],
            {"Alex": "happy", "Crush": "happy"},
            {"Alex": "victory_leap", "Crush": "wave"},
            "park",
            ["wallet_money", "lottery_ticket", "heart_prop"],
            "medium_action",
            "power_up_chime",
            "upbeat",
            [],
            {},
        ),
        # 3. PERSONAL_STAKES [16-36s | ESCALATION]
        (
            "PERSONAL_STAKES",
            "Alex realizes he is practically invincible. He jumps off a building and lands perfectly inside a swimming pool.",
            "Alex leaps off the tall rooftop tower in a dramatic dive and splashes into the glowing turquoise swimming pool!",
            ["Alex"],
            {"Alex": "happy"},
            {"Alex": "dive_pool"},
            "rooftop_pool",
            ["lottery_ticket"],
            "establishing_wide",
            "whoosh",
            "upbeat",
            ["pool_splash"],
            {},
        ),
        (
            "PERSONAL_STAKES",
            "He walks through traffic without getting hurt.",
            "Alex struts confidently right down the middle of busy traffic as two speeding cars zoom past in both directions!",
            ["Alex"],
            {"Alex": "smiling"},
            {"Alex": "confident_strut"},
            "residential_street",
            ["wallet_money"],
            "medium_action",
            "footsteps_fast",
            "upbeat",
            ["traffic_cars"],
            {},
        ),
        (
            "PERSONAL_STAKES",
            "He even enters a casino and wins every single game.",
            "Inside the neon-lit casino, Alex yanks the spinning slot machine lever as golden jackpot coins rain down!",
            ["Alex"],
            {"Alex": "happy"},
            {"Alex": "pull_lever"},
            "casino",
            ["slot_machine"],
            "medium_action",
            "victory_fanfare",
            "upbeat",
            [],
            {},
        ),
        (
            "PERSONAL_STAKES",
            "But then he checks his watch. Only two minutes remain.",
            "Alex raises his wrist in sudden alarm beside the pulsing 02:00 REMAINING watch display.",
            ["Alex"],
            {"Alex": "surprised"},
            {"Alex": "check_watch"},
            "residential_street",
            ["lucky_watch"],
            "closeup_face",
            "tick_tock",
            "tense",
            [],
            {},
        ),
        # 4. PRICE [36-43s | BILLBOARD FALLS]
        (
            "PRICE",
            "Suddenly, a giant billboard falls towards him. He smiles because he knows he is still lucky.",
            "A towering billboard snaps and plunges from overhead as Alex stands below grinning confidently.",
            ["Alex", "Bystander"],
            {"Alex": "smiling", "Bystander": "scared"},
            {"Alex": "smug_dodge", "Bystander": "stand"},
            "residential_street",
            ["falling_billboard"],
            "low_angle_dramatic",
            "suspense_riser",
            "tense",
            ["light_flicker"],
            {},
        ),
        # 5. DARK_SECRET [43-49s | CRUSHES BYSTANDER]
        (
            "DARK_SECRET",
            "But the billboard misses him… And crushes the person standing behind him.",
            "The giant billboard slams violently into the street right behind Alex, knocking Bystander flat as Alex spins around in shock!",
            ["Alex", "Bystander"],
            {"Alex": "surprised", "Bystander": "scared"},
            {"Alex": "turn_shock", "Bystander": "crushed_fall"},
            "residential_street",
            ["billboard_crash"],
            "medium_action",
            "impact_boom",
            "dark_mystery",
            ["light_flicker"],
            {},
        ),
        # 6. LOOPHOLE [49-54s | BAD LUCK TRANSFER]
        (
            "LOOPHOLE",
            "Alex realizes something terrifying. The toffee does not prevent bad luck. It transfers his bad luck to everyone around him.",
            "Under flickering streetlamps, Alex panics as glowing crimson bad-luck waves radiate outward from him!",
            ["Alex", "Bystander"],
            {"Alex": "scared", "Bystander": "crying"},
            {"Alex": "panic_look", "Bystander": "react_sad"},
            "residential_street",
            ["bad_luck_waves", "lucky_watch"],
            "closeup_face",
            "heartbeat",
            "dark_mystery",
            ["light_flicker"],
            {},
        ),
        # 7. SAVE [54-60s | STRANGER TWIST]
        (
            "SAVE",
            "His watch hits zero zero zero zero. A stranger walks up to him and offers him another golden toffee.",
            "The watch flashes 00:00 EXPIRED as a dark-coated Stranger walks up under flickering light holding out a glowing golden toffee!",
            ["Alex", "Stranger"],
            {"Alex": "scared", "Stranger": "smiling"},
            {"Alex": "react_shock", "Stranger": "walk_offer"},
            "residential_street",
            ["watch_zero", "golden_toffee"],
            "over_shoulder",
            "gasp_sting",
            "dark_mystery",
            ["light_flicker"],
            {},
        ),
        (
            "SAVE",
            "He smiles and says: Want to be lucky too?",
            "Chilling close-up of the Stranger leaning in with an eerie grin beside the glowing golden toffee.",
            ["Stranger", "Alex"],
            {"Stranger": "smiling", "Alex": "scared"},
            {"Stranger": "whisper_lean", "Alex": "stand"},
            "residential_street",
            ["golden_toffee"],
            "closeup_face",
            "impact_boom",
            "dark_mystery",
            ["light_flicker"],
            {},
        ),
    ]

    lines: list[NarrationLine] = []
    for idx, entry in enumerate(lines_spec, start=1):
        beat, text, visual, chars, exprs, acts, env, line_props, cam, sfx, mood, env_acts, b_states = entry
        words = len(text.split())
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
                estimated_duration_sec=round(max(1.8, words / 3.6), 2),
                env_actions=env_acts,
                body_states=b_states,
            )
        )

    total_words = sum(len(l.narration_text.split()) for l in lines)
    est_dur = round(sum(l.estimated_duration_sec for l in lines), 2)
    script = StoryScript(
        story_id=story_id,
        idea=idea,
        lines=lines,
        total_words=total_words,
        estimated_duration_sec=est_dur,
        approved=True,
    )
    script.validation_report = validate_story_script(script)

    story_dir = stories_dir / story_id
    story_dir.mkdir(parents=True, exist_ok=True)
    (story_dir / "approved_idea.json").write_text(
        json.dumps({"story_id": story_id, "approved": True, "idea": idea.to_dict()}, indent=2),
        encoding="utf-8",
    )
    save_story_script(script, story_dir, scripts_out_dir)
    return story_id, script
