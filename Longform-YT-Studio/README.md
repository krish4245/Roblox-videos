# Longform-YT-Studio (16:9 YouTube Explainers & Short Movies)

Dedicated `16:9` (`1280×720` preview → `1920×1080` final) production studio for **4+ minute** concept explainers, essays, and cinematic short movies—kept strictly separate from `Roblox-Story-Studio/` (`9:16` Shorts).

## Stack & Included Vendor Repos (`vendor_repos/`)
- **Remotion (`remotion_app/`):** Framer/Vox-style kinetic typography, glass stat cards, animated concept diagrams, staggered choreography, and 5-layer visual stacks (`claude-remotion-skill` + `remotion-dev/skills` + `htlin222/vox-styled-reels`).
- **Blender 5.3 Eevee (`cinema_engine/`):** `16:9` AgX color transform + Compositor `FOG_GLOW` Bloom + procedural `4 GB VRAM`-safe 3D scenes.
- **FFmpeg Editorial (`editing_engine/`):** `xfade` + J/L-cut timing, `slaycamera/luts` `.cube` color grading (`assets/luts/`), procedural grain, `earshot` 5ms RMS peak-synced SFX, clean lower-third ASS subtitles, and `-14 LUFS` YouTube mastering (`kajisho5/ffmpeg-skill` workflow).
- **Retention Architect (`core/story_engine/architect.py`):** 0–30s Hook (`yt-hook-scripter`), `4–6` chapters, `>= 240s` runtime, and visual mode rotation every `4–8s`.

## Quick Commands
```powershell
cd Longform-YT-Studio
.venv\Scripts\python.exe -m core.cli setup-check
.venv\Scripts\python.exe -m core.cli plan-longform --project-id my_doc --title "How Hidden Rules Control Everything" --topic "Emergent Incentives" --duration 260
.venv\Scripts\python.exe -m core.cli render-longform --project-id my_doc --stage preview
.venv\Scripts\python.exe -m core.cli render-longform --project-id my_doc --stage final --approve-preview
```
