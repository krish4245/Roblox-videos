#!/usr/bin/env node
// Validates the beat sheet against the transcript and the rules in CLAUDE.md.
// Also records which asset files really exist (src/data/assets-present.json)
// so the renderer shows labeled placeholders instead of crashing or faking art.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));
const strict = process.argv.includes('--strict');

const scenes = read('src/data/scenes.json');
const transcript = read('src/data/transcript.json');
const vocab = read('src/data/vocabulary.json');
const {meta, beats} = scenes;
const words = transcript.words;
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9']/g, '');

const errors = [];
const warns = [];
const err = (m) => errors.push(m);
const warn = (m) => warns.push(m);

const exists = (rel) => !!rel && fs.existsSync(path.join(root, 'public', rel));
const present = {};
const missing = [];
const missingSfx = new Set();

if (transcript.sample) warn('transcript.json is SAMPLE data. Run `npm run transcribe` on your real voiceover.');
if (!beats.length) err('No beats in scenes.json');

let prevEnd = 0;
const events = []; // moments where something visibly changes

beats.forEach((b, i) => {
  const tag = `${b.id ?? '#' + i}`;
  const dur = b.endSec - b.startSec;

  if (!vocab.animations.includes(b.animation))
    err(`${tag}: animation "${b.animation}" is not in the allowed list (${vocab.animations.join(', ')})`);
  if (!vocab.assetTypes.includes(b.assetType))
    err(`${tag}: assetType "${b.assetType}" is not allowed. Code-drawn art is forbidden; use image | video | none`);
  if (!b.reason || b.reason.trim().length < 8)
    err(`${tag}: "reason" is required. Tie this visual change to something in the narration.`);
  if (dur <= 0) err(`${tag}: endSec must be greater than startSec`);
  if (dur > meta.maxBeatSec + 1e-6)
    err(`${tag}: lasts ${dur.toFixed(2)}s, over the ${meta.maxBeatSec}s limit without a visual change. Split it.`);
  if (Math.abs(b.startSec - prevEnd) > 0.06)
    (b.startSec < prevEnd ? err : warn)(`${tag}: starts at ${b.startSec}s but previous beat ended at ${prevEnd}s (overlap/gap)`);
  prevEnd = b.endSec;

  // trigger word must really be spoken inside the beat
  let trigSec = b.startSec;
  if (b.triggerWord) {
    const t = norm(b.triggerWord);
    const hit = words.find((w) => w.start >= b.startSec - 0.05 && w.start <= b.endSec && norm(w.word) === t);
    if (hit) trigSec = hit.start;
    else warn(`${tag}: trigger word "${b.triggerWord}" is not spoken inside ${b.startSec}-${b.endSec}s. It will fire at beat start.`);
  } else if (['punch-zoom', 'shake', 'text-pop'].includes(b.animation)) {
    warn(`${tag}: "${b.animation}" has no triggerWord. It will fire at beat start.`);
  }

  events.push(b.startSec);
  if (['punch-zoom', 'shake', 'text-pop'].includes(b.animation)) events.push(trigSec);

  // assets
  if (b.assetType !== 'none') {
    if (!b.asset) err(`${tag}: assetType "${b.assetType}" needs an "asset" path`);
    else {
      const ok = exists(b.asset);
      present[b.asset] = ok;
      if (!ok) missing.push({id: b.id, file: b.asset, note: b.assetNote ?? ''});
    }
  }
  if (b.sfx) {
    present[b.sfx] = exists(b.sfx);
    if (!present[b.sfx]) missingSfx.add(b.sfx);
  }
});

if (missingSfx.size) warn(`${missingSfx.size} sound effect file(s) missing, beats will be silent: ${[...missingSfx].join(', ')}`);

// hook rule: something must change within the first 1.5s
const firstChange = events.filter((t) => t > 0.05).sort((a, b) => a - b)[0];
if (firstChange === undefined || firstChange > 1.5)
  err(`Hook: first visible change happens at ${firstChange?.toFixed(2)}s. It must happen within 1.5s.`);

// narration coverage
const lastWord = words.length ? words[words.length - 1].end : 0;
const lastBeat = beats.length ? beats[beats.length - 1].endSec : 0;
if (lastBeat < lastWord - 0.1) err(`Beats end at ${lastBeat}s but narration runs until ${lastWord.toFixed(2)}s`);

// audio files
for (const key of ['audio', 'music']) {
  if (meta[key]) {
    present[meta[key]] = exists(meta[key]);
    if (!present[meta[key]]) warn(`meta.${key} "${meta[key]}" not found in /public (video will render silent for it)`);
  }
}

fs.writeFileSync(path.join(root, 'src/data/assets-present.json'), JSON.stringify(present, null, 2));

// missing-assets.md
const md = ['# Missing assets', '', missing.length ? 'Add these files under /public, then re-run `npm run validate`.' : 'None. All referenced assets exist.', ''];
if (missingSfx.size) md.push('', '## Sound effects', ...[...missingSfx].map((f) => `- [ ] \`public/${f}\``), '');
for (const m of missing) md.push(`- [ ] \`public/${m.file}\` (beat ${m.id})${m.note ? ': ' + m.note : ''}`);
fs.writeFileSync(path.join(root, 'missing-assets.md'), md.join('\n') + '\n');

console.log(`Beats: ${beats.length} | Duration: ${lastBeat.toFixed(1)}s | Missing assets: ${missing.length}`);
warns.forEach((w) => console.log('  warn  ' + w));
errors.forEach((e) => console.log('  ERROR ' + e));
if (missing.length) console.log('  See missing-assets.md');

if (errors.length) {
  console.log(`\n${errors.length} error(s). Fix scenes.json before building.`);
  process.exit(1);
}
if (strict && missing.length) {
  console.log('\n--strict: refusing to render with missing assets.');
  process.exit(1);
}
console.log('Beat sheet OK.');
