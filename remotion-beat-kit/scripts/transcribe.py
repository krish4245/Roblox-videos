#!/usr/bin/env python3
"""Word-level timestamps for your voiceover -> src/data/transcript.json

Setup:  pip install faster-whisper
Usage:  python3 scripts/transcribe.py [--audio public/audio/voiceover.mp3] [--model small] [--lang en]
"""
import argparse, json, sys

ap = argparse.ArgumentParser()
ap.add_argument("--audio", default="public/audio/voiceover.mp3")
ap.add_argument("--out", default="src/data/transcript.json")
ap.add_argument("--model", default="small", help="tiny/base/small/medium/large-v3")
ap.add_argument("--lang", default="en")
args = ap.parse_args()

try:
    from faster_whisper import WhisperModel
except ImportError:
    sys.exit("Install first:  pip install faster-whisper")

model = WhisperModel(args.model, compute_type="int8")
segments, info = model.transcribe(args.audio, word_timestamps=True, language=args.lang)

words = []
for seg in segments:
    for w in seg.words:
        text = w.word.strip()
        if text:
            words.append({"word": text, "start": round(w.start, 3), "end": round(w.end, 3)})

with open(args.out, "w") as f:
    json.dump({"words": words}, f, indent=1)

print(f"Wrote {len(words)} words to {args.out} (audio length ~{info.duration:.1f}s)")
print("Next: re-time scenes.json beats to these words, then `npm run validate`.")
