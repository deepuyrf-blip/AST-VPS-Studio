# Direct a new script · Studio 6.1

## Start from the story

Read the entire script and listen to the original take. Decide what the audience knows before and after each line. Put only the spoken words in the source, one approved line per row. Keep names, punctuation, repeated words and incomplete endings. Leave production notes out of the recording text.

| Story clue | Decide before building |
|---|---|
| A family argument over a phone | Who has it first? Show the contested phone, the receiving hand and the changed relationship in the next shot. |
| A student discovers something missing | Establish where the item should be. Let the audience see the empty space before the reaction. |
| A relay race | Keep the direction of travel consistent. Show the release, flight and catch; give spectators distinct reaction delays. |
| A rule affects a town | Stage a normal routine, the exception, the first witness and the crowd's eventual reaction. |

Choose the cast and wardrobe for their roles. Light the location for the time of day. Decide where the camera stands relative to the action. Vary the opening, rhythm, staging and reveal for each production. If a required location or prop is absent from the library, build or import its actual geometry. Never change the meaning to fit an available preset.

## Create a working project

Run these examples from `template/` using absolute input paths and a new project directory outside the template. Use UTF-8. The writer can instead provide a JSON brief with a `lines` array.

```sh
python3 -B design.py ~/scripts/scene.txt --project ~/roblox-shorts-blender/scene-v01 --reserve
python3 -B design.py ~/scripts/episode2.json --series courtyard --cast-from ~/roblox-shorts-blender/episode1/story.json --project ~/roblox-shorts-blender/episode2 --reserve
```

`--project` creates an independent copy containing local media, Python, `story.json`, `source-lines.json`, `direction.json` and a `voice/` folder. Copy in any external avatar, prop, recording or score under its project-relative path. Without a recording the planner provides **illustrative** word times and marks the project `demo` and `draft`. With `voice` specified, supply the recording and align it before `plan`. Omitting `--project` writes only the draft and design report to `drafts/` in the working directory.

**Independent story:** omit `--series`. With recent history, up to 14 seeded options are scored against the last 64 designs. The comparison includes cast, clothes, hair, place, palette, lighting, opening, camera sequence, acting, actor positions, weather, dressing and crowd size. Recent openings and palettes receive additional penalties. With no history, the first candidate is deterministic. `--take 2` requests another starting point. Inspect the result. Matching a required location or camera can be appropriate.

**Series:** keep `--series` and actor IDs stable. `--cast-from` imports confirmed appearances for recurring characters. Map a renamed character using `identity`; list all cast IDs explicitly when a reference has ambiguous aliases. Keep any supplied models and their textures with the new project. `lock_sets:true` in a series brief stabilizes the dressing seed and default palette for the same place ID. Story time, weather, camera, entrances and performances remain episode decisions. Confirm intentional costume changes.

**History:** `--reserve` records the selected draft. Use this once per chosen project; keep edits within its directory. The default `~/.local/state/ast-studio-v6/history.json` holds up to 512 signatures and hashes. Use `--history /path/to/channel.json` or `AST_HISTORY` to separate channels. The history contains categorical design choices and digests. Keep it local. For a read-only comparison omit `--reserve`. Exact recall uses the saved project because later history can change which candidate wins.

## Plan many scripts

Keep the draft folder private. In one UTF-8 JSONL file put a separate object on each line. Give every script a unique short ID. `brief` accepts a string with escaped line breaks or the same object as `design.py`.

```jsonl
{"id":"door-01","brief":"Ira ne darwaza khola.\nKaun hai?"}
{"id":"court-02","series":"court","brief":{"set":"school","lines":["Avi waved.","Tara smiled."]}}
```

```sh
python3 -B slate.py plan ~/scripts/queue.jsonl ~/projects/slate-01 --history ~/projects/channel.json --reserve
python3 -B slate.py select ~/projects/slate-01 court-02 --project ~/projects/court-02
```

Each draft stores its exact lines, design decisions and proposed story once. The index lists any issues using the input line number. Invalid rows leave the other drafts intact and cause a nonzero exit status. Fix those rows in a new slate. Only `select` copies the media library. It checks the draft digest and requires a fresh project folder. The clock is illustrative until a recording is aligned. `--reserve` updates local design history for valid entries. Omit it to leave saved history alone. Reuse a series ID for a stable generated cast. Use an explicit cast or `design.py --cast-from` when an existing approved outfit must match exactly.

## Example brief

```json
{
  "title": "The missing key",
  "genre": "mystery",
  "lang": "hi",
  "narrated": true,
  "set": "office",
  "cast": {"Ira": {"role": "student", "wardrobe": "mint", "hair_id": "8273742858"}},
  "places": {"office": {"time": "night", "npcs": 0, "theme": "modern"}},
  "lines": [
    {"text": "Ira ne box khola.", "who": "Ira", "action": "open", "object": "box", "hit": 4, "camera": "full", "move": "push"},
    {"text": "Chabi kahan gayi?", "who": "Ira", "action": "question", "face": "confused", "camera": "medium", "move": "locked", "show_props": ["box"]}
  ]
}
```

Genres: `family`, `mystery`, `sport`, `school`, `adventure`, `rule`, `comedy`, `emotion`. A line may be a string or an object with `text`, `who`, `listener`, `speaker`, `place`, `set`, time/weather, action and camera overrides. For precise cuts supply `shots` and `cues` as in `api.md`. Setting `narrated:true` makes the default speaker off-screen. Declare all actors when you give an explicit cast or assign IDs in lines. Use a unique place ID if the physical arrangement changes. New designs enable `travel_props`: a held portable object follows its owner into a new set. Name distinct items separately. Check arrivals and direct posture changes explicitly.

## Review and deliver

1. Compare `source-lines.json`, `story.json` and `direction.json`. Resolve pronouns, subjects, implied objects, directions, numbers, negative statements and causal order. Names and verbs are inferred from a finite vocabulary. Give an unrecognized act its own keys and geometry. Assign roles, posture, listener reactions and visible evidence for each word occurrence.
2. Run `python3 -B studio.py plan`, then `python3 -B studio.py check`. Compare `plan.json` and `words.json` to `performance.jsonl` and `framing.json`. Check the actual hero object and hand before/after every cut. A valid frame row does not guarantee a reachable grip or visible action. Correct the placement, path or timing at source.
3. Build with the reviewed recording, remove `demo` and clear `draft` after directing. Review the final revision, preview on the approved machine and inspect actual images. Get look approval before an expensive master. Follow `SKILL.md` for the two full reviews, checkpoint, export and verification.

## Twelve silent interaction studies

From the original template, `python3 -B studies.py relay ~/roblox-shorts-blender/test-relay` creates a stand-alone study. In its folder run `python3 -B studio.py bake`. Use any of these names:

| Name | What to check |
|---|---|
| `transfer` | Dev picks up a parcel on frame 38, lifts it clear of the stand and passes it to Tara on frame 89. |
| `seat` | Sitting, reading, standing; chair and thigh contact. |
| `paths` | Two independent paths around a planter and a fixed lens. |
| `traffic` | Driver grip, road, vehicle height and wheels. |
| `door` | Handle contact and door swing. |
| `greeting` | Two palms meet, followed by a jump. |
| `cups` | Two cups, two distinct objects and two wrist targets. |
| `mystery` | Hinged lid and a timed question mark. |
| `snack` | Pickup, mouth approach and chewing. |
| `relay` | Left-handed throw, eyes following a ball and a right-handed catch. |
| `applause` | Three palm contacts and three timed effect cues. |
| `journey` | One parcel across three sets, an absent owner, a handoff, a return and placement. |

Each study is an isolated test. Use only the technique that fits the new story.
