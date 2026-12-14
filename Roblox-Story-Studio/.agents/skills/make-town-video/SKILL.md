---
name: make-town-video
description: >-
  Turn an approved town-rule story into a complete 9:16 Roblox animated video through
  the gated pipeline: script -> characters & assets -> 60-90 shots & storyboard ->
  voice & audio -> 480x854 preview -> explicit user approval -> 1080x1920 final render & QC.
---

# Workflow 3: `/make-town-video`

Use this skill when producing an animated video from an approved story in `stories/`.

## Stage A: Pre-Render & 480×854 Preview (Mandatory First)

1. Never jump straight to 1080×1920 final rendering. Run the preview pipeline first:
   ```powershell
   python -m core.cli make-town-video --story-id <story_id> --stage preview
   ```
2. This automatically executes:
   - 7-beat script generation + loophole consistency validation (`output/scripts/`).
   - Persistent character creation/loading (`assets/characters/`).
   - Missing environment & prop identification and Blender asset generation (`assets/environments/`, `assets/props/`).
   - 60–90 shot plan + storyboard contact sheet (`output/previews/<story_id>_storyboard.png`).
   - Narration synthesis + speed/pitch tuning + royalty-free music/SFX ducking (`output/audio/`).
   - Low-res `480×854` Blender Eevee preview render + FFmpeg assembly (`output/previews/<story_id>_preview.mp4`).
3. Present the script, storyboard contact sheet, and `480×854` preview video to the user.
4. **Strict Rule:** Ask the user to approve the preview or request edits (characters, script, shots, voice, camera, music, timing). Apply any requested changes and regenerate preview if edited.

## Stage B: Final 1080×1920 Render & Quality Control (After Explicit Approval)

1. Only after the user explicitly approves the preview, run:
   ```powershell
   python -m core.cli make-town-video --story-id <story_id> --stage final --approve-preview
   ```
2. This performs:
   - Disk space & VRAM safety verification.
   - Resumable, shot-by-shot `1080×1920` @ 30 FPS Blender Eevee rendering (`output/renders/<story_id>/`).
   - Final FFmpeg H.264 + AAC assembly (`output/final_videos/<story_id>.mp4`) and thumbnail (`output/thumbnails/<story_id>.png`).
   - Automated Quality Control (`core/rendering_engine/quality_control.py`) checking hook, 7 beats, loophole validity, character consistency, blank/broken shots, audio sync, and output specs.
3. Report all generated file paths and the full QC pass/fail report.
