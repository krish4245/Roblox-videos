"""Create a restrained, original 10-second ambient pulse for the intro preview."""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 48_000
DURATION = 10
random.seed(3)
samples = []

for i in range(RATE * DURATION):
    t = i / RATE
    fade_in = min(1.0, t / 0.45)
    fade_out = min(1.0, (DURATION - t) / 0.55)
    bed = (0.034 * math.sin(2 * math.pi * 110.0 * t)
           + 0.021 * math.sin(2 * math.pi * 164.81 * t + 0.3 * math.sin(t * 0.8))
           + 0.009 * math.sin(2 * math.pi * 329.63 * t)) * fade_in * fade_out
    for hit in (0.08, 1.25, 2.65, 4.75, 6.6, 8.05):
        age = t - hit
        if 0 <= age < 0.18:
            env = math.exp(-age * 21)
            bed += 0.075 * env * math.sin(2 * math.pi * (660 - 200 * age) * age)
    # Gentle airy swells under scene changes, kept well below the narration.
    for hit in (0.65, 3.1, 5.0, 7.15):
        age = t - hit
        if 0 <= age < 0.38:
            env = math.sin(math.pi * age / 0.38) ** 2
            bed += 0.008 * env * (random.random() * 2 - 1)
    left = max(-0.22, min(0.22, bed))
    right = max(-0.22, min(0.22, bed * 0.985))
    samples.append(struct.pack("<hh", int(left * 32767), int(right * 32767)))

out = Path(__file__).parent / "public" / "bed.wav"
out.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(out), "wb") as f:
    f.setnchannels(2)
    f.setsampwidth(2)
    f.setframerate(RATE)
    f.writeframes(b"".join(samples))
print(out)
