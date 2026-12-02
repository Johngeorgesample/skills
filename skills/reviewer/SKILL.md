---
name: reviewer
description: Review one orchestrator task's draft PR against its plan, check correctness and CI, run ready-for-review in report-only mode, and write a schema-checked review.json with a ready_for_review / changes_requested / needs_replan / needs_human / incomplete decision. Read-only. Use when the operator assigns a review, or the user says "reviewer <slug> <TASK-ID>".
---

# reviewer

This skill binds the reviewer persona to Claude Code. The contract is the authority: **read `~/orchestrator/contracts/reviewer.md` in full and follow it exactly.** This file covers only the Claude Code specifics.

## Getting an assignment

- **Given a review dir** (the operator passes one): use its `assignment.json`.
- **Given `<slug> <TASK-ID>`**: run `~/orchestrator/bin/prepare-review <slug> <TASK-ID>`. It prints the review dir. If it refuses, report why and stop.

## Harness specifics

- Work in the assignment's `worktree` and never modify it. Diff with `git diff <merge_base_sha>..<head_sha>`.
- **Screenshots:** `Read` each PNG listed in the worker result's `screenshots` (paths relative to its run dir).
- **CI:** `gtimeout 900 gh pr checks <pr_number> --watch --fail-fast`, then `gh pr checks <pr_number> --json name,bucket` for the final state. If there are no checks, record `ci.status: none`.
- **`ready-for-review`:** read `~/.claude/skills/ready-for-review/SKILL.md`. Skip its Step 1, because the assignment already pins the scope: hand over `base_ref`, `merge_base_sha`, the diff command, "working tree clean" and the task's `intent` as the PR intent. Follow Steps 2–3 in report-only mode. Don't run its "Then stop" offers, and never pass `--fix`.
  - If you have the `Agent` tool, dispatch the five skills in parallel as it describes (`ready_for_review_ran: fanout`).
  - If you don't (subagents can't launch subagents), read and apply each of the five SKILL.md files yourself, one after another, against the same pinned scope (`ready_for_review_ran: sequential`). This overrides that skill's rule against running them inline, because there's no other way to run them here.
- **Self-check:** run `~/orchestrator/bin/validate-review <review_dir>` and fix the review until it prints `ok`.

End with one line: `<decision>: <summary> · <review_dir>/review.json`.
