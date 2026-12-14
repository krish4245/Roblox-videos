# Copy-paste prompts

## 1. Beat sheet (do this first)
```
Do NOT write or change any component code yet.
Read CLAUDE.md, script.md and src/data/transcript.json.
Rewrite src/data/scenes.json:
- One beat per idea. Contiguous times, taken from transcript words.
- Each beat: triggerWord (a real spoken word inside the beat), animation (allowed list only),
  asset path + assetNote describing exactly what image/video is needed, sfx, and a `reason`.
- No beat over 3 seconds. First visible change within 1.5 seconds.
- Do not invent or draw assets. Use filenames I will supply.
Run `npm run validate`, fix errors, then STOP and show me the beat table for approval.
```

## 2. After you approve and add assets
```
Beat sheet approved. Assets are now in /public.
Run `npm run validate` (no missing assets allowed), then `npm run preview`.
Extract frames at every beat start and trigger word, view them, and fix anything cropped,
unreadable, or not landing on its word. Then report what you checked.
```

## 3. Fix timing that feels off
```
In beat <id> the animation lands too early/late. Check transcript.json for the exact word time,
fix triggerWord/startSec/endSec in scenes.json only (no component changes), re-validate, re-preview.
```

## 4. Make it feel more premium (one pass, no new rules broken)
```
Without adding new animation types: tune spring damping/stiffness in BeatView.tsx for punch-zoom
and text-pop, add subtle film grain overlay and vignette as a global overlay component,
keep everything driven by scenes.json. Show before/after frames.
```

## 5. Retention review of the script (before you build anything)
```
Read script.md like a viewer scrolling Shorts. List: (a) the hook promise, (b) every open loop,
(c) where an open loop closes, (d) any stretch over 6 seconds with no new information or visual idea,
(e) the payoff. Suggest edits. Do not touch code.
```
