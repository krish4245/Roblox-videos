# Remotion Beat Kit

A Remotion starter where **every animation is driven by word-level timestamps and a reviewed
beat sheet**, so Claude/Codex stops animating randomly and stops drawing fake assets.

## Quick start
```bash
npm install
npm run validate        # checks the sample beat sheet, lists missing assets
npm run dev             # opens Remotion Studio (missing assets show as labeled cards)
```
Needs Node 18+ (22+ recommended), FFmpeg, and Chrome/Chromium (Remotion downloads one on first run).

## Make your own video
1. Put your script in `script.md`. Record/generate the voiceover to `public/audio/voiceover.mp3`.
2. `pip install faster-whisper` then `npm run transcribe` (writes `src/data/transcript.json`).
3. Open Claude Code / Codex in this folder and paste **Prompt 1** from `PROMPTS.md`.
   It writes `src/data/scenes.json` and stops for your approval.
4. Add the assets listed in `missing-assets.md` (images, clips, sfx, music) under `public/`.
5. `npm run preview` (half-size fast render), check it, then `npm run render` (strict: refuses to
   render with missing assets) -> `out/video.mp4`.

## Layout
```
CLAUDE.md / AGENTS.md     rules the agent follows (same text for Claude Code and Codex)
PROMPTS.md                copy-paste prompts
script.md                 your script
src/data/scenes.json      THE beat sheet (timings, triggers, assets, animations)
src/data/transcript.json  word timestamps (sample until you run transcribe)
src/data/vocabulary.json  allowed animations
src/components/           BeatView (animations), Captions, Placeholder
scripts/                  validate-scenes.mjs, transcribe.py
public/                   images/ video/ audio/ sfx/
docs/HOOK_AND_RETENTION.md
```

## Switching to 16:9
Edit `meta.width/height` in `scenes.json` (1920x1080). Adjust caption font size in `Captions.tsx` if needed.

## Remotion licence
Free for individuals and small teams; companies above Remotion's thresholds need a paid licence.
