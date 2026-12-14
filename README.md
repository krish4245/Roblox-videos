# Roblox Videos — Unified AI Shorts & Long-Form Production Studio

Clone this repository in **Antigravity** (or Claude Code / Cursor / Codex) to generate complete **9:16 Roblox Story Shorts**, **16:9 Long-Form Explainers & Short Movies**, and **3D Mocap Dance Battles** using Blender Python, Remotion, FFmpeg, and neural TTS.

All agent skills are pre-wired in [`.agents/skills/`](.agents/skills/) and operating rules in [`AGENTS.md`](AGENTS.md).

---

## Workspace Architecture

| Folder | Purpose | Output Format |
|---|---|---|
| [`Roblox-Story-Studio/`](Roblox-Story-Studio/) | Automated "In This Town..." 7-beat story engine, R6/R15 rigs, living-town crowd/traffic, AR room shorts, and verification kit | `9:16` (`1080×1920`, 30 FPS) |
| [`Longform-YT-Studio/`](Longform-YT-Studio/) | 4+ minute YouTube explainers & cinematic short movies combining **Remotion** motion graphics + **Blender 5.3 Eevee (AgX + Glare)** + **FFmpeg J/L-cuts & LUT grading** | `16:9` (`1920×1080`, 30/60 FPS) |
| [`MYSTERY_MINDED_DANCE_BATTLE/`](MYSTERY_MINDED_DANCE_BATTLE/) | Reusable asset-first 3D dance tournament pipeline: canonical character rigs, Rokoko FBX retargeting, LED spotlight arena, non-dance `roblox rant` commentary, `-14 LUFS` mix, & high-CTR thumbnail maker | `16:9` (`1920×1080`, 30 FPS) |
| [`remotion-beat-kit/`](remotion-beat-kit/) | Beat-synchronized Remotion starter kit | `16:9` / `9:16` |
| [`In-This-Town-AI-Explainer/`](In-This-Town-AI-Explainer/) & [`In-This-Town-Explainer-Kit/`](In-This-Town-Explainer-Kit/) | Motion-graphics explainer templates & research playbooks | `16:9` / `9:16` |
| [`.agents/skills/`](.agents/skills/) | 9 specialized skills (`roblox-in-this-town`, `living-town-animation`, `cinema-camera-fx`, `find-town-rule`, `make-town-video`, `setup-kit`, `longform-yt-architect`, `framer-motion-explainer`, `cinema-edit-longform`) | Auto-discovered by AI agents |

---

## Prerequisites

1. **Blender 5.3+** (Eevee + AgX color management) — default expected path on Windows: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`
2. **FFmpeg & FFprobe** on `PATH` (for audio mastering, `.cube` LUT grading, and final MP4 assembly)
3. **Python 3.11+** (`PyYAML`, `Pillow`, `edge-tts`, `requests`, `python-dotenv`, `pytest`, optional `yt-dlp`)
4. **Node.js 18+** (only needed for Remotion motion-graphics projects in `Longform-YT-Studio/remotion_app/` and `remotion-beat-kit/`)
5. *(Optional for Mocap Dance Battles)* **Rokoko Studio Live for Blender** — clone into `MYSTERY_MINDED_DANCE_BATTLE/tools/rokoko-studio-live-blender`:
   ```bash
   git clone https://github.com/Rokoko/rokoko-studio-live-blender MYSTERY_MINDED_DANCE_BATTLE/tools/rokoko-studio-live-blender
   ```

---

## Quick Setup

### 1. Python Environments
For **Short-Form (`Roblox-Story-Studio`)**:
```bash
cd Roblox-Story-Studio
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt    # or install packages in pyproject.toml
```

For **Long-Form (`Longform-YT-Studio`)**:
```bash
cd Longform-YT-Studio
python -m venv .venv
pip install -e .
cd remotion_app && npm install
```

### 2. Optional Voice API Keys
Free **Edge-TTS (`edge-tts`)** works out of the box with zero API keys.
To also enable Fish Audio (e.g. `roblox rant` community voice) or ElevenLabs:
```bash
cp Roblox-Story-Studio/.env.example Roblox-Story-Studio/.env
# Add FISH_API_KEY=... and/or ELEVENLABS_API_KEY=... (never commit .env!)
```

---

## How to Produce Videos with Your AI Agent

### Make a Viral Short (`9:16`)
1. Run `/setup-kit` (or inspect `Roblox-Story-Studio/skills/setup-kit/SKILL.md`) to verify Blender, FFmpeg, and voice synthesis.
2. Run `/find-town-rule` to brainstorm and rank 10 original 7-beat town-rule ideas and approve your favorite.
3. Run `/make-town-video` to generate characters, storyboard, `480×854` preview -> approve -> `1080×1920` final MP4.

### Make a Long-Form Video (`16:9`, 4+ min)
1. Ask your agent to follow `.agents/skills/longform-yt-architect/SKILL.md` to script a 4–10 minute multi-chapter explainer or short movie inside `Longform-YT-Studio/`.
2. Combine Remotion kinetic graphics (`framer-motion-explainer`) + Blender 5.3 3D scenes + FFmpeg `.cube` LUT grading & `-14 LUFS` audio (`cinema-edit-longform`).

### Make Another 3D Dance Battle (`MYSTERY_MINDED_DANCE_BATTLE/`)
Swap the two contestants, music tracks, and Rokoko `.fbx` dance exports inside `MYSTERY_MINDED_DANCE_BATTLE/`:
1. `03_CHARACTERS/build_mm_characters.py` — generate rigged characters
2. `04_ANIMATIONS/retarget_rokoko_fbx.py` — trim calibration T-pose, enforce floor contact (`Z >= 0`), and loop Rokoko FBX dances cleanly
3. `05_ARENA/build_arena.py` & `06_SCENES/build_full_battle_scene.py` — build spotlighted arena & 5,400-frame multi-camera timeline
4. `09_EDITING/build_audio_master.py` — synthesize non-dance commentary + mix `-14 LUFS` master
5. `09_EDITING/assemble_battle_video.py` & `09_EDITING/make_thumbnail.py` — LUT grade, encode `1080p`, and generate thumbnail
