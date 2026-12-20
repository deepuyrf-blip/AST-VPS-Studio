---
name: video-director
description: Use first for every new or revised video, Short, Reel, 3D animation, Roblox story, storyboard, preview or rerender, including “bhai video bana”, “is voice pe bana”, “ise animate kar” and “full HD kar”. Direct from the actual script and voice, map every word to visuals, keyframe acting and motion graphics, then verify the exported film.
---

# Personal video director

For AST Studio 6.1, read `../ast-roblox-shorts/direction.md`. Start each script with its dramatic question, the viewer's first clue and the visible payoff. Record which previous opening, blocking or camera pattern to avoid. Keep recurring identities when requested. Map the speaker, actor, listener and prop owner separately. Check `continuity.json` and inspect a moving Blender preview across the pickup, handoff, cut and next use. Look for props sinking into supports or appearing in two places. Compare `lip-sync.json` with the real recording and the visible mouth at the start, middle, end and every flagged occurrence.

## Start with the current request

1. Read `~/.antigem/memory/global/video-production-preferences.md`. Load `video-improvement` and do its **before** pass, including its `brief` for this series and reading the latest lessons. Pick one earlier mistake to check and one measurable experiment. Treat saved preferences as defaults; the user's current brief decides style, scope and exceptions. Never ask them to restate known preferences.
2. Use the relevant production skill alongside this one. Default for an unspecified new animated story: original, colourful, blocky Roblox-style 3D using `ast-roblox-shorts` (read its playbook, look and API as needed). Use `write-hindi-roblox-shorts` for requested script work; `copy-any-style` for studying an animation reference; `toonshorts` or `ricks-clips` for their respective formats; `video-editing` for existing footage. Respect the chosen engine's restrictions, approval points and tools. Don't mix incompatible rendering workflows. A request just for a title, file, script or trim stays that small.
3. Recover the current project's approved script, audio, reference, cuts, previous versions and last approval. Prefer what was supplied; ask only for genuinely missing input. Work in a new version; don't overwrite source or a good master. No assumed characters, running time, shot count, prop list, palette preset or joke from the preceding project.
4. Identify the hook, speaker and listener, what changes, emotional turn, visual proof, payoff and final hold. Decide what to withhold until the right word. Choose rhythm from the story: comedy benefits from a held reaction after impact; suspense from a delayed reveal; explanation from a clear before/after. Let the events, not a cut quota, drive the film.

## Lock narration and direct every word

- Preserve the user's exact script, phrasing, repetitions, pauses, special words, amounts, units, order, roles and ending. Keep their original recording untouched; use a working copy for alignment and lip-sync, the best source for the mix. For AST use their own recording only, Hindi/Hinglish `lang: hi`. No silent paraphrase, speed change, AI voice or invented dialogue. Resolve conflicting takes before locking.
- Align each occurrence, not just each spelling. Compare timing to the actual voice, paying attention to fast passages, names, numbers, code switching and the last syllable. Identify estimated timing and correct uncertain points. Rebuild downstream timing, mouth poses, graphics and sounds after any voice change.
- Make a **visual map** linked to timed words in the project. Each line needs location, who acts on what, state before → action → visible result, expression/reaction, camera, key poses and times, overlay and sound if used. Give every word a job. A phrase can share a continuous action: nouns must be identifiable, verbs performed, quantities/counts visible, negations and comparisons proved, connectors carried by the ongoing pose, glance or transition. Don't cut mechanically per word. A caption alone doesn't prove an action.
- Use `scripts/cues.py` below on aligned single-speaker narration. Use equivalent indexed tracks for overlapping voices, a timecoded action map for a silent film, and don't invent word times before audio exists. Preserve the full clip including the head and tail.
- Before building, track identity, wardrobe, hand occupancy, prop location/ownership, counts, scale, light, weather, sight lines and screen direction across cuts. Show cause before consequence. Build missing story-specific props, gestures, environments and screen animations with the chosen engine's supported features. Never quietly substitute an unrelated object or game.

## Direct like an animator

**Look.** For the default look inspect `references/approved-colour.jpg` first. This is the user's approved colour target; `references/shot-examples.jpg` illustrates shot variety only. Create fresh original staging. Give characters distinct colour silhouettes and expressive faces. Use believable proportions within the block style, soft contact shadows, motivated key/fill/rim, textured matte fabric, wood grain and appropriate reflections. Separate subject from background by light, depth and contrast. Stage foreground, middle action and quiet environmental life. Avoid waxy highlights, grey haze, blown whites and excessive bloom. Even at night keep the intended information legible; preserve story-driven darkness.

**Performance.** Block strong silhouettes first, then refine. Time anticipation → action/contact → settling/overlap → reaction to speech. At 30 fps try a glance 3–6 frames before a reach, contact on the stressed word, release 2–4 frames later and a readable reaction hold. Adjust for voice, force and mood. Offset eye, head, torso and limb motion. Ease naturally, vary weight and spacing, use arcs, holds and restrained overshoot. Plant feet and lock grips. Match mouth to the speaker, use purposeful blinks and give listeners delayed reactions. No sliding, robotic idle loops, impossible grips, limb clipping or unexplained teleporting.

**Camera and graphics.** Establish geography, then use a two-shot or over-shoulder for relationships, an insert for proof and a close reaction for payoff. Respect eye lines and the action axis; match movement on cuts. Use motivated pushes, tracking, parallax and focus shifts where supported. Avoid constant zooms, spinning or random shakes. Animate counters, clocks, diagrams, screens, labels and highlights on relevant words with entry, readable hold and exit. Use the actual value, direction and units. Keep them clear of hands, faces, captions and app UI. Use crisp high-contrast word-synced captions where requested/default; check mobile readability. Motion graphics support the physical action rather than replacing it.

**Example — “Usne chabi di, par taala nahi khula.”** Start with two hands and one key. On “chabi” show the teeth clearly; on “di” close the receiving hand before the other releases. “Par” shifts the gaze to the lock. Insert: turn, small resistance, stop on “nahi”; on “khula” the latch remains shut. Use metal contact then a muted clunk and a held puzzled face. Never show an opening door. Design a different solution for each script.

**Sound.** Align Foley to real contact frames, not simply line starts. Distinguish repeated hits; remove redundant auto-effects. Shape room tone, distance and pauses. Duck music and SFX under narration; preserve intelligibility, dynamics, consonants and the last word. Check exported audio for clipping, drift and dropouts. Compare the final event list with visible actions and the actual mix. A scheduled event is not listening evidence.

## Word-map helper (Python 3, no packages)

In a new project revision, set `D` to this skill's directory. Run:

```sh
python3 "$D/scripts/cues.py" init voice/timing.json visual-map.json
# Complete beats in visual-map.json without changing the source or word rows.
python3 "$D/scripts/cues.py" check voice/timing.json visual-map.json
```

For a Short, inspect the opening, flagged gaps and final action at phone size. A planned accent can be invisible on screen. For AST 30 fps productions with a one-based shot list, add `--shots path/to/shot-list.json` to `check`. For a single-frame boundary error, also pass `--suggest-stops` with a new private JSON path to validate a possible correction. The original still fails. Trace the intended cut through the source, fix it in the working revision, regenerate and recheck. Never change the recording to satisfy a timing suggestion.

Input: AST `duration`, `lines` with `text`, `start`, `end`, `words` (`word`, `start`, `end`), in seconds. Use a normalized working copy for other aligners; reconcile differences with the original. Rows are `[globalWordId, lineNumber, exactToken, start, end]` starting at 1. Split the initial line ranges into meaningful beats, including separate accents for repeats. Adjacent beats may share a camera shot. `first` and `last` are inclusive. `hit` is the stressed word ID. `keys` are ordered `[absoluteSeconds, visiblePose]`, including at least one during `hit`. Beat windows end just before the next group's first word, or at clip end. Continue existing movement across boundaries. For a deliberate hold, describe the held state at both times. Example for three words timed 0–0.22, 0.22–0.46 and 0.46–0.72:

```json
{"first":1,"last":3,"hit":3,"visual":"Key transfers from A to B; A releases","camera":"Tight two-hand insert","keys":[[0,"A extends closed fingers"],[0.24,"Teeth catch light"],[0.49,"B grips"],[0.65,"A releases"]],"gfx":"","sfx":"0.49 metal tick"}
```

Translate the plan into Blender Python keys. Read `natural.md` in the AST skill for classic block proportions, wardrobe and hair. Direct `story.json` beats, shots, ordered cues and pose channels. Compare `plan.json`, `frames.jsonl`, `performance.jsonl` and a decoded Blender preview against the word map. Keep the map separate from engine files. The helper checks planned coverage; meaning, audio and pixels need separate review.

## Mandatory: two complete code reviews before every final render

After writing the video code, inventory the **entire** production code for this cut, including reused project code, story, generated scenes, custom assets' logic, timing, keyframes, captions, sound, render notebook, export, checkpoint and delivery scripts. Include relevant engine paths and configuration. Track every file against both passes in the project. Review the complete code twice, not two scans of just changed lines. No need to ask the user to remind you.

1. **Pass 1 — source to picture.** Read every listed file end to end. Trace every script line and word occurrence through the actual code to scene, visible change, keyframes, camera, lip-sync, graphic and sound. Check units, ranges, coordinates, state, continuity, asset paths, missing inputs, errors, render settings, resume logic and final output selection. Run syntax, plan, timing, strict preflight and relevant tests. Record concrete defects, locations and results.
2. **Pass 2 — independent re-read, picture to source.** On a clean review, read the whole inventory again, this time tracing backwards from expected outputs and edge cases. Recalculate frame/time boundaries and verify first/last frames, repeated words, ownership changes, transitions, negative statements, silent beats, overlays, lighting, mix, recovery and export integrity. Compare the actual compiled code and representative preview frames to the script and locked inputs. Check for things pass 1 could have missed, not just known bugs. Repeating the same command or looking at thumbnails alone never counts as pass 2.

Use `references/two-pass-review.md` as a per-revision record. Resolve defects at the source, regenerate affected outputs, and **restart both reviews on the changed revision**. Launch the final render only when both passes on that revision are complete and blocking issues are cleared. Report anything unavailable honestly; don't mark unread files as checked. Post-render inspection remains separate.

Use the `video-improvement` [review procedure](../video-improvement/references/feedback.md) for each full production. Keep the two reports separate, run `gate render` on this revision, then `gate delivery` after inspecting the actual export and before sending it. These checks are internal. Existing user approvals still apply. If the helper is unavailable, apply the same checks manually and state the limitation.

## Preview, render and handoff

1. Check story vs shot list in both directions. Compare representative stills at phone size, including the start, hardest contact, location/lighting changes and payoff. Inspect before/contact/after samples and a moving preview of difficult timing where possible. If muted, can a viewer follow the action? Fix missing proof before showing previews. Show representative stills for look approval before expensive final rendering. Carry forward existing approvals for the same cut and stage.
2. Follow the machine's Colab rules. One render at a time. Default vertical master: native **1080×1920, 30 fps**, including the internal 3D layer. Check actual backend, render buffer and strict frame checks, not just file metadata. Use supported full-resolution and strict options. No disabling checks to pass. Give concise Roman Hinglish progress, measured ETA after the initial sample, then meaningful milestones and revised ETA if speed changes.
3. On long renders save a recoverable checkpoint at the first completed segment at or beyond 50%. Verify downloaded parts, hash, frame coverage, project revision and resume information. Preserve the notebook and correct input version. Never resume a different cut into the master.
4. Compare downloaded master with export hash. Probe and decode the entire file: dimensions, true fps, timestamps, frame count, duration, audio length, black/missing picture layers, flashes, flicker and unintended freezes. Inspect an actual frame per shot plus every risky cue and flagged transition; compare with the map. Check lip-sync and A/V drift start/middle/end. Fix faults and recheck affected material and final export. Never infer semantic matches from counts. State any check that could not be performed.
5. Deliver the verified original with a direct link and one finished Telegram copy per intended output using `sendfile` per machine rules. For large masters keep the original and verify any smaller copy separately. No partial writes or duplicate sends. After download, verification and handoff, disconnect/delete only this job's Colab runtime; retain the saved notebook. Do the `video-improvement` **after** pass, including later corrections. Do not claim perfection.
