---
name: worker
description: Implement one task from an orchestrator PLAN.md in its own worktree, validate it, commit it on agent/<slug>/<TASK-ID>, and write a schema-checked result.json. Never pushes or opens PRs. Use when the user says "worker <slug> <TASK-ID>", "implement TASK-xxx", or the operator assigns a task.
---

# worker

This skill binds the worker persona to Claude Code. The contract is the authority: **read `~/orchestrator/contracts/worker.md` in full and follow it exactly.** This file covers only the Claude Code specifics.

## Getting an assignment

- **Given a run dir** (the operator passes one): use its `assignment.json`.
- **Given `<slug> <TASK-ID>`**: run `~/orchestrator/bin/prepare-task <slug> <TASK-ID>` (add `--resume` to continue an earlier attempt's branch). It prints the run dir. If it refuses, report why and stop. Don't hand-create worktrees or branches.

## Harness specifics

- `cd` into `worktree` before doing anything. Every edit, command and commit happens there.
- **Validation logs:** run each command as `cd <worktree> && <command> > <run_dir>/logs/<n>-<name>.log 2>&1; echo $?`. The echoed value is the `exit_code`. In `result.json`, `log` is relative to `run_dir` (e.g. `logs/1-typecheck.log`).
- **Commits:** follow the repo's commit conventions (commitlint, American spelling). Committing on the task branch inside the worker worktree is authorized by the orchestrator. That authorization doesn't cover any other branch, and it never covers pushing.
- **Screenshots:** follow `PROJECT.md § Screenshots`. Start the app in its own tmux window (`tmux new-window -d -n <slug>-<TASK-ID> -c <worktree> '<start command>'`) on a port no other worker is using, and wait until it responds. Capture with the repo's Playwright (`npx playwright screenshot --wait-for-selector '<selector>' <url> <run_dir>/screenshots/<name>.after.png`), or with a throwaway script in `run_dir` for states that need interaction (throttling, clicks). Then `Read` each PNG to confirm it shows the named state. Kill the window afterward (`tmux kill-window -t <slug>-<TASK-ID>`).
- **Self-check:** run `~/orchestrator/bin/validate-result <run_dir>` before handing back. Fix the result file, not the code, until it prints `ok`.
- Use the repo's existing skills for implementation where they apply. Don't run `/commit-push`, `/pr-create-update` or anything else that publishes.

End with one line: `<status>: <summary> · <run_dir>/result.json`.
