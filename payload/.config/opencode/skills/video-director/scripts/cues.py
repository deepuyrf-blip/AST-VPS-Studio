"""Build and check a visual cue sheet against a single-speaker narration."""
import argparse
import json
import math
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def filled(text):
    return isinstance(text, str) and text.strip().lower() not in ("", "tbd", "todo", "...")


def template(timing):
    duration, lines = timing["duration"], timing["lines"]
    require(number(duration) and duration > 0, "Invalid duration")
    require(isinstance(lines, list) and lines, "No narration lines")
    words, beats = [], []
    previous = 0
    for line_no, line in enumerate(lines, 1):
        first = len(words) + 1
        group = line["words"]
        require(isinstance(group, list) and group, f"Line {line_no}: missing words")
        tokens = [word["word"] for word in group]
        require(all(isinstance(t, str) and t.strip() for t in tokens)
                and line["text"].split() == tokens, f"Line {line_no}: transcript mismatch")
        start, end = line["start"], line["end"]
        require(number(start) and number(end) and previous <= start < end <= duration,
                f"Line {line_no}: invalid or overlapping line")
        previous = start
        for word in group:
            a, b = word["start"], word["end"]
            i = len(words) + 1
            require(number(a) and number(b) and previous <= a < b <= end,
                    f"Word {i}: invalid or overlapping time")
            words.append([i, line_no, word["word"], a, b])
            previous = b
        previous = end
        beats.append(dict(first=first, last=len(words), hit=first, camera="", visual="",
                          keys=[], gfx="", sfx=""))
    return dict(duration=duration, words=words, beats=beats)


def audit(ref, beats):
    words = ref["words"]
    require(isinstance(beats, list) and beats, "No visual beats")
    next_id = 1
    for i, beat in enumerate(beats, 1):
        a, b, hit = beat["first"], beat["last"], beat["hit"]
        tag = f"Beat {i}"
        require(all(type(x) is int for x in (a, b, hit))
                and a == next_id and a <= hit <= b <= len(words),
                f"{tag}: expected word {next_id} next; check range and hit")
        require(words[a-1][1] == words[b-1][1], f"{tag}: split at the line break")
        require(filled(beat["visual"]) and filled(beat["camera"]), f"{tag}: missing visual/camera")
        low = words[a-1][3] if a > 1 else 0
        high = words[b][3] if b < len(words) else ref["duration"]
        keys = beat["keys"]
        require(isinstance(keys, list) and len(keys) >= 2, f"{tag}: plan at least two keys")
        prev = -1
        for t, pose in keys:
            require(number(t) and low <= t < high and t > prev and filled(pose),
                    f"{tag}: order keys inside [{low}, {high}) with pose descriptions")
            prev = t
        begin, end = words[hit-1][3:]
        require(any(begin <= t < end for t, _ in keys), f"{tag}: no key on word {hit}")
        next_id = b + 1
    require(next_id == len(words) + 1, f"Missing words from {next_id}")
    return words[-1][1], len(words), len(beats)


def run(mode, source, sheet):
    ref = template(json.loads(source.read_text(encoding="utf-8")))
    if mode == "init":
        with sheet.open("x", encoding="utf-8") as out:
            json.dump(ref, out, ensure_ascii=False, indent=2)
        return
    data = json.loads(sheet.read_text(encoding="utf-8"))
    # Compare the locked JSON rows without Python's False == 0 / True == 1 coercion.
    require(json.dumps(data["words"]) == json.dumps(ref["words"])
            and number(data["duration"]) and data["duration"] == ref["duration"],
            "Changed timing or transcript; create a fresh map for this revision")
    return audit(ref, data["beats"])


def pacing(data):
    """Look for stretches worth watching. A scheduled accent does not prove a reveal."""
    hits = [data["words"][beat["hit"] - 1][3] for beat in data["beats"]]
    print(f"First planned accent {hits[0]:.2f}s; last {hits[-1]:.2f}s. Check the premise and result muted.")
    if hits[0] > 1:
        print("INSPECT opening: check whether the first second already shows the premise.")
    for a, b in zip(hits, hits[1:] + [data["duration"]]):
        if b - a > 5:
            print(f"INSPECT {a:.2f}–{b:.2f}s: continuous action, deliberate hold or repeated setup?")


def check_shots(shots, duration, candidate=None):
    """AST shot-list.json uses one-based start frames and exclusive stops at 30 fps."""
    require(isinstance(shots, list) and shots, "Expected a non-empty AST shot list")
    end = math.ceil(duration * 30 - 1e-7) + 1
    starts = [s["f"] for s in shots] + [end]
    require(starts[0] == 1 and all(type(a) is int and a < b for a, b in zip(starts, starts[1:])),
            "Fix missing, invalid or unordered shot starts at source; do not infer timing")
    differences = []
    corrected = []
    for i, (shot, stop) in enumerate(zip(shots, starts[1:]), 1):
        require(type(shot["stop"]) is int, f"Shot {i}: missing or invalid stop")
        if "hit" in shot:
            require(type(shot["hit"]) is int and shot["f"] <= shot["hit"] < stop,
                    f"Shot {i}: verify the accent against its intended shot")
        if shot["stop"] != stop:
            differences.append((i, shot["stop"], stop))
        corrected.append({**shot, "stop": stop})
    if differences:
        i, actual, expected = differences[0]
        message = f"Shot {i}: exclusive stop {actual}, expected {expected}. {len(differences)} mismatches."
        if candidate and all(abs(a - b) == 1 for _, a, b in differences):
            check_shots(corrected, duration)
            suggestion = json.dumps(corrected, ensure_ascii=False, indent=2, allow_nan=False)
            with candidate.open("x", encoding="utf-8") as output:
                output.write(suggestion)
            message += " Wrote a separately validated suggestion. Check source boundaries, regenerate and rerun."
        raise ValueError(message)
    return end - 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("init", "check"))
    parser.add_argument("source", type=Path)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--shots", type=Path, help="AST 30 fps shot-list.json with exclusive stops")
    parser.add_argument("--suggest-stops", type=Path, help="Write a new one-frame repair candidate only")
    args = parser.parse_args()
    if (args.suggest_stops and not args.shots) or (args.shots and args.mode != "check"):
        parser.error("Use check and --shots for shot bounds")
    try:
        result = run(args.mode, args.source, args.sheet)
        if result:
            plan = json.loads(args.sheet.read_text(encoding="utf-8"))
            if plan["duration"] <= 180:
                pacing(plan)
            if args.shots:
                shots = json.loads(args.shots.read_text(encoding="utf-8"))
                n = check_shots(shots, plan["duration"], args.suggest_stops)
                print(f"AST shot bounds: {len(shots)} shots, frames 1–{n} covered once.")
    except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError) as exc:
        parser.error(str(exc))
    if result:
        print("Plan only: %d lines, %d words, %d visual beats. Inspect actual frames." % result)
    else:
        print("Created draft. Fill beats before checking.")


if __name__ == "__main__":
    main()
