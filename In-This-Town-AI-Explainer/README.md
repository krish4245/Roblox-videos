# In This Town: AI explainer

An isolated, 16:9 Remotion preview project for a planned seven-minute explainer. The existing `Longform-YT-Studio` repo supplies the installed Remotion runtime; this project imports that runtime by relative path so its setup stays untouched. The motion-skill library and Roblox-Story-Studio assets are read-only references for this work. Preview narration uses the machine's built-in SAPI voice as a temporary guide track.

## Preview

`renders/in-this-town-intro.mp4` is the 10-second approval preview at 1280×720 / 30 fps. The first section establishes the central mystery, the production cards reveal how a sentence becomes a world, and the last frame lands the episode title.

Narration draft:

> One strange rule. A whole town. One twist. How does AI turn a sentence into an “In This Town” story? Here’s the pipeline.

The 7-minute episode should continue from the intro into the actual process, with an on-screen demo and careful distinction between fully generated, AI-assisted, and manually animated work. See [Research Notes](research-notes.md) for the evidence and provisional chapter spine.

## Render

From `Longform-YT-Studio/remotion_app`, run:

```powershell
& .\node_modules\.bin\remotion.cmd render ..\..\In-This-Town-AI-Explainer\src\index.ts InThisTownIntro ..\..\In-This-Town-AI-Explainer\renders\in-this-town-intro.mp4 --public-dir=..\..\In-This-Town-AI-Explainer\public --browser-executable='C:\Program Files\Google\Chrome\Application\chrome.exe' --codec=h264 --crf=18 --concurrency=4
```
