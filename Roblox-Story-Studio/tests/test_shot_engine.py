"""Tests for 60-90 shot planning and storyboard contact sheet generation."""

from pathlib import Path

from PIL import Image

from core.shot_engine.planner import build_shot_list
from core.shot_engine.storyboard import generate_storyboard_contact_sheet
from core.story_engine.idea_generator import generate_town_rule_ideas
from core.story_engine.script_writer import write_story_script


def test_shot_count_variety_and_storyboard(tmp_path: Path) -> None:
    idea = generate_town_rule_ideas(count=10)[0]
    script = write_story_script("shot_test", idea)
    shot_list = build_shot_list(script, target_min_shots=60, target_max_shots=90)
    assert 60 <= shot_list.total_shots <= 90

    for prev, curr in zip(shot_list.shots, shot_list.shots[1:]):
        assert not (prev.camera_angle == curr.camera_angle and prev.camera_movement == curr.camera_movement)

    moves_used = {s.camera_movement for s in shot_list.shots}
    assert any(m in moves_used for m in ("dolly_zoom", "crash_zoom", "drone_orbit", "snorricam"))

    sheet_path = tmp_path / "storyboard.png"
    generate_storyboard_contact_sheet(shot_list, sheet_path, columns=5, cell_w=120, cell_h=214)
    assert sheet_path.is_file()
    with Image.open(sheet_path) as img:
        assert img.width > 500 and img.height > 1000
