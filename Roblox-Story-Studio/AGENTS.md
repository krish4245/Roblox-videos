# Roblox Story Studio — Agent Guidelines

This repository implements an autonomous AI-powered Roblox-style 3D animated storytelling studio targeting vertical 9:16 (1080×1920 @ 30 FPS) 2–3 minute town-rule videos.

## Core Rules for AI Agents

1. **Three Primary Workflows**
   - `/setup-kit`: Inspect hardware/dependencies, configure `.venv`, generate sample characters & test environment, run Blender Eevee + camera + animation + voice + FFmpeg tests, and report verified pass/fail results.
   - `/find-town-rule`: Generate 10 original 7-beat town-rule story ideas, score each on 7 dimensions (1–10), rank the top 3, recommend the #1 choice, and **WAIT for explicit user selection**. Never start producing a video before story approval.
   - `/make-town-video`: Convert the approved story into script → characters/assets → 60–90 shots + storyboard → voice + audio mix → **480×854 preview**. **WAIT for explicit user preview approval** before rendering the 1080×1920 final video.

2. **Hardware & Reliability Guardrails (RTX 3050 4 GB VRAM + 16 GB RAM)**
   - Always use Blender `BLENDER_EEVEE` (with `--factory-startup`) for rendering.
   - Keep procedural/generated textures `<= 1024 px` and geometry lightweight.
   - Always render scene-by-scene / shot-by-shot with resumable checkpoints in `output/renders/<story_id>/`.
   - Check disk space before rendering; preserve completed shots if a render is interrupted.

3. **Creative Integrity**
   - Every story must contain all 7 beats: `RULE`, `NORMAL_LIFE`, `PERSONAL_STAKES`, `PRICE`, `DARK_SECRET`, `LOOPHOLE`, `SAVE`.
   - The protagonist must win through intelligence and the exact wording of the town law — never superpowers.
   - Characters must be persistent and reusable across shots and stories (`assets/characters/`).
   - Never leave unexplained placeholders in final renders; auto-generate missing props/environments via Blender Python.
   - Follow `.agents/skills/living-town-animation/SKILL.md` on every story: full-body R6 locomotion (no foot sliding), 8–12 independent background NPCs on streets/plazas, 2-lane moving vehicles, full character-object interaction sequences, continuous camera movement, and 3-frame motion QC.

4. **Security & Verification**
   - Never hardcode API keys (use environment variables / `.env` excluded from VCS).
   - Never mark setup, preview, or QC as passed unless automated checks actually executed and passed.
