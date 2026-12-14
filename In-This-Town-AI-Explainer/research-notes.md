# Research notes — how “In This Town” videos are made with AI

Research checked 13 December 2026. Treat the format as a family of workflows, not one secret production recipe: public descriptions from creators point to Roblox Studio and Blender; AI tooling can automate or accelerate parts of that process. Don't claim every popular creator uses the same tools, or that a one-line prompt produces a finished, polished film.

## What the format is

The familiar story wrapper is a compact social fable: introduce a town with one unusual rule; show what everyday life looks like under it; follow a person affected by the rule; escalate the consequence; then pay the story off by applying the rule consistently, often in a twist. Repeated phrase, readable characters, simple staging, and a clear consequence make the premise legible at phone size. The rule is the engine; the human consequence is the reason to keep watching.

## What “made with AI” can mean

Use a spectrum in the episode rather than a binary label:

1. **AI-assisted pre-production:** ideation, outline alternatives, dialogue polish, scene breakdown, camera/prop lists.
2. **AI-assisted building:** a code agent can create/edit scripts and instances in an open Roblox Studio session. Roblox's official Studio MCP documentation describes tools for reading/editing scripts, executing Luau, exploring the data model, playtesting, recording viewport video, and (with separate permissions) asset operations.
3. **Procedural or hand-directed animation:** characters, expressions, sets, camera blocking, lighting, and shot capture can be directed inside Roblox Studio; Blender is another route for custom sets and control. GreenBroRants describes its animation work as using Roblox Studio and Blender, illustrating that polished format examples need not be one-prompt video generation.
4. **AI-supported post:** synthetic narration, cleanup, caption timing, music/SFX search, and assembly may be used, but should be disclosed accurately and credited where applicable.
5. **Human direction and QC:** choose the story, repair continuity, inspect faces and framing, retime speech/cuts, reject broken generations, and decide what the ending means. This is where sameness is prevented.

## Retention: evidence-led principles

- **Open on the exact promise.** Start with the surprising rule or the transformation being promised, not a greeting, logo, or setup about the channel.
- **Make the question easy to hold.** Put the rule, the person it threatens, and a visible unanswered consequence on screen quickly.
- **Escalate instead of listing tools.** Every production step should reveal a new obstacle or make the final transformation more satisfying.
- **Show proof while explaining.** Keep narration attached to the actual script, scene plan, blockout, voice, and cut. A visible before/after is stronger than unsupported claims about speed.
- **Reset the visual idea every few seconds.** Alternate typography, diagrams, a town build, a timeline, and editorial pauses while keeping the light-paper design system coherent.
- **Use an open loop between chapters.** End each section on a concrete unresolved production problem that the next step answers.
- **Measure after publishing.** YouTube's Audience Retention report defines the “intro” as the share still watching at 30 seconds and says it can reflect expectation match and whether the opening holds interest. Review dips, spikes, top moments, and compare videos of similar length; do not present a universal “good retention” number as guaranteed.

## Proposed seven-minute spine (roughly 900–1,000 spoken words)

| Time | Chapter | Viewer payoff / open loop |
|---|---|---|
| 0:00–0:30 | Cold open: one rule becomes a whole town story | Preview the assembled scene, then rewind: what did the tool actually make? |
| 0:30–1:20 | The format and the myth of “one prompt” | Explain the story wrapper and distinguish the visual format from the production method. |
| 1:20–2:25 | Step 1 — design the rule, then the consequence | Demo a premise turning into a beat sheet; test whether the rule creates escalating choices rather than random events. |
| 2:25–3:35 | Step 2 — turn beats into a shootable plan | Show shot list, character blocking, props, continuity constraints, and what the agent can build in Studio. |
| 3:35–4:45 | Step 3 — build and direct the town | A blockout becomes a readable set; frame face, action, and rule evidence. Show a flawed generation and correction. |
| 4:45–5:45 | Step 4 — voice, cut, and sound | Narration becomes the timing spine; match performance and edits; show how captions/SFX support comprehension. |
| 5:45–6:35 | Step 5 — human QC is the multiplier | Side-by-side catches: continuity, unreadable face, camera collision, timing, and an ending that breaks the rule. |
| 6:35–7:00 | Full transformation + payoff | Revisit the one-sentence seed and play the finished mini-story; leave viewers with the human-vs-tool distinction. |

## Guardrails for the eventual script

- Avoid unverifiable earnings/view counts, claims that “the biggest channels all use X,” and platform algorithm guarantees.
- Don't imply MCP writes a complete movie or Roblox itself makes a finished video: it connects an AI client to an open Studio session and exposes specific tools.
- Treat “viral” as an aim, not an outcome. Explain a retention hypothesis, then recommend measuring that channel's own analytics.
- The preview is non-realistic stylized animation. YouTube's current guidance says disclosure is required for meaningfully altered/generated content that appears realistic, with examples including realistic scenes that did not occur and synthetic music as a video focus. Check current upload guidance for the final video and disclose any qualifying material.
- Use original example copy, original graphics, and the user's own licensed/authorized media. No Roblox assets from the separate project have been copied or changed.

## Sources

- [YouTube Help — Measure key moments for audience retention](https://support.google.com/youtube/answer/9314415): 30-second intro metric, dips, spikes, top moments, comparisons, and interpretation.
- [Roblox Creator Hub — Connect to the Roblox Studio MCP server](https://create.roblox.com/docs/studio/mcp): official scope and capabilities of the Studio MCP integration, prerequisites, and permissions model.
- [Roblox Creator Hub — AI on Roblox](https://create.roblox.com/docs/ai/accelerated-workflows): describes Assistant/MCP capabilities while emphasizing creator control.
- [GreenBroRants official YouTube channel](https://www.youtube.com/channel/UCMA3DbSKleVofUC_5KetUMg): creator description says its Roblox animations use engines including Roblox Studio and Blender; this is an example, not proof of a universal workflow.
- [YouTube Help — Disclosing use of GenAI content](https://support.google.com/youtube/answer/14328491): current disclosure guidance and examples.
- [YouTube Help — Understanding “How this content was made” disclosures](https://support.google.com/youtube/answer/15447836): explanation of displayed AI disclosure labels.

## Intro source copy

Voiceover (draft): “One strange rule. A whole town. One twist. How does AI turn a sentence into an ‘In This Town’ story? Here’s the pipeline.”

Screen rhythm: sentence seed → consequence highlighted → procedural town blockout → shot/edit workflow → episode title. The title arrives only after the visual has demonstrated the transformation, so there is no dead logo intro.
