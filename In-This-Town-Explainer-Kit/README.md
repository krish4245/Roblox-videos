# In This Town Explainer Kit

A new, isolated 16:9 production project. It contains the research brief, seven-minute script, learner playbook, Remotion composition, procedural music bed, guide narration, and render/QC outputs. The visual example is original and Roblox-inspired; it does not reuse Roblox-Story-Studio content or another creator's characters.

The episode follows Maya through an original rule: **every promise becomes a glowing thread**. It explains the story format's possible retention mechanisms, shows the AI-assisted pipeline honestly, and demonstrates human direction through a continuity fix and payoff.

## Episode export

The complete episode is in `renders/In-This-Town-Explainer-final.mp4` (7:26, 1280×720, 30 fps, H.264/AAC). The guide voice uses Windows SAPI; replace it with your approved recording/voice before publishing. The final mix measures −14.0 LUFS / −1 dBTP. `RESEARCH.md` links sources and separates observed platform guidance from creative hypotheses.

The [final contact sheet](renders/final-contact-sheet.png) samples the cold open, story engine, story room, town, editing, QC, and payoff. See [QC report](QC_REPORT.md) for what was inspected and the visual pipeline limits.

```powershell
python build_music.py
ffmpeg -y -stream_loop -1 -i public\music-loop.wav -t 446.6 -c:a pcm_s16le -ar 48000 public\music.wav
$env:TEMP = (Resolve-Path .tmp).Path
$env:TMP = $env:TEMP
& ..\Longform-YT-Studio\remotion_app\node_modules\.bin\remotion.cmd render src\index.ts TownExplainer renders\town-explainer-preview.mp4 --public-dir=public --browser-executable='C:\Program Files\Google\Chrome\Application\chrome.exe' --codec=h264 --crf=18 --concurrency=4
```

The composition is 446.6 seconds to match the guide voice. Extract and inspect key frames and watch the rendered episode before calling it final. The title/thumbnail and 1920×1080 master belong after creative approval.
