"""Tests for 10-idea generator, 7-beat script writer, and loophole validator."""

from pathlib import Path

from core.story_engine.idea_generator import approve_idea, generate_town_rule_ideas, save_ideas_batch
from core.story_engine.loophole_validator import validate_story_script
from core.story_engine.models import SEVEN_BEATS
from core.story_engine.script_writer import write_story_script


def test_generate_ten_ranked_ideas(tmp_path: Path) -> None:
    ideas = generate_town_rule_ideas(count=10)
    assert len(ideas) == 10
    assert ideas[0].rank == 1 and ideas[0].recommended is True
    assert all(not idea.recommended for idea in ideas[1:])
    for idea in ideas:
        assert idea.story_title and idea.town_name and idea.strange_rule
        assert idea.opening_narration_hook and idea.clever_loophole and idea.hidden_secret
        assert idea.scores is not None
        assert 7 <= idea.scores.total_score <= 70

    saved = save_ideas_batch(ideas, tmp_path / "ideas.json")
    assert saved.is_file()
    assert saved.with_suffix(".md").is_file()
    story_id, approved_path = approve_idea(saved, 1, tmp_path / "stories")
    assert story_id
    assert approved_path.is_file()


def test_script_has_seven_beats_and_valid_loophole() -> None:
    idea = generate_town_rule_ideas(count=10)[0]
    script = write_story_script("test_story", idea)
    assert script.validation_report["valid"] is True
    assert script.validation_report["beats_found"] == list(SEVEN_BEATS)
    assert all(line.visual_instruction.strip() for line in script.lines)


def test_loophole_validator_rejects_superpowers() -> None:
    idea = generate_town_rule_ideas(count=10)[0]
    script = write_story_script("test_story_bad", idea)
    script.lines[-2].narration_text = "Then Leo used laser eyes and a magic wand to win."
    report = validate_story_script(script)
    assert report["valid"] is False
    assert any("superpower" in issue.lower() for issue in report["issues"])


def test_detached_shadow_story_and_new_animations(tmp_path: Path) -> None:
    from core.animation_engine.spring_solver import build_actor_spring_tracks
    from core.shot_engine.planner import build_shot_list
    from core.story_engine.custom_story import create_detached_shadow_story

    story_id, script = create_detached_shadow_story(tmp_path / "stories", tmp_path / "scripts")
    assert story_id == "detached_shadow"
    assert script.validation_report["valid"] is True
    assert script.validation_report["beats_found"] == list(SEVEN_BEATS)

    shot_list = build_shot_list(script)
    assert 30 <= shot_list.total_shots <= 55
    assert any("door_slam" in s.env_actions or "window_close" in s.env_actions for s in shot_list.shots)
    assert any("transparent_feet" in s.body_states.values() for s in shot_list.shots)

    for act in ("reach_door", "close_window", "sweep", "shadow_rise", "panic_look", "step_sunlight", "eat_toffee", "dive_pool", "pull_lever", "crushed_fall"):
        tracks = build_actor_spring_tracks(act, fps=24, frame_count=24)
        assert len(tracks["rarm_swing"]) == 24


def test_lucky_toffee_story_and_environments(tmp_path: Path) -> None:
    from core.asset_engine.library import AssetLibrary
    from core.shot_engine.planner import build_shot_list
    from core.story_engine.custom_story import create_lucky_toffee_story

    story_id, script = create_lucky_toffee_story(tmp_path / "stories", tmp_path / "scripts")
    assert story_id == "lucky_toffee"
    assert script.validation_report["valid"] is True
    assert script.validation_report["beats_found"] == list(SEVEN_BEATS)

    shot_list = build_shot_list(script)
    assert 30 <= shot_list.total_shots <= 55
    assert any(s.environment == "rooftop_pool" for s in shot_list.shots)
    assert any(s.environment == "casino" for s in shot_list.shots)
    assert any("pool_splash" in s.env_actions for s in shot_list.shots)

    lib = AssetLibrary(tmp_path / "envs", tmp_path / "props")
    lib.ensure_baseline_library()
    manifest = lib.resolve_story_assets(script)
    assert not manifest.missing_assets
