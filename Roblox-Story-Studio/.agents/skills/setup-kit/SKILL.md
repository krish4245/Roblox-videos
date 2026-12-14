---
name: setup-kit
description: >-
  Run the Roblox Story Studio setup verification kit: verify Python, Blender, FFmpeg,
  GPU/Eevee rendering, sample Roblox characters, test environment, camera movement,
  character animation, voice TTS, and FFmpeg video assembly.
---

# Workflow 1: `/setup-kit`

Use this skill when setting up or verifying the Roblox Story Studio environment.

## Execution Steps

1. Ensure you are inside `Roblox-Story-Studio` and using its `.venv` Python interpreter (or create `.venv` and install `requirements.txt` if missing).
2. Run the automated setup verification CLI:
   ```powershell
   python -m core.cli setup-kit
   ```
3. The command executes and verifies:
   - Hardware, free disk space, Blender executable & `BLENDER_EEVEE` support, and FFmpeg/FFprobe availability.
   - Sample Roblox-style characters (persistent templates saved under `assets/characters/`).
   - A test environment (`residential_street`) with props.
   - Blender Eevee rendering of test frames, camera movement, and keyframe character animation.
   - Free voice TTS synthesis (`edge_tts` / `sapi`) + FFmpeg speed/pitch processing.
   - FFmpeg video assembly into a verified test clip under `output/previews/setup_test_preview.mp4`.
4. Inspect the generated setup report (`output/setup_report.json` and `output/setup_report.md`) and test renders.
5. **Strict Rule:** Do NOT mark setup complete unless every check passes without errors. Report any failing dependency or test clearly.
