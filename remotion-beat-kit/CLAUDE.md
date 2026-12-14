# Rules for this project (Claude Code reads this automatically)

This is a Remotion project where **timing comes from data, not from guesses**.
Follow these rules on every task. If a request conflicts with them, say so and ask.

## The pipeline (never skip steps, never reorder)
1. `script.md`: hook-first script, one idea per sentence.
2. Voiceover goes in `public/audio/voiceover.mp3`.
3. `npm run transcribe` creates `src/data/transcript.json` (word-level timestamps).
4. Write `src/data/scenes.json` (the beat sheet). **STOP and wait for the user to approve it.**
5. Only after approval: adjust components if needed. The composition already reads `scenes.json`.
6. `npm run validate`, then `npm run preview`, then inspect frames (see QA), then `npm run render`.

## Timing rules
- All timings come from `transcript.json`. Never hardcode seconds or frames in components.
- Every animation fires on its `triggerWord` (the spoken word), not at a random moment.
- A visual change is allowed only when the narration changes idea or hits a key word.
  Every beat needs a `reason` that points at the narration. No reason, no beat.
- No beat longer than `meta.maxBeatSec` (3s). Split it.
- Hook: something visibly changes within the first 1.5 seconds.
- Filler words ("the", "and", "so") never trigger animation.

## Animation vocabulary (use ONLY these, in `src/data/vocabulary.json`)
- `punch-zoom`: fast zoom-in on a key noun
- `text-pop`: on-screen text springs in on the emphasised word
- `hard-cut`: a straight cut at a new idea, no motion
- `shake`: short shake on a shock or twist word
- `slow-push`: slow zoom across the beat to build tension
- `none`: static
Do not invent new animations. If one is truly needed, propose it first, add it to the
vocabulary file, `BeatView.tsx` and the validator together, and tell the user.

## Assets: no code-drawn art
- NEVER draw illustrations, characters, scenes or icons with SVG/CSS/canvas.
- Use only files in `public/images`, `public/video`, `public/audio`, `public/sfx`.
- If an asset is missing, leave the beat pointing at its intended filename. The renderer
  shows a labeled MISSING ASSET card, and `missing-assets.md` lists what to supply.
  Describe each needed asset in `assetNote` (subject, framing, mood).
- Code is allowed only for: text, captions, simple UI shapes (bars, arrows), transitions.

## Style
- One look for the whole video: colours/fonts from `scenes.json -> style`. No per-scene styling.
- Vertical 1080x1920 by default (change `meta` for 16:9). Keep text inside safe margins.
- Captions are word-synced from the transcript; do not re-time them by hand.

## QA before saying "done"
1. `npm run validate` passes with no errors.
2. `npm run preview`, then extract frames at each beat start and at each trigger word:
   `ffmpeg -ss <sec> -i out/preview.mp4 -frames:v 1 out/check-<sec>.png`
3. View those frames. Check: text readable, nothing cropped, animation visibly lands on the word.
4. Report problems you found and fixed. Never claim it works without having looked at frames.

## Editing
- To change timing or visuals, edit `scenes.json` (data), not component code.
- To change look/feel of an animation, edit `src/components/BeatView.tsx` once; it applies everywhere.
