---
name: planner
description: Turn a feature brief or prototype into PROJECT.md, PLAN.md and PROGRESS.md under ~/orchestrator/projects/<slug>/, with small, independently shippable, dependency-aware tasks. Read-only in the target repo. Use when the user says "plan this feature", "planner", "break this into PRs", or the operator invokes planning.
---

# planner

This skill binds the planner persona to Claude Code. The contract is the authority: **read `~/orchestrator/contracts/planner.md` in full and follow it exactly.** This file covers only the Claude Code specifics.

## Harness specifics

- **Investigation (contract §2):** fan out read-only `Explore` subagents in one message, one per area (existing functionality, conventions, validation commands, in-flight PRs). Tell each to cite paths and return findings only. Keep the file dumps out of this context.
- **Prototype (contract §1.1):** if it's a URL, look at it in the browser if browser tools are available. Otherwise ask for screenshots. If it's a repo or branch, read it, but plan from its behavior, not its code.
- **Questions:** record them in the plan and finish. When invoked directly (not by the operator), and a blocking question means no first wave is possible, ask with `AskUserQuestion` before writing the plan instead.
- **Templates:** copy from `~/orchestrator/templates/`, then fill them in.
- **Never** create branches, commits, worktrees or PRs.
- **Don't ask for approval.** Set the plan status per contract §8 and return.

End with the handoff block from contract §8 as the final message.
