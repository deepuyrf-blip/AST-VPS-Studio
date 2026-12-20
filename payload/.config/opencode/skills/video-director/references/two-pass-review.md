# Video code review — copy to the current project, one record per revision

Project / revision / script and timing IDs:

Include every production source, config and generated file used by this cut. Record a content hash or equivalent version for each. Add as many rows as needed. Keep this report outside the hashed production files.

| File / version | Pass 1: complete read, source → output | Pass 2: complete re-read, output → source |
| --- | --- | --- |
| | | |

## 1. Source → picture
- All files and code paths read; lines, words, props, animation and sound traced:
- Syntax, cue coverage, plan, frame preflight and checks actually run:
- Findings, fixes, remaining gaps and verdict:

## 2. Picture → source
- Same revision confirmed; independent second full read:
- Recalculated boundaries and edge cases; preview timestamps and expected vs observed results:
- Findings, fixes, remaining gaps and verdict:

If production code changes, make a fresh record and redo **both** passes. No final render on pending or failed checks. After rendering, record separate final-file checks, delivery status and lessons.
