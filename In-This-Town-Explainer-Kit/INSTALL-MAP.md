# Image repository install map

The screenshot lists a mix of skills and software components. The repository files are in `vendor/`; actual `SKILL.md` directories are copied into `.agents/skills/` so a coding agent opened in this folder can discover them.

| Repository | What it is | Local installation |
|---|---|---|
| `lemomo-ai/lemo-opuscar` | Agent skill + code-film style library | Skill in `.agents/skills/lemo-opuscar`; source in `vendor/lemo-opuscar` |
| `ManimCommunity/manim` | Python animation engine | Source in `vendor/manim`; runtime not installed into a venv |
| `patch-gg/pixelfx` | Agent skill + pixel effects/code renderer | Skill in `.agents/skills/pixelfx`; source in `vendor/pixelfx` |
| `librosa/librosa` | Python audio-analysis library | Source in `vendor/librosa`; runtime not installed; current main requires Python 3.13+ |
| `Vincentwei1021/video-shotcraft` | Remotion video skill + shot-card library | Skill in `.agents/skills/video-shotcraft`; source in `vendor/video-shotcraft` |
| `ahujasid/mcp-for-blender` | Blender add-on + MCP server | Source in `vendor/mcp-for-blender`; not activated because Blender is unavailable and its installer edits client configuration |
| `pmndrs/react-three-rapier` | Physics package for React Three Fiber | Source in `vendor/react-three-rapier`; add as a package dependency only for a scene that needs physics |

## Why packages aren't all installed together

Manim, librosa, and React Three Rapier serve different rendering/audio stacks. Keeping three competing stacks in one app environment makes dependency conflicts harder to debug and does not improve the current Remotion film automatically. The reusable skills and full source repositories are installed locally; use their documented runtimes in isolated environments when a production scene needs them.

No user-level plugin, Codex MCP, or global skill settings were modified. Network downloads were only Git clones into this folder.
