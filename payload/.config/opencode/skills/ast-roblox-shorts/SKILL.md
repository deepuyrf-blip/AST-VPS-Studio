---
name: ast-roblox-shorts
description: "Make, direct, preview, repair or render 3D Roblox-style stories and Shorts in Hindi, Hinglish or English. Use AST Blender Studio 6.1 for one script, many drafts or recurring series. Includes original recordings, textured block avatars, timed acting, handoffs across sets, crowds, cameras and verified Colab motion previews."
---

# AST Roblox Shorts · Blender Studio 6.1

**Mandatory picture quality rule — every video.** Render vertical Shorts in Blender at native **1080×1920, 30 fps, 100% resolution** through final export. Never upscale a low-resolution preview. Reserve small motion tests for internal timing checks; show the user native Full HD footage for picture review unless they request a smaller draft. Keep faces, eyes, hands, key props and text sharp and easy to read during movement. Keep the subject in focus and limit motion blur so fast actions stay clear. Before delivery, inspect the decoded video from every shot at full size and phone size, especially during fast movement and camera changes. If blur, missed focus, heavy denoising or compression hides detail, stop delivery. Correct the focus, shutter, sampling, denoising or encoding as needed, then check the corrected export again.

**Treat every script as a new production.** Identify the visible cause, surprise, point of view and consequence. Choose who belongs in each place, what the audience must notice, what each hand holds and which action drives each cut. Let these decisions drive the palette, setting, costume, light, camera and performance. For a quiet discovery, the audience may first need to see the empty box and then a tiny eye movement. A race needs legible geography, acceleration and a finish. The group photo is a regression test. Never reuse its cast, location or edit by default.

**Default look for a new story:** classic block avatars in a three-dimensional environment. Read `natural.md` before staging. Use the supplied character when specified. Otherwise explicitly set `wardrobe`, `hair_id` and a distinct palette per lead; leaving out `wardrobe` retains the v4 rig for compatibility. Use real geometry, restrained highlights, directional daylight or motivated practical lights, layered staging, and a stable camera with visible parallax. Check contact and eye visibility on rendered frames. Do not replace the scene with a flat picture or generate a voice.

Use **Blender Python only** for every scene, character, preview and 3D frame. The entry point is `template/studio.py`; `film.py` runs inside Blender. Prefer Cycles, with EEVEE as an explicit project choice. Do not change renderer or machine silently. Preserve performance, script and original audio. No synthesized or cloned speech, voice services or keys. Give short progress in the person's language; do the file work yourself.

For a new film, use the companion director and improvement skills if installed. Check relevant recent lessons first. The portable kit includes the colour target in `../video-director/references/approved-colour.jpg`. Use it for contrast and palette only. Make original characters and events. For requested specific avatars or assets, use the supplied originals and verify the rig; if absent, ask for them. Never claim an original procedural stand-in is the requested avatar.

## 1. Set up

For many scripts, `slate.py plan` stores small local drafts and a review index. Materialize each selected story in a fresh project with `slate.py select`. Check character identity, time of day, story logic and each original recording separately. See `direction.md`. Never advertise draft counts as finished films.

Read `direction.md` for independent stories and series. After script approval, from `template/` run `python3 -B design.py /path/to/lines.txt --project ~/roblox-shorts-blender/<project>-v01 --reserve` with a new directory and the actual script. A JSON brief lets you fix cast, locations and actions. Use `--series` only for recurring identities, adding `--cast-from` for approved changes. Leave the installed template clean. In the project run `python3 studio.py doctor`. See `README.md` for setup, `api.md` for controls, `playbook.md` for staging and `look.md` for visual QA.

Read `direction.json`, compare the staging and opening against recent productions, and correct the proposed `story.json`. Each proposed design needs a human-readable reason tied to this story. If it still feels like a previous film, change the blocking, reveal order, point of view or custom animation. A fresh colour or seed alone is insufficient. Preserve the user's fixed details. Continue a revision in the existing project.

## 2. Story decision — stop

Use choices already given. If missing, ask in one message for family comedy, town rule, scary/mystery, school drama, chant or own idea, plus duration (15/30/45/60 seconds; default 45). If they want ideas, read `script.md` or `town-story.md` and offer 10 original openings with the visible gag, character, last line and shape. Mark three strongest with reasons and wait for a pick. For a series see `engagement-loop.md`. If they say to choose, select one yourself. Skip decisions already made.

## 3. Script — stop

Use `examples.md` and `town-story-examples.md` for structure only. For Hindi script work use the Hindi writing companion if available. Preserve a provided script word-for-word, including deliberate repetitions and unfinished endings; propose changes separately. For a new script give title, clean recording lines, count and estimated length. Ask for approval before building. Do not squeeze the user's performance to meet a target.

## 4. Original voice — stop until it arrives

For a voiced production request one clear original recording if missing. Accept the user's audio or phone video. Never ask them to record again for a timing-tool issue. Confirm ambiguous retakes. Copy the original under `voice/`, set `voice` to its relative path and `lang` to `hi` for Hindi/Hinglish. Remove `demo` when switching to a real take. Run `python3 studio.py align`, or use `--transcript` with local timestamps. Inspect every occurrence, repeated syllable and gap in `voice/timing.draft.json`; review uncertain matches against the recording as in `api.md`. Lock `voice/timing.json` only when reconciled. Preserve head/tail and speed. Re-align if the recording changes. For requested silent tests, use the illustrative clock and keep `demo:true`.

## 5. Direct before drawing

With an original take run `python3 -B studio.py lipcheck`. Inspect the reported words and mouth states against the recording. For fast speech, inspect proposed frame pairs before accepting `reviewed_frames`. For a handoff, verify approach, support clearance, the grip, release and the receiving hand after the cut. Check `continuity.json` on location changes. Inspect the whole throw through the catch and time visible claps to the precise words.

Read `playbook.md`. In 5–8 lines describe characters, locations, moods, key events, camera and difficult continuity. Build a line-by-line visual map (use the companion `cues.py` when available). Every `.split()` token needs a cue, including connectors. Put the exact approved line, place, actor, speaker, one or more shots and ordered cues in `story.json`. Give every important word a visible job: show the object, prove quantity or negation, time the contact and show the reaction. An ongoing gesture may span words. Do not force a cut per word.

Run `python3 studio.py plan`. Check actor, listener, actual speaker, word evidence, quantity, routes, incoming/outgoing ownership and all `review` and `needs_direction` messages. Author the final `shots` and `cues` and extend the project Blender Python for meanings the presets cannot express. Resolve ambiguity from context or ask once if essential. Use `speaker:null` for narration. Review every line against `source-lines.json`. Remove `draft` only after confirming the interpretation and physical action. Rebuild and review the resulting revision. An inferred action, a text note or a caption cannot prove what is on screen.

## 6. Build and preview — stop for look approval

For motion review, use `studio.py bundle --range START:END --width 360 --samples 10` with actual inclusive frame numbers. Select the matching notebook and ZIP from the same revision, then use `studio.py review-motion --input /path/to/result.zip`. Check the decoded frames around every risky event. See `README.md` for GPU operation, resume and privacy. These silent test clips do not authorize a master.

1. `python3 studio.py check` builds motion, checks selected mesh bounds, contact points, markers and timing. Fix issues at the source. Inspect `out/<revision>/{plan.json,words.json,frames.jsonl,performance.jsonl,framing.json,sfx-plan.json}`. `python3 studio.py bake` produces an editable, packed `scene.blend`.
2. On the allowed render machine use `python3 studio.py preview --device gpu --select 1,12,26` with actual frame numbers for this cut, or omit `--select` for start/contact/end of each shot. Inspect nearby samples for grip, feet, repeated actions, angles, scale changes, doors, silhouettes, lighting and NPC overlap. Read `sheet.jpg` yourself; fix and repeat before showing. Inspect caption placement separately, since these are clean Blender stills.
3. Show representative images, name what was checked and wait for approval. Apply only requested revisions. Review the full production code twice on the same revision: source → picture, then picture → source; use the companion two-pass form. After fixes redo both passes. Store the findings and current look approval as described in `api.md`; never invent approval. Tell the person when the whole video's coding is done so they may switch to a smaller model for render supervision.

## 7. Master and delivery

Follow host GPU/account rules. Use the chosen authorized remote runtime. One render at a time. Run `python3 studio.py frames --device gpu`, then `python3 studio.py finish`. Native 1080×1920 at 30 fps. Relay measured ETA, report meaningful milestones within five minutes, keep the job open and preserve the first half on persistent storage. Verify checkpoint files and resume with the identical project and Blender version. No substitution of neighboring frames.

Run `python3 studio.py verify` on the downloaded revision. Compare hash, decode and inspect frames per shot, captions, flashes, continuity, holds, lip sync, narration clarity and action sound timing. Numeric checks do not prove meaning, visibility or sound quality. State unverified checks. Deliver the verified original through available channels and follow local delivery rules. Retain the notebook, release only this job's runtime after handoff and record any verified lessons. Ask what to change.

## Recovery

Follow the first explicit error. A missing file, incompatible model, overlapping token times or off-screen actor requires a real correction. For an interrupted render, verify no process is using the project before clearing a stale `out/.blender.lock`; restart the same command. A changed source gets a different output folder. Do not mix revisions or bypass preflight. Do not fall back to another animation tool.
