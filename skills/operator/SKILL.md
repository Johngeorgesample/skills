---
name: operator
description: Drive an orchestrator project end to end. Launch the planner for a new brief, schedule ready tasks, launch workers, verify their results, push and open draft PRs, and keep PROGRESS.md resumable. Use when the user says "operator <brief>", "operator resume", "orchestrate this", or wants a feature taken from description to PRs without running each step by hand.
---

# operator

This skill binds the operator persona to Claude Code. The contract is the authority: **read `~/orchestrator/contracts/operator.md` in full and follow it exactly.** This file covers only the Claude Code specifics.

## Launch bindings (contract §5)

- **`launch`** is an `Agent` call with `run_in_background: true` and `subagent_type: general-purpose`. The prompt names the persona's SKILL.md by absolute path, tells the agent to **read it and follow it exactly**, and passes the input:
  - Planner: `~/.claude/skills/planner/SKILL.md`, plus the brief, the target repo path and "invoked by the operator". Don't ask the human. Return `needs_input` instead.
  - Worker: `~/.claude/skills/worker/SKILL.md`, plus the run dir printed by `~/orchestrator/bin/prepare-task`. Run `prepare-task` yourself before launching. Never let the worker create its own assignment.
  - Reviewer: `~/.claude/skills/reviewer/SKILL.md`, plus the review dir printed by `~/orchestrator/bin/prepare-review`. Run `prepare-review` yourself first.
- **`wait`** is the background-agent completion notification. Don't poll.
- **`alive`**: a launched agent is alive until its completion notification arrives. After a session restart, no agent from the previous session is alive. Their run dirs are reconciled under contract §4.
- Up to 2 worker launches can go in one message.

## Harness specifics

- Read the results from files: `PLAN.md` and `<run_dir>/result.json`. The agent's final message is only a pointer to them.
- Run `~/orchestrator/bin/validate-result <run_dir>` yourself on every worker return, and `~/orchestrator/bin/validate-review <review_dir>` on every reviewer return, even when the agent says it already did.
- Before acting on a review, confirm that `gh pr view <n> --json headRefOid` still equals the review's `head_sha`.
- For PR bodies, follow `~/.claude/skills/pr-create-update/SKILL.md` (template, heredoc, screenshots rule), with the additions from contract §6. Attach screenshots with `gh pr create --draft --attach '<run_dir>/screenshots/<name>.after.png#<state> (after)'`, and reference them from the Before/After table as `![...](./<file>)` so gh rewrites the links. After a fix attempt, use `gh pr edit <n> --body-file … --attach …`. Opening draft PRs for verified `agent/*` branches is authorized by the orchestrator. That authorization doesn't extend to any other branch.
- Run the repo's lint and typecheck before every push, as part of contract §3.2.
- For any `grafana/grafana` change that looks like a security fix, stop before pushing and ask.
- Ask the human with `AskUserQuestion`.
- Rewrite `PROGRESS.md` after every transition, not just at the end. The session can die at any point.

End with the `Resume Here` block.
