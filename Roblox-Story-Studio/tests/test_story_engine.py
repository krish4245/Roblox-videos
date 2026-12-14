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


def test_cursed_dvd_story_and_animations(tmp_path: Path) -> None:
    from core.animation_engine.spring_solver import build_actor_spring_tracks
    from core.asset_engine.library import AssetLibrary
    from core.shot_engine.planner import build_shot_list
    from core.story_engine.custom_story import create_cursed_dvd_story

    story_id, script = create_cursed_dvd_story(tmp_path / "stories", tmp_path / "scripts")
    assert story_id == "cursed_dvd"
    assert script.validation_report["valid"] is True
    assert script.validation_report["beats_found"] == list(SEVEN_BEATS)

    shot_list = build_shot_list(script)
    assert 30 <= shot_list.total_shots <= 55
    assert any(s.environment == "electronics_store" for s in shot_list.shots)
    assert any("brainwashed" in s.body_states.values() for s in shot_list.shots)
    assert any("cut_to_black" in s.env_actions for s in shot_list.shots)

    for act in ("insert_dvd", "zombie_march", "tv_switch_off", "throw_dvd", "hammer_smash_act", "hug_embrace", "creepy_approach"):
        tracks = build_actor_spring_tracks(act, fps=24, frame_count=24)
        assert len(tracks["rarm_swing"]) == 24

    lib = AssetLibrary(tmp_path / "envs", tmp_path / "props")
    lib.ensure_baseline_library()
    manifest = lib.resolve_story_assets(script)
    assert not manifest.missing_assets


def test_crowd_planner_and_path_locomotion() -> None:
    from core.animation_engine.crowd_planner import generate_town_crowd
    from core.animation_engine.spring_solver import build_path_locomotion_tracks

    npcs, env_acts = generate_town_crowd(
        environment="residential_street",
        fps=24,
        frame_count=48,
        narration_text="Everyone in town walked down the busy street.",
        seed=1,
        min_npcs=10,
        camera_angle="establishing_wide",
    )
    assert len(npcs) >= 10
    assert "door_cycle" in env_acts
    assert any(abs(n["spring_track"]["root_x"][-1] - n["spring_track"]["root_x"][0]) > 2.0 for n in npcs)

    flee_npcs, _ = generate_town_crowd(
        environment="residential_street",
        fps=24,
        frame_count=48,
        narration_text="Everyone in town was running away in panic!",
        seed=2,
        min_npcs=8,
        camera_angle="establishing_wide",
    )
    assert sum(1 for n in flee_npcs if n["action"] == "run") >= 6

    path_track = build_path_locomotion_tracks([(-4.0, 1.0), (4.0, 1.0)], fps=24, frame_count=48, mode="walk")
    assert path_track["root_x"][0] < path_track["root_x"][-1]
    assert max(path_track["lleg_swing"]) > 30.0


def test_invisible_power_p1_story_and_props(tmp_path: Path) -> None:
    from core.asset_engine.library import AssetLibrary
    from core.shot_engine.planner import build_shot_list
    from core.story_engine.custom_story import create_invisible_power_p1_story

    story_id, script = create_invisible_power_p1_story(tmp_path / "stories", tmp_path / "scripts")
    assert story_id == "invisible_power_p1"
    assert script.validation_report["valid"] is True
    assert script.validation_report["beats_found"] == list(SEVEN_BEATS)

    shot_list = build_shot_list(script)
    assert 30 <= shot_list.total_shots <= 55
    assert any(s.environment == "bank_cctv" for s in shot_list.shots)
    assert any("invisible" in s.body_states.values() for s in shot_list.shots)
    assert any("black_tbc_card" in s.props for s in shot_list.shots)

    lib = AssetLibrary(tmp_path / "envs", tmp_path / "props")
    lib.ensure_baseline_library()
    manifest = lib.resolve_story_assets(script)
    assert not manifest.missing_assets


def test_gyatt_every_step_story_and_animations(tmp_path: Path) -> None:
    from core.animation_engine.spring_solver import build_actor_spring_tracks
    from core.asset_engine.library import AssetLibrary
    from core.shot_engine.planner import build_shot_list
    from core.story_engine.custom_story import create_gyatt_every_step_story

    story_id, script = create_gyatt_every_step_story(tmp_path / "stories", tmp_path / "scripts")
    assert story_id == "gyatt_every_step"
    assert script.validation_report["valid"] is True
    assert script.validation_report["beats_found"] == list(SEVEN_BEATS)

    shot_list = build_shot_list(script)
    assert 30 <= shot_list.total_shots <= 55
    assert any("gyatt_boom" in s.body_states.values() for s in shot_list.shots)
    assert any("earth_planet_boom" in s.props for s in shot_list.shots)
    assert any("the_end_skull_card" in s.props for s in shot_list.shots)

    for act in ("step_boom", "door_stuck_bounce"):
        tracks = build_actor_spring_tracks(act, fps=24, frame_count=24)
        assert len(tracks["rarm_swing"]) == 24

    lib = AssetLibrary(tmp_path / "envs", tmp_path / "props")
    lib.ensure_baseline_library()
    manifest = lib.resolve_story_assets(script)
    assert not manifest.missing_assets
