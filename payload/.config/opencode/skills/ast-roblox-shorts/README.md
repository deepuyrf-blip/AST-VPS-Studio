# AST Roblox Shorts · Blender Studio 6.1

For your own script, follow [direction.md](direction.md). The included silent project is a reproducible timing and framing test. Use `python3 -B design.py lines.txt --project ../new-story --reserve` in `template/` to build a fresh project. Set `--series` for recurring episodes; leave it off for independent productions.

Read `natural.md` for the classic avatar, expression, clothing and crowd controls. Use `python3 library.py --check` from the template to verify assets. From this skill folder, `blender -b --factory-startup --python-exit-code 1 -P tools/check_blender.py` loads the garment materials and hair attachments without rendering. `tools/sew.py` regenerates the nine original clothing sets with Pillow; they are already included.

This independent Blender adaptation keeps the original skill ID, story methods and approved-voice workflow. Credits: Mr omi and Abhijeet Tomar / Grow With AST. See `LICENSE` and the individual media licences. This is a new production pipeline, not an official upstream release.

## Start a project

To reproduce the group-photo test, copy the entire `template` folder to a fresh location. Use Python 3.10+, Blender 5.2 with glTF support, FFmpeg/FFprobe with libass and H.264, and Pillow for contact sheets. If Blender isn't on PATH, set `BLENDER` to its executable. `bpy` runs inside Blender. The editable example was checked in Blender 5.2.3 LTS. Earlier versions may require changes.

From the project directory:

```sh
python3 -m pip install Pillow
python3 studio.py doctor
python3 studio.py catalog
python3 studio.py plan
python3 studio.py check
python3 studio.py bake
```

`check` builds a fresh scene without drawing. `bake` additionally writes `out/<revision>/scene.blend`. Open in Blender, select camera view and scrub the timeline. The sample has illustrative word times and no recording. The editable scene contains animation, cameras, markers, lighting and materials; audio and captions are post-production tracks.

On an authorized render runtime, for example a Colab GPU, use:

```sh
python3 studio.py preview --device gpu --select 15,62,84,120 --width 360 --samples 8
```

`--device cpu` is an explicit Cycles option on a permitted CPU runtime. A GPU request that cannot be met stops with a clear error. EEVEE needs a supported graphics context. Keep all project resources together when transferring to a different machine. External programs, GPU sessions and speech recognition models are not bundled.

## Review motion on a Colab GPU

From a **project copy** run:

```sh
python3 -B studio.py bundle --range 30:52 --width 360 --samples 10
```

This bakes a packed Cycles scene locally. It writes a matching `Colab-Motion.ipynb`, `motion-<id>.zip` and JSON receipt to `out/<revision>/`. Use frames inside the project. Omit `--range` for the complete preview. Review the inputs before any upload: the Blender scene contains visible assets and word markers. Audio and transcripts from the project folder are excluded, but marker names can disclose dialogue. Use only your own trusted packed scenes.

1. In the approved Colab account, open the generated notebook, choose a GPU, run the cell and upload **one** matching motion ZIP. Keep the tab and runtime open. The notebook checks the Blender 5.2.3 download and uses Cycles on the selected GPU with OpenImageDenoise.
2. A repeated upload in the same runtime reuses complete PNGs with matching dimensions and hashes. Use the exact same ZIP and notebook. A reset runtime loses its temporary cache. The halfway file records progress; keep an independent backup of frames and checkpoints for long production jobs.
3. Save `preview-<id>.zip` locally. From that same project run `python3 -B studio.py review-motion --input /absolute/path/to/preview-<id>.zip`. The command checks the request, revision, packed scene, video hash, buffer, reported GPU, timing, frame coverage and decoded picture. Inspect `review-<id>/preview.mp4` and `screening.json`. Holds, very dark or white frames and unplanned jumps need individual review.

Use `python3 -B studio.py motion --device gpu --range 30:52` when the full working project is already on the authorized GPU machine. Never use a preview as a full-resolution master. Inspect the new view visually, including a few frames before and after each important event.

## Real production

See `SKILL.md` for the creative workflow and `api.md` for exact fields. The sample does not authorize a master. `python3 -m pip install faster-whisper` enables on-device speech recognition; otherwise import the user's checked word timestamps. `align` never replaces the locked file. A new recording requires new timing.

`python3 studio.py frames --device gpu` writes individual native PNGs on your render machine. For a new runtime, transfer the full working project and the same Blender version including `out/<revision>/frames/` and its checkpoint. Resume using the identical command. `python3 studio.py finish` mixes the original take, captions, music and effects into `master.mp4`; `python3 studio.py verify` checks the downloaded copy. Save enough disk space for the PNGs. The shot plan and baked scene are distinct: if you change a pose inside the Blender UI, port that edit to project Python before using the automated renderer, which rebuilds from source.

## Migration

Keep old projects as archives. Bring over original recordings, exact lines, supplied models and verified timing. Rebuild cast, grips, shot boundaries and cue indices using `api.md`. Check scale, stride, contact offsets and visibility again: the newer wrist and ankle pivots change some poses. There is no automatic conversion of legacy scene code.

## Files

- `studio.py`: commands, revision hashes and contact sheets.
- `design.py`, `casting.py`, `intent.py`, `roles.py`: script interpretation, recent history and series identities.
- `slate.py`: plan a folder of small drafts and materialize selected projects. See `direction.md`.
- `studies.py`: twelve reproducible silent examples. `python3 studies.py transfer ../my-transfer` creates a separate project.
- `motion.py`, `preview_colab.py`, `screening.py`: GPU motion previews, cache integrity and full decode.
- `lipcheck.py`, `interaction.py`, `continuity.py`: mouth timing, claps, flight tracking, lift clearance and prop ownership across locations.
- `blocking.py`, `space.py`, `business.py`, `objects.py`: speed, independent tracks, routes, ownership, contacts and seats.
- `framing.py`, `graphics.py`, `worlds.py`: camera fit, timed 3D marks, interiors and exteriors.
- `wardrobe.py`, `appearance.py`, `gestures.py`, `skeleton.py`, `speech.py`: body, materials, hair, expressions, animation, retargeting and phonemes.
- `direct.py`: word indexing, framing, motion, path sampling and numeric checks.
- `performance.py`, `cast.py`: speech, poses, foot contacts, clothing, custom character binding and crowds.
- `stage.py`: materials, sets, imported models and illumination.
- `film.py`: Blender build, cameras, timeline, stills, rendering and resume.
- `voice.py`, `master.py`: original recording analysis, ASS captions, mixing, export and verification.
- `kits/`, `vehicles/`, `fonts/`, `audio/`: local data and licences. No downloads are needed for the silent example.
