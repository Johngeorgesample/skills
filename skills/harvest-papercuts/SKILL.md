---
name: harvest-papercuts
description: Harvest append-only PAPERCUTS.md ledgers across one or many repos, cluster recurring friction, and turn them into concrete CLAUDE.md rules (global or repo-level) and verified GitHub issues or improve-style fix plans. Use when the user says "harvest papercuts", "papercut harvester", "review papercuts", "triage papercuts", "promote papercuts", "what keeps biting us", or wants to turn PAPERCUTS.md logs into durable fixes.
---

# Harvest Papercuts

`PAPERCUTS.md` ledgers are great for capturing friction in the moment, and useless if nobody ever harvests them. Your job: turn raw papercut logs across one or many repos into two durable outputs:

1. **Rules** promoted to global `~/.claude/CLAUDE.md` or a repo's `CLAUDE.md` so agents stop stepping on the same rakes.
2. **Fixes** for real repo bugs and DX gaps — either **GitHub issues** or self-contained **`improve`-style fix plans** (`plans/<nnn>-<slug>.md`).

## Hard Rules

1. **Never edit or delete existing lines in `PAPERCUTS.md`.** Those ledgers are append-only. Only append a brief harvest/resolution note if the user explicitly asks for one.
2. **Propose before writing.** Present the harvest report and wait for the user's selection before editing any `CLAUDE.md`, creating any GitHub issue, or writing any plan file.
3. **Read the target `CLAUDE.md` before proposing a rule.** Never propose a rule that is already documented; instead, propose tightening or clarifying an existing rule if agents still hit the trap despite it.
4. **Verify repo bugs are still live before recommending a fix.** Papercuts age fast. Open the referenced file, check `git log`, and check existing `plans/` or open GitHub issues before putting a bug in the fix table.
5. **Respect context-window economics.** Every line in global `~/.claude/CLAUDE.md` loads into every session. Be ruthless: only promote rules that are crisp, imperative, and likely to recur. Leave one-offs in the ledger.
6. **Check repo visibility before filing GitHub issues.** Run `gh repo view -R <owner/repo> --json visibility` first. On public repos, strip local machine paths, private hostnames, personal tool quirks, or sensitive details before proposing the issue body.

## Invocation Variants

- **Bare invocation** → scan the current working directory (works from a workspace root like `~/development` for a cross-repo harvest, or inside a single repo).
- **`<path...>`** or **`--repo <name>`** → scope the scan to specific repos or directories.
- **`--since YYYY-MM-DD`** (or natural language like "last 30 days") → only harvest entries on or after that date.
- **`--rules-only`** → only produce Track A (CLAUDE.md rule promotions).
- **`--fixes-only`** → only produce Track B (GitHub issues / fix plans).

## Phase 1 — Scan (deterministic)

Run the bundled scanner script rather than hand-grepping `PAPERCUTS.md` files (it handles git worktree grouping, duplicate collapsing across worktrees, remote detection, and markdown edge cases):

```bash
<skill-dir>/scan.py <targets> --format json
```

Pass `--since YYYY-MM-DD` or `--repo <name>` when the user scoped the harvest.

Next, silently read the existing rules so you know what is already covered:
- Global instructions: `~/.claude/CLAUDE.md` (and `~/.agents/AGENTS.md` if present).
- Repo instructions: `<repo>/CLAUDE.md` (or `AGENTS.md`) for repos with entries worth promoting.

Also note any in-ledger resolution entries (e.g., *"Reviewing this ledger… entries X and Y are resolved"*) so you don't resurface closed papercuts.

## Phase 2 — Cluster, Verify & Classify

Work through the parsed entries and cluster semantically identical or closely related items — even when wording differs across repos (e.g. `grep --include=*.css` and `grep --include=*` are the same **zsh unquoted glob** trap; `node_modules` symlink failures across Turbopack and `.gitignore` are the same **git worktree `node_modules`** cluster).

For each cluster or standalone entry, sort it into exactly one bucket:

### Bucket 1: Promote → Global `~/.claude/CLAUDE.md`
Cross-repo environment, shell, OS, or CLI traps. Strongest signal: **2+ occurrences** or **2+ repos** (or a single high-pain environment landmine like shadowed binaries or non-interactive shell defaults).
- **Rule quality bar:** 1–2 short imperative lines naming the exact trigger and the exact fix (e.g. *"Quote glob arguments passed to commands (`--include='*.ts'`); this shell is zsh and aborts on unmatched globs."*). Never write vague advice like *"Be careful with zsh."*
- Note when a later papercut evolved the best workaround (e.g., preferring APFS `cp -Rc node_modules` over `npm ci` or symlinking).

### Bucket 2: Promote → Repo `CLAUDE.md`
Repo-specific operational facts agents keep re-discovering (test runner commands, lint commands, UI layout constraints, local DB quirks, required pairing/env steps).
- Check whether the repo already has a `CLAUDE.md`; if not, note that promoting it would create one (or suggest putting it in `README.md` / `CONTRIBUTING.md` instead).

### Bucket 3: Fix → GitHub Issue or `improve`-Style Plan
Concrete bugs, missing guards, broken scripts, missing `.gitignore` entries, or missing local test harnesses inside a repo.
- **Verify live status first:** inspect the actual file or `git log` in that repo. If it's already fixed, move it to **Skipped (resolved)** with the commit/evidence.
- If the repo has a GitHub remote, check `gh issue list -R <owner/repo> --limit 30 --json number,title` (when quick/available) and any existing `<repo>/plans/README.md` so you don't duplicate tracked work.
- Recommend the right output format per item:
  - **GH issue** — small/medium self-contained bugs or chores best tracked in the repo's backlog (e.g. adding `.temp/` to `.gitignore`, checking `java -version` before `rm`).
  - **`improve` plan** — larger or trickier fixes where an executor agent needs exact code excerpts, boundaries, and verification commands (e.g. adding a local SQL test harness, refactoring a server SIGTERM/port lifecycle).

### Bucket 4: Leave in Ledger (Skip)
- Already fixed in git or already documented in `CLAUDE.md`.
- One-off external service hiccups, transient locks, or human-only one-time actions.
- Low-recurrence noise that isn't worth spending context tokens on.

## Phase 3 — Present the Harvest & Confirm

Keep the report scannable and concrete. Do not dump all raw entries back at the user.

1. **Header:** `Scanned N entries across M repos (date range) → K clusters`.
2. **Track A — Proposed Rule Promotions** (skip if `--fixes-only`):
   Group by target file (`~/.claude/CLAUDE.md`, `<repo>/CLAUDE.md`). For each proposed rule, show:
   - **#** | **Target** | **Signal** (e.g. `5× across 2 repos`) | **Proposed Rule (verbatim)**
   - If refining an existing rule, show the existing line and the proposed replacement.
3. **Track B — Verified Live Repo Fixes** (skip if `--rules-only`):
   Order by leverage (pain × recurrence ÷ effort):
   - **#** | **Repo** | **Friction** | **Verified Evidence** (`file:line`) | **Suggested Output** (`GH issue` / `improve plan`)
4. **Skipped / Already Covered:**
   One short bulleted summary grouped by reason (*Already fixed*, *Already in CLAUDE.md*, *One-off / low leverage*) with counts so the user can see nothing was silently lost.

End with a concrete recommendation (e.g. *"I'd promote Global #1–#4 and file issues for Repo #1 and #3 — which ones do you want me to apply?"*) and wait for confirmation.

## Phase 4 — Execute Approved Actions

Apply only what the user approved:

### Editing `CLAUDE.md` files
- Integrate new rules into the most relevant existing section (create a short `## Environment & Shell` or `## Conventions` section only if none fits).
- Keep edits minimal and match the file's existing voice and bullet style.
- Show the exact diff or added lines afterward.

### Filing GitHub issues
- Verify repo visibility (`gh repo view -R <owner/repo> --json visibility`). If public, sanitize local paths or private setup details and confirm any borderline items before creating.
- Create with `gh issue create -R <owner/repo> --title "..." --body "..."` using a crisp body: **Problem** (from the verified papercut), **Evidence** (`file:line`), and **Suggested fix**.
- Report every created issue URL.

### Writing `improve`-style fix plans
- Inspect every cited file directly (never quote from memory).
- Stamp `git rev-parse --short HEAD` at the top of the plan.
- Write to `<repo>/plans/<nnn>-<slug>.md` (or `<repo>/advisor-plans/` if `plans/` holds unrelated files). If `<repo>/plans/README.md` exists, keep numbering monotonic and add a row to the index table.
- Make each plan self-contained for a weaker executor model:
  - **Context & why** (originating papercut date/summary + live evidence)
  - **In scope / Out of scope** (explicit file boundaries)
  - **Ordered steps** with exact file paths, current-state excerpts, and per-step verification commands
  - **Done criteria** (machine-checkable commands and expected output)
  - **Escape hatch** (when to stop and report back instead of improvising)

### Optional ledger breadcrumb
After applying actions, ask if the user wants a single append-only harvest line added to any affected `PAPERCUTS.md` (never do this unprompted):
```markdown
- **YYYY-MM-DD** — Harvested papercuts → promoted <N> rules to CLAUDE.md and filed <#issue / plan>. _Originals kept per append-only._
```
