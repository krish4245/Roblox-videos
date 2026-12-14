"""Tests for persistent characters and reusable environment/prop asset library."""

from pathlib import Path

from core.asset_engine.library import AssetLibrary, DEFAULT_ENVIRONMENTS, DEFAULT_PROPS
from core.character_engine.models import SUPPORTED_EXPRESSIONS
from core.character_engine.registry import CharacterRegistry
from core.story_engine.idea_generator import generate_town_rule_ideas
from core.story_engine.script_writer import write_story_script


def test_character_persistence_and_expressions(tmp_path: Path) -> None:
    reg = CharacterRegistry(tmp_path / "chars")
    leo1 = reg.get_or_create("Leo", role="protagonist")
    leo2 = reg.get_or_create("Leo", role="protagonist")
    assert leo1.to_dict() == leo2.to_dict()
    assert len(SUPPORTED_EXPRESSIONS) == 9


def test_asset_library_detects_missing_story_assets(tmp_path: Path) -> None:
    lib = AssetLibrary(tmp_path / "envs", tmp_path / "props")
    lib.ensure_baseline_library()
    for env in DEFAULT_ENVIRONMENTS:
        assert lib.exists("environment", env)
    for prop in DEFAULT_PROPS:
        assert lib.exists("prop", prop)

    idea = generate_town_rule_ideas(count=10)[0]
    script = write_story_script("asset_test", idea)
    script.lines[0].props.append("wrist_voice_meter")
    manifest = lib.resolve_story_assets(script)
    assert "prop:wrist_voice_meter" in manifest.newly_generated_assets
    assert lib.exists("prop", "wrist_voice_meter")
