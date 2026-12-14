"""16:9 4+ minute chaptered story & concept-explainer blueprint architect and retention validator."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class VisualBeat:
    beat_number: int
    chapter_index: int
    chapter_title: str
    visual_mode: str  # "remotion_motion" | "blender_3d" | "title_card"
    narration_text: str
    headline: str
    subtitle: str = ""
    bullets: list[str] = field(default_factory=list)
    highlight_phrase: str = ""
    stat_value: int | None = None
    stat_suffix: str = "%"
    stat_label: str = ""
    theme_name: str = "dark_atelier"
    blender_scene_preset: str = "cyber_hall"
    camera_move: str = "slow_push_in"
    sfx_cue: str = "whoosh_transition"
    estimated_duration_sec: float = 6.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "VisualBeat":
        return cls(**raw)


@dataclass
class LongformProject:
    project_id: str
    title: str
    thumbnail_hook_text: str
    genre: str  # "explainer" | "short_movie" | "essay"
    aspect_ratio: str
    target_duration_sec: float
    lut_name: str
    beats: list[VisualBeat]
    total_words: int
    validation_report: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_id": self.project_id,
            "title": self.title,
            "thumbnail_hook_text": self.thumbnail_hook_text,
            "genre": self.genre,
            "aspect_ratio": self.aspect_ratio,
            "target_duration_sec": self.target_duration_sec,
            "lut_name": self.lut_name,
            "beats": [b.to_dict() for b in self.beats],
            "total_words": self.total_words,
            "validation_report": self.validation_report,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "LongformProject":
        return cls(
            project_id=raw["project_id"],
            title=raw["title"],
            thumbnail_hook_text=raw["thumbnail_hook_text"],
            genre=raw["genre"],
            aspect_ratio=raw.get("aspect_ratio", "16:9"),
            target_duration_sec=float(raw["target_duration_sec"]),
            lut_name=raw.get("lut_name", "slay-04-film.cube"),
            beats=[VisualBeat.from_dict(b) for b in raw["beats"]],
            total_words=int(raw["total_words"]),
            validation_report=dict(raw.get("validation_report", {})),
        )


def validate_longform_project(project: LongformProject, enforce_min_4min: bool = True) -> dict[str, Any]:
    """Validate 16:9 long-form retention rules: zero greeting intro, 4+ chapters, 4-8s mode variety, 4+ min runtime."""
    issues: list[str] = []
    if project.aspect_ratio != "16:9":
        issues.append(f"Expected 16:9 aspect ratio, got {project.aspect_ratio}")

    if project.beats:
        first_line = project.beats[0].narration_text.lower()
        for banned in ("hey guys", "welcome back", "before we begin", "smash subscribe", "like and subscribe"):
            if banned in first_line:
                issues.append(f"Hook contains banned slow-intro phrase: '{banned}'")
    else:
        issues.append("Project has zero visual beats.")

    chapters = sorted({b.chapter_index for b in project.beats})
    if enforce_min_4min:
        if len(chapters) < 4:
            issues.append(f"Expected at least 4 chapters for 4+ minute arc, found {len(chapters)}")
        est_total = sum(b.estimated_duration_sec for b in project.beats)
        if est_total < 240.0:
            issues.append(f"Total duration {est_total:.1f}s is below 240s (4-minute minimum).")

    longest_streak = 1
    curr_streak = 1
    for prev, curr in zip(project.beats, project.beats[1:]):
        if prev.visual_mode == curr.visual_mode:
            curr_streak += 1
            longest_streak = max(longest_streak, curr_streak)
        else:
            curr_streak = 1
    if longest_streak > 4:
        issues.append(f"Visual mode repeats {longest_streak} consecutive beats without mode reset.")

    return {
        "valid": len(issues) == 0,
        "chapters": len(chapters),
        "total_beats": len(project.beats),
        "estimated_duration_sec": round(sum(b.estimated_duration_sec for b in project.beats), 2),
        "total_words": project.total_words,
        "issues": issues,
    }


def generate_longform_blueprint(
    project_id: str,
    title: str,
    topic: str,
    genre: str = "explainer",
    target_duration_sec: float = 260.0,
) -> LongformProject:
    """Scaffold a structured 4+ minute (240s+) multi-chapter 16:9 blueprint mixing Remotion & Blender 3D."""
    chapters = [
        ("CHAPTER 01", "The Hidden Paradox", "dark_atelier"),
        ("CHAPTER 02", "How It Actually Works", "vox_paper"),
        ("CHAPTER 03", "Where Everything Breaks", "noir_cinema"),
        ("CHAPTER 04", "The Counterintuitive Solution", "dark_atelier"),
    ]
    modes = ("remotion_motion", "blender_3d", "remotion_motion", "remotion_motion", "blender_3d")
    beats: list[VisualBeat] = []
    beat_num = 1
    # ~10 beats per chapter -> ~40 beats * 6.5s = 260s (~4m 20s)
    beats_per_ch = max(10, int(round((target_duration_sec / 6.5) / len(chapters))))

    for ch_idx, (ch_tag, ch_name, theme_name) in enumerate(chapters, start=1):
        beats.append(
            VisualBeat(
                beat_number=beat_num,
                chapter_index=ch_idx,
                chapter_title=ch_name,
                visual_mode="remotion_motion" if ch_idx > 1 else "remotion_motion",
                narration_text=(
                    f"{topic} changes faster than almost anyone realizes, and in the next four minutes you will see the exact mechanism behind it."
                    if ch_idx == 1
                    else f"Which leads straight to {ch_name.lower()}—where the real pattern behind {topic} finally shows itself."
                ),
                headline=title if ch_idx == 1 else ch_name,
                subtitle=f"{ch_tag} — {topic}",
                highlight_phrase=ch_name.split()[-1],
                theme_name=theme_name,
                sfx_cue="impact_boom" if ch_idx == 1 else "whoosh_transition",
                estimated_duration_sec=6.5,
            )
        )
        beat_num += 1
        for sub_i in range(1, beats_per_ch):
            mode = modes[(beat_num + sub_i) % len(modes)]
            is_stat = (sub_i % 4 == 2)
            scene_type_hint = "stat_callout" if is_stat else ("concept_diagram" if sub_i % 3 == 0 else "vox_quote")
            beats.append(
                VisualBeat(
                    beat_number=beat_num,
                    chapter_index=ch_idx,
                    chapter_title=ch_name,
                    visual_mode=mode,
                    narration_text=(
                        f"Look closely at step {sub_i} in {ch_name.lower()}: small compounding shifts inside {topic} stack silently until the entire outcome flips."
                    ),
                    headline=f"{ch_name}: Stage {sub_i}",
                    subtitle=f"{scene_type_hint.replace('_', ' ').title()} · {topic}",
                    bullets=[f"Signal {sub_i}.1", f"Pivot {sub_i}.2", f"Outcome {sub_i}.3"] if scene_type_hint == "concept_diagram" else [],
                    stat_value=min(98, 42 + beat_num) if is_stat else None,
                    stat_label="MEASURED IMPACT" if is_stat else "",
                    highlight_phrase="compounding shifts",
                    theme_name=theme_name,
                    blender_scene_preset="architect_monolith" if ch_idx % 2 else "neon_corridor",
                    camera_move="orbit_right" if sub_i % 2 else "slow_push_in",
                    sfx_cue="comedy_pop" if is_stat else "whoosh_transition",
                    estimated_duration_sec=6.5,
                )
            )
            beat_num += 1

    total_words = sum(len(b.narration_text.split()) for b in beats)
    proj = LongformProject(
        project_id=project_id,
        title=title,
        thumbnail_hook_text=title.split(":")[0][:28].upper(),
        genre=genre,
        aspect_ratio="16:9",
        target_duration_sec=round(sum(b.estimated_duration_sec for b in beats), 2),
        lut_name="slay-04-film.cube",
        beats=beats,
        total_words=total_words,
    )
    proj.validation_report = validate_longform_project(proj, enforce_min_4min=True)
    return proj


def save_longform_project(project: LongformProject, projects_dir: Path) -> Path:
    proj_dir = projects_dir / project.project_id
    proj_dir.mkdir(parents=True, exist_ok=True)
    out = proj_dir / "blueprint.json"
    out.write_text(json.dumps(project.to_dict(), indent=2), encoding="utf-8")
    return out
