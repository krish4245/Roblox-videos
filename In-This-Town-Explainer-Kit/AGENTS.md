# Project-local video skills and tools

When working from this folder, prefer the installed skills in `.agents/skills/`. Read the relevant `SKILL.md` and its referenced instructions before invoking that workflow.

## Installed skills

- `lemo-opuscar`: code-driven film styles and production library. The repository is vendored at `vendor/lemo-opuscar`; its skill is at `.agents/skills/lemo-opuscar/SKILL.md`.
- `video-shotcraft`: Remotion shot recipes, sound workflow, and promo pipeline. The repository is at `vendor/video-shotcraft`; skill copy at `.agents/skills/video-shotcraft/SKILL.md`.
- `pixelfx`: reusable pixel-art effects and a code-driven sprite renderer. Repository is at `vendor/pixelfx`; skill copy at `.agents/skills/pixelfx/SKILL.md`.

## Also requested (libraries / runtime integrations, not agent skills)

- `ManimCommunity/manim`: mathematical animation engine (`vendor/manim`). Python package prerequisites are in its official install guide. Use only for scenes where vector/math animation improves the explanation.
- `librosa/librosa`: audio-analysis library (`vendor/librosa`). Current GitHub main requires Python 3.13+; the machine Python used for this episode is 3.12. Install a compatible PyPI release into a project venv if/when audio-analysis work needs it.
- `ahujasid/mcp-for-blender`: Blender MCP server/add-on (`vendor/mcp-for-blender`). Requires Blender and `uv`; Blender is not currently available in this environment. Its setup command changes MCP-client configuration, so the repo is staged but the server is not configured globally.
- `pmndrs/react-three-rapier`: React Three Fiber physics package (`vendor/react-three-rapier`). It is a runtime dependency for a Three.js scene, not a standalone skill. Keep it in a dedicated scene package if a scene needs rigid-body physics; do not add it to Remotion unless that scene actually uses it.

The seven upstream repositories are preserved under `vendor/` for reference. No upstream install/setup scripts were run. The three skill directories are local to this kit; nothing was installed into global Codex skills or changed in the other video folders.
