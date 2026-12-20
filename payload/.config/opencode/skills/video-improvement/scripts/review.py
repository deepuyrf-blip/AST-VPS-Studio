"""Check the reviewer's record. This cannot attest that a human actually read or watched anything."""
import hashlib
import json
from pathlib import Path
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def slug(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value),
            "Use a short anonymous lowercase ID")
    return value


def filled(value):
    return isinstance(value, str) and value.strip().lower() not in (
        "", "todo", "tbd", "pending", "n/a", "...", "placeholder", "unknown")


def proof_file(folder, name, revision, master_hash=None):
    require(filled(name) and not Path(name).is_absolute(), "Supply a relative review report path")
    path = (folder / name).resolve()
    require(folder in path.parents and path.is_file() and path.stat().st_size <= 8 * 1024 ** 2,
            "Review report missing, outside review folder or over 8 MiB")
    text = path.read_text(encoding="utf-8").strip()
    require(re.search(r"(?<![\w-])" + re.escape(revision) + r"(?![\w-])", text) and
            filled(text.replace(revision, "")), "Report lacks current revision or evidence")
    if master_hash:
        require(master_hash in text, "Delivery file differs from the inspected export; recheck the exact file")
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def digest_file(path):
    require(path is not None and path.is_file() and path.stat().st_size > 0, "Missing or empty --master")
    digest = hashlib.sha256()
    with path.open("rb") as media:
        for chunk in iter(lambda: media.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def gate_review(db, stage, path, revision, categories, master=None):
    folder = path.resolve().parent
    record = json.loads(path.read_text(encoding="utf-8"))
    require(stage in {"render", "delivery"} and filled(revision) and record["revision"] == revision,
            "Wrong revision; restart both reads on the active source revision")
    key = (slug(record["series"]), slug(record["project"]), slug(revision))
    require(record["prevent"] in categories, "Choose a relevant earlier risk")
    require(all(filled(record["experiment"][k]) for k in ("change", "measure", "baseline")),
            "Specify one change, how to check it and its baseline")
    reads = record["reads"]
    require(reads["method"] == "two-full-reads", "Automated scans cannot replace both full reads")
    reports = [proof_file(folder, reads[k], revision) for k in ("forward", "reverse")]
    require(reports[0] != reports[1], "The two read reports are identical")
    require(type(record["issues"]) is list, "List all defects, including unresolved ones")
    kinds = set()
    before = []
    for issue in record["issues"]:
        kind = issue["kind"]
        require(kind in categories and issue["stage"] in ("render", "delivery"), "Unknown issue type or stage")
        require(issue["status"] == "fixed" and issue["checked_on"] == revision and
                all(filled(issue[k]) for k in ("at", "problem", "change", "recheck")),
                f"Unresolved {kind}: fix the source, inspect the same cue and its neighbors, then recheck")
        digest = proof_file(folder, issue["evidence"], revision)
        if issue["stage"] == "render":
            before.append((issue, digest))
        kinds.add(kind)
    fingerprint = [reports, record["experiment"], record["prevent"], before]
    proof = hashlib.sha256(json.dumps(fingerprint, sort_keys=True).encode()).hexdigest()
    if stage == "delivery":
        render = db.execute("SELECT proof FROM checks WHERE series=? AND project=? AND revision=? "
                            "AND stage='render'", key).fetchone()
        require(render == (proof,), "No matching render review; reopen both passes if production changed")
        export = record["export"]
        require(export["decoded"] is True and export["inspected"] is True and filled(export["result"])
                and export["listening"] in ("checked", "unverified"), "Complete actual export QA first")
        master_hash = digest_file(master)
        require(proof_file(folder, export["report"], revision, master_hash) not in reports,
                "Use a separate decoded export report")
        proof = master_hash
    with db:
        db.execute("INSERT OR REPLACE INTO checks(series,project,revision,stage,proof,kinds) VALUES(?,?,?,?,?,?)",
                   (*key, stage, proof, json.dumps(sorted(kinds))))
    result = f"{stage} record checked for {revision}. Separate approval, media and source checks still apply."
    if stage == "delivery" and export["listening"] == "unverified":
        result += " Disclose unverified listening."
    return result
