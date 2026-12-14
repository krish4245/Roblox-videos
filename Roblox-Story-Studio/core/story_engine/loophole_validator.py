"""Automated structural, hook, and loophole logic validator for 7-beat scripts."""

from __future__ import annotations

from typing import Any

from core.story_engine.models import SEVEN_BEATS, StoryScript


_FORBIDDEN_SUPERPOWER_TERMS = (
    "superpower",
    "superpowers",
    "laser eyes",
    "magic wand",
    "cast a spell",
    "teleported",
    "flew into space",
    "time machine",
)


def validate_story_script(script: StoryScript) -> dict[str, Any]:
    """Validate 7-beat presence, beat order, hook strength, no superpowers, and loophole grounding."""
    issues: list[str] = []
    present_beats: list[str] = []
    for line in script.lines:
        if not present_beats or present_beats[-1] != line.beat:
            present_beats.append(line.beat)

    missing_beats = [beat for beat in SEVEN_BEATS if beat not in present_beats]
    if missing_beats:
        issues.append(f"Missing required story beats: {missing_beats}")

    # Verify ordered progression of the 7 beats
    beat_positions = [present_beats.index(b) for b in SEVEN_BEATS if b in present_beats]
    if beat_positions != sorted(beat_positions):
        issues.append(f"Beats are out of canonical order: {present_beats}")

    # Check opening hook alignment
    if not script.lines:
        issues.append("Script has no narration lines.")
        first_line = ""
    else:
        first_line = script.lines[0].narration_text.lower()
        town_lower = script.idea.town_name.lower()
        if town_lower not in first_line and "in this town" not in first_line:
            issues.append("Opening hook line does not introduce the town or 'In this town' premise immediately.")
        if len(first_line.split()) > 32:
            issues.append("Opening hook sentence is too long for fast vertical retention.")

    # Check visual instruction completeness
    missing_visuals = [l.line_number for l in script.lines if not l.visual_instruction.strip()]
    if missing_visuals:
        issues.append(f"Lines missing visual instructions: {missing_visuals}")

    # Check no superpower shortcuts in LOOPHOLE / SAVE
    resolution_text = " ".join(
        l.narration_text.lower() for l in script.lines if l.beat in ("LOOPHOLE", "SAVE")
    )
    for term in _FORBIDDEN_SUPERPOWER_TERMS:
        if term in resolution_text and f"no {term}" not in resolution_text and f"zero {term}" not in resolution_text:
            issues.append(f"Resolution uses forbidden superpower shortcut: '{term}'")

    # Check loophole references exact rule wording / keywords (unless story is explicitly a horror twist)
    is_horror_twist = script.idea.clever_loophole.strip().upper().startswith("HORROR_TWIST:")
    rule_text = (script.idea.rule_exact_wording + " " + script.idea.strange_rule).lower()
    loophole_text = (script.idea.clever_loophole + " " + resolution_text).lower()
    keywords = [kw.lower() for kw in script.idea.loophole_keywords if kw.strip()]
    matched_keywords = [kw for kw in keywords if kw in loophole_text]
    if not is_horror_twist:
        if keywords and not matched_keywords:
            issues.append("Loophole does not reference any keywords from the established town rule.")
        if "wording" not in loophole_text and "exact" not in loophole_text and not any(
            w in rule_text for w in matched_keywords
        ):
            issues.append("Loophole is not clearly anchored to the exact wording of the town rule.")

    # Check pacing target (supports both 60s Shorts >= 120 words and 2-3m stories >= 280 words)
    min_words = 75 if script.estimated_duration_sec <= 45.0 else (120 if script.estimated_duration_sec <= 80.0 else 280)
    if script.total_words < min_words:
        issues.append(f"Script too short ({script.total_words} words, minimum {min_words}).")

    return {
        "valid": len(issues) == 0,
        "beats_found": present_beats,
        "missing_beats": missing_beats,
        "matched_loophole_keywords": matched_keywords,
        "total_words": script.total_words,
        "estimated_duration_sec": script.estimated_duration_sec,
        "issues": issues,
    }
