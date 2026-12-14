"""Tests for approval gate enforcement and blank image detection."""

from dataclasses import replace
import json
from pathlib import Path

import pytest
from PIL import Image

from core.config_loader import load_studio_config
from core.rendering_engine.blender_runner import is_image_blank
from core.rendering_engine.final_pipeline import run_final_render_pipeline


def test_blank_frame_detector(tmp_path: Path) -> None:
    blank = tmp_path / "blank.png"
    Image.new("RGB", (64, 64), (0, 0, 0)).save(blank)
    assert is_image_blank(blank) is True

    varied = tmp_path / "varied.png"
    img = Image.new("RGB", (64, 64), (20, 40, 80))
    for x in range(32):
        for y in range(32):
            img.putpixel((x, y), (240, 200, 50))
    img.save(varied)
    assert is_image_blank(varied) is False


def test_final_render_requires_explicit_approval(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = load_studio_config()
    monkeypatch.setattr(cfg, "paths", replace(cfg.paths, stories_dir=tmp_path / "stories"))
    story_dir = cfg.paths.stories_dir / "demo_story"
    story_dir.mkdir(parents=True)
    (story_dir / "approval.json").write_text(
        json.dumps({"story_id": "demo_story", "preview_ready": True, "preview_approved": False}),
        encoding="utf-8",
    )
    with pytest.raises(PermissionError):
        run_final_render_pipeline(cfg, "demo_story", approve_preview=False)
