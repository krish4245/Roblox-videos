"""Create a short, original warm ambient bed for looping under the guide VO."""
import math
import struct
import wave
from pathlib import Path

rate = 48_000
seconds = 8
path = Path(__file__).parent / "public" / "music-loop.wav"
path.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(path), "wb") as out:
    out.setnchannels(2)
    out.setsampwidth(2)
    out.setframerate(rate)
    block = bytearray()
    for i in range(rate * seconds):
        t = i / rate
        env = min(1, t / .7, (seconds - t) / .7)
        slow = .74 + .26 * math.sin(2 * math.pi * t / seconds)
        v = env * slow * (.032 * math.sin(2 * math.pi * 110 * t)
             + .021 * math.sin(2 * math.pi * 164.81 * t + .15 * math.sin(t))
             + .012 * math.sin(2 * math.pi * 220 * t)
             + .007 * math.sin(2 * math.pi * 329.63 * t))
        s = max(-32767, min(32767, int(v * 32767)))
        block.extend(struct.pack("<hh", s, int(s * .985)))
        if len(block) >= rate * 4:
            out.writeframesraw(block)
            block.clear()
    if block:
        out.writeframesraw(block)
print(path)
