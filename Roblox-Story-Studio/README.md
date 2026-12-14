# Roblox Story Studio

An autonomous, modular AI-powered 3D animated storytelling studio that produces viral Roblox-style **Town Rule** vertical videos (9:16, 1080×1920 @ 30 FPS, 2–3 minutes) using **Python**, **Blender Python (`bpy`) + Eevee**, **Free/Optional TTS**, and **FFmpeg**.

---

## Architecture

```text
Roblox-Story-Studio/
├── AGENTS.md                   # Agent operating rules and guardrails
├── README.md                   # Project documentation
├── requirements.txt            # Python dependencies for isolated .venv
├── config/                     # Hardware, voice, and creative configuration
├── .agent/workflows/           # Platform-portable workflow definitions
├── skills/                     # Reusable AI agent skill definitions
├── core/                       # Modular Python engines
│   ├── cli.py                  # Platform-independent CLI entrypoint
│   ├── story_engine/           # 7-beat story ideas, scripts, loophole validator
│   ├── character_engine/       # Persistent Roblox-style character registry
│   ├── asset_engine/           # Reusable environments & props + missing asset builder
│   ├── shot_engine/            # 60–90 shot planner & storyboard contact sheet generator
│   ├── animation_engine/       # Keyframe, action, expression & lip-sync sequencer
│   ├── voice_engine/           # ElevenLabs (optional), Edge-TTS (free), SAPI (offline)
│   ├── audio_engine/           # Procedural royalty-free music/SFX + FFmpeg auto-ducking
│   └── rendering_engine/       # Headless Blender runner, 480×854 preview, 1080×1920 final, QC
├── blender/                    # Blender Python (bpy) builders & animators
├── assets/                     # Persistent characters, environments, props, music, SFX
├── stories/                    # Approved story specs & scripts
├── output/                     # Scripts, storyboards, previews, renders, audio, thumbnails, final MP4s
└── tests/                      # Automated unit & end-to-end integration tests
```

---

## Quick Start (Platform-Independent CLI)

1. **Create & activate an isolated virtual environment:**
   ```powershell
   cd Roblox-Story-Studio
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Run Setup & Verification (`/setup-kit`):**
   ```powershell
   python -m core.cli setup-kit
   ```
3. **Brainstorm & Rank 10 Town-Rule Stories (`/find-town-rule`):**
   ```powershell
   python -m core.cli find-town-rule --output stories/ideas_batch.json
   ```
4. **Produce Preview for an Approved Story (`/make-town-video`):**
   ```powershell
   python -m core.cli make-town-video --story-id <story_id> --stage preview
   ```
5. **After Inspecting & Approving Preview, Render Final 1080×1920 Video:**
   ```powershell
   python -m core.cli make-town-video --story-id <story_id> --stage final --approve-preview
   ```

---

## Using This Repo in Antigravity (For New Users)

1. **Open the `Roblox-Story-Studio` folder directly in Antigravity.** All studio skills (`.agents/skills/`: `roblox-in-this-town`, `setup-kit`, `find-town-rule`, `make-town-video`) and workflows (`.agent/workflows/`) are bundled inside the repo and discovered automatically.
2. **Prerequisites:** Python 3.10+, Blender (5.x Eevee recommended; auto-detected from `BLENDER_PATH`, `PATH`, or `Program Files/Blender Foundation`), and FFmpeg/FFprobe.
3. **Environment & Free/Optional Voiceover:** Copy `.env.example` to `.env`. Leave `ELEVENLABS_API_KEY` blank to use free Edge-TTS / offline Windows SAPI, or add your own ElevenLabs key.
4. **Included Sample Short Presets:**
   - `python -m core.cli init-shadow` — *"In This Town, You Can Detach Your Shadow"* (60s horror)
   - `python -m core.cli init-toffee` — *"In This Town, One Toffee Makes You The Luckiest Person Alive"* (60s horror/comedy)
   - `python -m core.cli init-heartbeats` — *"1 Million Heartbeats"* (60s)
   - `python -m core.cli init-monster` — *"Midnight Monster Question"* (50s)
5. **Privacy Note:** `.gitignore` excludes `.env`, `.venv/`, `output/` (all rendered `.mp4`s, frames, and audio), and `.blend` caches so only shareable code, assets, and skills are pushed to GitHub.

---

## Hardware Optimization (RTX 3050 4 GB VRAM + i5-11400H + 16 GB RAM)
- **Blender 5.3 Eevee (`BLENDER_EEVEE`)** with capped samples (16 preview / 32 final) and lightweight blocky geometry.
- **Resumable Shot-by-Shot Rendering** so interrupted renders resume without losing completed shots.
- **Preview Approval Gate** (`480×854`) before committing to full `1080×1920` production renders.
