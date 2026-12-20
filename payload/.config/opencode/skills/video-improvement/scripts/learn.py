"""Private, offline Shorts observations and production review history. Python 3.8+."""
import argparse
from collections import Counter
from contextlib import closing
from datetime import date
import json
import math
from pathlib import Path
import re
import sqlite3
from statistics import median

from review import gate_review, require, slug

STATE = Path.home() / ".local/state/ast-studio-v6/video-improvement"
TESTS = {
    "opening": ("stayed", "Show the unusual result in the first second. Check it muted at phone size."),
    "pacing": ("at30", "Inspect the stretch before 30s. Replace a repeated setup with a visible consequence."),
    "payoff": ("apv", "Stage the result and a readable reaction on the final words."),
    "duration": ("apv", "Test a shorter original script before recording; also compare seconds watched."),
}
PREVENT = {
    "meaning": "Confirm the exact noun, quantity, negation and cause in the picture without captions.",
    "contact": "Check approach, contact, weight and release through the cut; inspect hands and supporting feet.",
    "continuity": "Track identity, location, time, owner and listener across every relevant cut.",
    "framing": "Watch the full action at phone size for blocked faces, props, text and eyelines.",
    "speech": "Check syllables against the speaking mouth and original recording, including the last word.",
    "sound": "Match Foley to the actual contact frame; check the exported mix for drift and masking.",
    "motion": "Decode adjacent frames around motion, lights and cuts; inspect blur, trails, flashes and holds.",
    "review": "Read every file twice on the final revision. Automated scans alone cannot count as either read.",
    "delivery": "Verify the complete export and its delivery copy before sending each once.",
}


def database(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(str(folder / "history.sqlite3"), timeout=10)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots (
            seq INTEGER PRIMARY KEY, series TEXT, video TEXT, age REAL, body TEXT
        );
        CREATE TABLE IF NOT EXISTS checks (
            series TEXT, project TEXT, revision TEXT, stage TEXT, proof TEXT, kinds TEXT,
            PRIMARY KEY(series, project, revision, stage)
        );
    """)
    return db


def validate(row):
    counts = {"views", "engaged", "likes", "comments"}
    percents = {"stayed", "swiped", "feed", "search", "at30"}
    other = {"avd_s", "apv", "watch_h", "duration_s", "age_h"}
    allowed = counts | percents | other | {
        "series", "video", "seen", "source", "approx", "countries", "window_h", "test", "reference"
    }
    require(type(row) is dict and row.keys() <= allowed, "Unexpected snapshot fields")
    for key in ("series", "video"):
        slug(row[key])
    date.fromisoformat(row["seen"])
    require(row["source"] in ("studio-screen", "studio-export", "user-report"), "Unknown source")
    require(row.get("age_h") is not None, "Age since publishing in hours required")
    for key in (counts | percents | other) & row.keys():
        n = row[key]
        if n is None:
            continue
        require(type(n) in (float, int) and math.isfinite(n) and n >= 0, "Invalid " + key)
        if key in counts:
            require(type(n) is int, "Expected a count: " + key)
        if key in percents:
            require(n <= 100, "Invalid percentage: " + key)
    require(row["age_h"] > 0 and row.get("duration_s") != 0, "Invalid age or duration")
    require(any(row.get(k) is not None for k in counts | percents | {"avd_s", "apv"}), "No data")
    if row.get("stayed") is not None and row.get("swiped") is not None:
        require(abs(row["stayed"] + row["swiped"] - 100) < .11, "Check stayed and swiped")
    if row.get("feed") is not None and row.get("search") is not None:
        require(row["feed"] + row["search"] < 100.11, "Check traffic sources")
    if row.get("at30") is not None and row.get("duration_s"):
        require(row["duration_s"] >= 30, "30-second retention cannot belong to this shorter clip")
    approx = row.get("approx", [])
    require(type(approx) is list and set(approx) <= counts | {"age_h", "duration_s"}
            and all(row.get(k) is not None for k in approx), "Invalid rounded fields")
    countries = {} if row.get("countries") is None else row["countries"]
    require(isinstance(countries, dict) and all(
        re.fullmatch("[A-Z]{2}", k) and type(v) in (float, int) and 0 <= v <= 100
        for k, v in countries.items()) and sum(countries.values()) <= 100.5, "Check geography")
    if row.get("window_h") is not None:
        require(row["window_h"] in (24, 48, 168) and row["window_h"] == row["age_h"]
                and "age_h" not in approx, "Use the precise reporting window only")
    if row.get("test") is not None or row.get("reference") is not None:
        require(row.get("test") in TESTS and slug(row.get("reference")) != row["video"],
                "Specify one test and a different reference video")


def observe(db, row, correct=False):
    """One complete record per age, retaining superseded rows. No implicit carry-forward."""
    validate(row)
    data = json.dumps(row, sort_keys=True, allow_nan=False)
    key = row["series"], row["video"], row["age_h"]
    with db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute(
            "SELECT body FROM snapshots WHERE series=? AND video=? AND age=? ORDER BY seq DESC LIMIT 1",
            key).fetchone()
        if previous:
            if json.loads(previous[0]) == row:
                return "already recorded"
            require(correct, "Different data at the same age: verify the source and use --correct")
        db.execute("INSERT INTO snapshots(series,video,age,body) VALUES(?,?,?,?)", (*key, data))
    return "recorded"


def observations(db, series):
    result = db.execute("""SELECT body FROM snapshots WHERE seq IN (
        SELECT max(seq) FROM snapshots WHERE series=? GROUP BY video,age) ORDER BY seq""", (slug(series),))
    return [json.loads(body) for (body,) in result]


def pairs(rows):
    """Compare only pre-labelled pairs. Never pool different ages or count a video twice per group."""
    index = {(r["video"], r.get("window_h")): r for r in rows if r.get("window_h")}
    groups = {}
    for (video, window), a in index.items():
        b = index.get((a.get("reference"), window))
        if not b or a["series"] != b["series"] or b.get("test"):
            continue
        test = a["test"]
        metric = TESTS[test][0]
        if any(r.get(metric) is None or not r.get("duration_s") for r in (a, b)):
            continue
        lengths = a["duration_s"], b["duration_s"]
        if test == "duration" and lengths[0] == lengths[1]:
            continue
        if test != "duration" and max(lengths) > 1.2 * min(lengths):
            continue
        if metric == "at30" and min(lengths) < 30:
            continue
        if test == "duration" and any(r.get("avd_s") is None for r in (a, b)):
            continue
        values, used = groups.setdefault((test, window), ([], set()))
        if used.intersection((video, b["video"])):
            continue
        used.update((video, b["video"]))
        values.append((a[metric] - b[metric], a["avd_s"] - b["avd_s"] if test == "duration" else None))
    return groups


def brief(db, series):
    rows = observations(db, series)
    latest = {}
    for r in rows:
        if r["video"] not in latest or r["age_h"] >= latest[r["video"]]["age_h"]:
            latest[r["video"]] = r
    lines = [f"{series}: {len(latest)} distinct uploads. Unavailable metrics stay unknown."]
    for r in list(latest.values())[-5:]:
        def metric(k, unit="%"):
            if r.get(k) is None:
                return "pending"
            return ("~" if k in r.get("approx", []) else "") + str(r[k]) + unit
        rate = "pending"
        if r.get("views") and r.get("likes") is not None:
            rate = f"~{100*r['likes']/r['views']:.2f}%"
        lines.append(f"{r['video']} {metric('age_h','h')}: stayed {metric('stayed')}, "
                     f"APV {metric('apv')}, AVD {metric('avd_s','s')}, at30 {metric('at30')}, "
                     f"likes/views {rate}.")
    comparisons = pairs(rows)
    if not comparisons:
        lines.append("No comparable labelled pair yet. Use these as observations only.")
    for (test, window), (values, _) in comparisons.items():
        differences = [value for value, _ in values]
        status = "mixed or insufficient"
        if len(values) >= 3 and all(x > 0 for x in differences):
            status = "repeated positive signal; inspect confounders"
        if len(values) >= 3 and all(x < 0 for x in differences):
            status = "repeated decline; reconsider change"
        if test == "duration":
            delta = median(seconds for _, seconds in values)
            status = ("trade-off; inspect watch time" if delta < 0 < median(differences) else status)
            lines.append(f"Duration test: median AVD change {delta:+.1f}s")
        lines.append(f"{test} {window}h, {len(values)} pairs, median {TESTS[test][0]} "
                     f"{median(differences):+.1f} pp: {status}.")
    if rows:
        # Propose a diagnostic, never silently impose an edit or declare a winning hook.
        focus = "opening"
        if comparisons:
            tested, window = max(comparisons, key=lambda key: (len(comparisons[key][0]), key[1]))
            samples = comparisons[tested, window][0]
            focus = tested
            if len(samples) >= 3 and (all(d > 0 for d, _ in samples) or all(d < 0 for d, _ in samples)):
                focus = "pacing" if tested == "opening" else "opening"
                if focus == "pacing" and not any(r.get("at30") is not None for r in latest.values()):
                    focus = "payoff"
        lines.append(f"Possible next test ({TESTS[focus][0]}): {TESTS[focus][1]}")
    risks = Counter()
    for (kinds,) in db.execute("""SELECT kinds FROM checks WHERE rowid IN (
            SELECT max(rowid) FROM checks WHERE series=? AND stage='delivery' GROUP BY project)
            ORDER BY rowid DESC LIMIT 12""", (series,)):
        risks.update(json.loads(kinds))
    for kind, count in risks.most_common(3):
        lines.append(f"Prevent {kind} ({count} reviewed projects): {PREVENT[kind]}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("brief").add_argument("series")
    add = commands.add_parser("observe")
    add.add_argument("snapshot", type=Path)
    add.add_argument("--correct", action="store_true")
    gate = commands.add_parser("gate")
    gate.add_argument("stage", choices=["render", "delivery"])
    gate.add_argument("record", type=Path)
    gate.add_argument("--revision", required=True)
    gate.add_argument("--master", type=Path, help="Exact verified export required at delivery")
    args = parser.parse_args()
    try:
        with closing(database(STATE)) as db:
            if args.command == "brief":
                print(brief(db, args.series))
            elif args.command == "observe":
                row = json.loads(args.snapshot.read_text(encoding="utf-8"))
                print(observe(db, row, args.correct))
                print(brief(db, row["series"]))
            else:
                print(gate_review(db, args.stage, args.record, args.revision, PREVENT, args.master))
    except (ValueError, KeyError, OSError, TypeError, sqlite3.Error) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
