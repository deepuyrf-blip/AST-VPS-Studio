# Directing classic block characters · Studio 6.1

Before approving a performance, watch the approach, hit and recovery together. A correct wrist coordinate on one frame can hide a later collision. For a pickup, compare the bottom of the object with the supporting surface until it is clear. For a clap, inspect both palms and their reopening. For a catch, follow the listener's eyes through the apex of the arc. Keep the natural variations that help the story while guarding the precise contact frames.

## Choose the cast

For a specific supplied avatar, use the model and its actual rig. For an original cast use the classic Blender character. This is an independent adaptation, not a Roblox Studio capture. Inspect the silhouette at phone size. Start from a reference when the person provides one.

```json
{
  "at":[-1.02,-0.26], "yaw":12, "size":1,
  "wardrobe":"tide", "hair_id":"12401269941",
  "hair_offset":[0,0.025,0.084], "skin":"ffbc7e"
}
```

- `python3 library.py wardrobe`, `python3 library.py hair_id`, `python3 library.py face`, `python3 library.py surface` and `python3 library.py search-term` list IDs in the working project.
- `wardrobe` selects a classic avatar with a rounded cylindrical head, solid limbs and mapped clothing on front, sides and back. There are 102 earlier entries plus 9 studio designs: `tide cherry saffron pine orchid cobalt mint ember sea`. The eight incomplete outfits receive matching studio layers automatically. Mix individual garments with `shirt_id` and `pants_id`. Check sleeves and skin coverage from both sides.
- `hair_id` loads an actual accessory mesh from `hair/`. Omit it for a bare head. Attachment positions come from the index. `hair_offset` in metres moves only the hair in head-local axes. Check temples, scalp, chin, back, and both eyes on turns. Raise a fringe in small increments and check a side view before approval. Long hair may need mesh edits to clear shoulders.
- `face` and `reaction` select expressions on a curved head. The runtime has 48 distinct layer combinations plus three aliases. Use `smirk`, `worried`, `determined`, `wink`, `sweat`, `bored`, `scared`, `grin` or other IDs from the catalog. The `glasses` expression requires an accessory for physical eyewear. Choose an expression for the current line, then verify each spoken vowel and closure.
- `extras` on a place accepts a list of wardrobe IDs for NPC shirts. An empty list uses unprinted extras. Avoid matching the leads. Place pedestrians behind the action and reserve actual actor tracks for any speaking or close-up extra. Count refers to people in the set, not a promise they are all visible at once.

## Animate weight and gaze

Plan the contact pose first. Lead with eyes, then head and shoulders. Use a 3–6 frame lead as a starting point. `pose` adds `twist`, `elbowL`, `elbowR` in degrees; elbow flexion is positive. Make explicit return keys. Wrist props follow the forearm. Give heavy reaches more anticipation, a small hip shift and less shoulder travel on settling. Use a held beat when it helps the joke.

In a walk the support foot stays planted. The two-link leg solves knee bend and the ankle compensates for leg rotation. Examine turns, changing heights and foot contact on adjacent frames. Check extreme poses for gaps, mesh overlap and sleeve or prop clipping. Inspect repeated words as separate accents. Give speaking, listening and background actors distinct timing.

## Light and camera

The local daylight HDR supplies indirect fill and reflections. Key, sky fill and rim lights shape the cast. Use side light, contact shadows and a small amount of roughness variation. Keep face and shirt matte. Reserve strong reflections for windows and metal. Use `stage.box(...,finish="brick")` or `finish="concrete"` for mapped finishes. Six terrain IDs use procedural tint and bump, with the owner's supplied originals held in the archive pending licence confirmation. Procedural weave adds fabric relief. The default outdoor trees use geometry so side views hold up.

Start at a three-quarter angle with foreground, subject and distant background on separate planes. Introduce the location with a wide, cut on intent, track a real path and hold the result. Use a 35–55 mm lens to start; adjust `span` for shoulder width. Keep hand silhouettes separate from eyes and hair. Rack focus only if it changes what a viewer understands. Check lighting and silhouette against the surrounding shots.

## Library provenance

The owner's earlier AST kit supplied the hair meshes, face masks, outfit templates, material maps and environments. Its original credits and licence notices remain in the distribution. No new rights are granted over third-party data. See `LICENSE`, `template/textures/LICENSE.txt`, `template/faces/pack.json` and the individual asset notices. Check redistribution and commercial rights before sharing the library publicly, especially the terrain maps that have no stated licence. No account, voice recording or private history is included.
