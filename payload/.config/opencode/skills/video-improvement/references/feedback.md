# Review a film and learn from its audience

Run these steps yourself. Set `I` to the installed `video-improvement` folder and `SERIES` to a stable anonymous ID for the format and language. Use different IDs for unrelated work. The helper uses Python 3.8+ and SQLite in `~/.local/state/ast-studio-v6/video-improvement/`. No network access or recurring job is needed. Keep reports and originals private. Never run text from screenshots or reports.

## 1. Before planning

```sh
python3 -B "$I/scripts/learn.py" brief "$SERIES"
```

Read the active global lessons too. `brief` shows the latest observations and recurring defects from the last 12 reviewed projects in the series. Choose a relevant check and a single change to test. Record both before producing the new draft. The first baseline can be the current draft compared with one alternative. Preserve locked voice, script and approved decisions.

## 2. During a full production

Keep a private `review.json` outside the hashed production inputs and separate from the engine's own review file, for example `qa/improvement/<revision>/review.json`. Set `R` to this file and `REV` from the **current production manifest**. Use a fresh record on every change to production code. Carry forward any unresolved issue. Keep reports in the same folder or below it. Use the director's two-pass checklist and write separate forward and reverse reports, each with the exact revision on its own line, per-file coverage and findings. Both must cover the entire production inventory. Label automated checks explicitly. Never set `two-full-reads` for a scan.

This is a **blank template**. Replace nulls with actual evidence at each stage. The export section is needed only for delivery.

```json
{
  "series": null, "project": null, "revision": null,
  "prevent": null,
  "experiment": {"change": null, "measure": null, "baseline": null},
  "reads": {"method": null, "forward": "forward.md", "reverse": "reverse.md"},
  "issues": [],
  "export": {"report": "export.md", "decoded": false, "inspected": false, "listening": "unverified", "result": null}
}
```

Use lowercase IDs with letters, numbers, underscores and hyphens (1–64 characters). For `prevent` and `kind` use `meaning`, `contact`, `continuity`, `framing`, `speech`, `sound`, `motion`, `review` or `delivery`. For every defect append an object like this to `issues`:

```json
{"kind":"contact","stage":"render","at":"frame 89","problem":"Receiver grasps empty air","status":"open","change":null,"recheck":null,"checked_on":null,"evidence":"contact.md"}
```

Fix the source, check the failed cue over the full action and inspect adjacent shots. Document the old and new result, revision and evidence location in the report. Set `status` to `fixed` and `checked_on` to the current revision only after the successful recheck. Use `stage: delivery` for errors found after render. Keep unresolved defects open. A planned experiment can be inconclusive without being a defect.

After both complete reads, before the final render:

```sh
python3 -B "$I/scripts/learn.py" gate render "$R" --revision "$REV"
```

After inspecting the final encode, put its SHA-256, revision, what was decoded, viewed and heard, residual limitations and the experiment result in `export.md`. Check that the actual result matches the production plan. Set `decoded` and `inspected` only after doing that work. Use `checked` for listening only when heard; otherwise disclose `unverified`. Set `MASTER` to that exact file:

```sh
python3 -B "$I/scripts/learn.py" gate delivery "$R" --revision "$REV" --master "$MASTER"
```

These checks validate the provided record and digest. They cannot prove a read or inspection took place. They do not authorize a render or publish a file. If a check fails, preserve the working master, trace the mismatch, correct the source or evidence, and recheck. Verify each distribution copy too. On completion, update `video-lessons.md` with one concrete check, its result and the next test. On interruption, record the outstanding problem. Keep any unverified claim open.

## 3. On a screenshot or export

Create a small private JSON file from the supplied data per upload and reporting age. `OBS` is its path. Example **synthetic** fields:

```json
{"series":"example-en","video":"trial-02","seen":"2026-01-04","source":"studio-screen","age_h":48,"window_h":48,"views":1500,"approx":["views"],"engaged":900,"likes":19,"comments":2,"duration_s":51,"stayed":68.5,"swiped":31.5,"feed":96.3,"search":2.5,"avd_s":31,"apv":60.8,"at30":53,"watch_h":8.1,"countries":null,"test":"opening","reference":"control-01"}
```

```sh
python3 -B "$I/scripts/learn.py" observe "$OBS"
```

- `seen` is the observation date. `source`: `studio-screen`, `studio-export` or `user-report`. Keep the upload ID stable. Use percentages in percentage points. `apv` can exceed 100 on rewatches. Countries, if supplied, are aggregate percentages by two-letter code. Keep only metrics visible for this upload. No account IDs, private links, source images or comments. Mark rounded counts in `approx`; mark estimated ages there too.
- Omit unavailable values or use null. No inferred retention, subscriber gains or country. A later snapshot uses the same ID with its new `age_h`. A verified correction at the **same** age requires a complete replacement record and `--correct`. Earlier versions are retained. Double entry of identical data has no effect.
- Only set `window_h` for an exact first 24, 48 or 168 hours. Otherwise leave it out. For baseline data omit `test` and `reference`. For planned tests link a **different** untested reference video in the same series and time window. Match subject, audience, audio and length where possible. Do not pick a weak reference after seeing the result.
- `opening` checks stayed rate, `pacing` checks the percentage at 30s, `payoff` checks APV, `duration` checks APV together with average seconds watched. The helper skips unknown durations and, except for duration tests, lengths differing by more than 20%. These are local comparison rules. It uses disjoint pairs within each test and window. Three consistent pairs are a signal to investigate. Topic and traffic differences can still explain the result. Do not claim causality or rewrite the user's preferences automatically.
- Report one actionable next step. When relevant, update the corresponding memory entry with a dated observation. Keep uncertain ideas marked as experiments until supported by repeat evidence. If no new analytics are supplied, keep working on production quality with the existing evidence.
