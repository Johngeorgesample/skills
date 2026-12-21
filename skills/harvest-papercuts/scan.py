#!/usr/bin/env python3
"""Scan one or more directories/files for PAPERCUTS.md ledgers and emit structured data.

Zero external dependencies (Python 3 stdlib only). Designed to be called by the
harvest-papercuts skill or directly from the terminal.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    ".venv",
    "venv",
    "__pycache__",
    "target",
    "vendor",
    ".turbo",
    ".cache",
}

# Standard ledger line:
#   - **2026-10-14** — Context → Symptom. _Takeaway._
# Tolerates bold or plain dates, em-dash/en-dash/hyphen separators, missing arrow,
# and missing trailing italic takeaway.
BULLET_RE = re.compile(r"^\s*[-*]\s+(.*)$")
DATE_PREFIX_RE = re.compile(
    r"^(?:\*\*)?(\d{4}-\d{2}-\d{2})(?:\*\*)?\s*(?:—|–|--|-|:)\s*(.*)$"
)
GITHUB_REMOTE_RE = re.compile(
    r"(?:git@github\.com:|https?://github\.com/)([^/]+/[^/\s]+?)(?:\.git)?$"
)


@dataclass
class RepoMeta:
    repo: str
    dir_name: str
    root: str
    is_worktree: bool
    remote: str | None


@dataclass
class PapercutEntry:
    id: str
    repo: str
    dir: str
    is_worktree: bool
    remote: str | None
    file: str
    line: int
    date: str | None
    context: str
    symptom: str | None
    takeaway: str | None
    raw: str
    also_seen_in: list[str]


def run_git(cwd: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def normalize_remote(url: str | None) -> str | None:
    if not url:
        return None
    match = GITHUB_REMOTE_RE.search(url.strip())
    if match:
        return match.group(1)
    return url.strip()


def inspect_repo(papercuts_file: Path) -> RepoMeta:
    parent = papercuts_file.parent.resolve()
    top = run_git(parent, "rev-parse", "--show-toplevel")
    if not top:
        return RepoMeta(
            repo=parent.name,
            dir_name=parent.name,
            root=str(parent),
            is_worktree=False,
            remote=None,
        )

    top_path = Path(top).resolve()
    git_dir_raw = run_git(top_path, "rev-parse", "--git-dir")
    common_dir_raw = run_git(top_path, "rev-parse", "--git-common-dir")

    git_dir = (top_path / git_dir_raw).resolve() if git_dir_raw else None
    common_dir = (top_path / common_dir_raw).resolve() if common_dir_raw else None
    is_worktree = bool(git_dir and common_dir and git_dir != common_dir)

    if is_worktree and common_dir and common_dir.name == ".git":
        canonical_name = common_dir.parent.name
    else:
        canonical_name = top_path.name

    remote = normalize_remote(run_git(top_path, "remote", "get-url", "origin"))
    return RepoMeta(
        repo=canonical_name,
        dir_name=top_path.name,
        root=str(top_path),
        is_worktree=is_worktree,
        remote=remote,
    )


def discover_files(
    targets: Iterable[Path], max_depth: int, filename: str = "PAPERCUTS.md"
) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()

    for raw_target in targets:
        target = raw_target.expanduser().resolve()
        if not target.exists():
            continue
        if target.is_file():
            if target not in seen:
                seen.add(target)
                found.append(target)
            continue

        direct = target / filename
        if direct.is_file() and direct not in seen:
            seen.add(direct)
            found.append(direct)

        if max_depth <= 0:
            continue

        base_depth = len(target.parts)
        for root, dirs, files in os.walk(target):
            root_path = Path(root)
            depth = len(root_path.parts) - base_depth
            if depth >= max_depth:
                dirs[:] = []
            else:
                dirs[:] = sorted(
                    d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")
                )
            if filename in files:
                candidate = (root_path / filename).resolve()
                if candidate not in seen:
                    seen.add(candidate)
                    found.append(candidate)

    return sorted(found)


def extract_trailing_takeaway(text: str) -> tuple[str, str | None]:
    """Split a trailing `_takeaway_` off the end of an entry without tripping on backticks."""
    stripped = text.rstrip()
    if stripped.endswith("_."):
        end_idx = len(stripped) - 2
    elif stripped.endswith("_"):
        end_idx = len(stripped) - 1
    else:
        return text, None

    # Find candidate opening `_` positions outside inline code spans (`...`).
    in_code = False
    candidates: list[int] = []
    for i, ch in enumerate(stripped[:end_idx]):
        if ch == "`":
            in_code = not in_code
            continue
        if in_code or ch != "_":
            continue
        prev_ok = i > 0 and stripped[i - 1].isspace()
        next_ok = i + 1 < end_idx and not stripped[i + 1].isspace() and stripped[i + 1] != "_"
        if prev_ok and next_ok:
            candidates.append(i)

    if not candidates:
        return text, None

    open_idx = candidates[-1]
    main = stripped[:open_idx].rstrip()
    takeaway = stripped[open_idx + 1 : end_idx].strip()
    if not main or not takeaway:
        return text, None
    return main, takeaway


def split_entry_text(body: str) -> tuple[str | None, str, str | None, str | None]:
    date: str | None = None
    rest = body.strip()

    date_match = DATE_PREFIX_RE.match(rest)
    if date_match:
        date = date_match.group(1)
        rest = date_match.group(2).strip()

    rest, takeaway = extract_trailing_takeaway(rest)

    if " → " in rest:
        context, symptom = rest.split(" → ", 1)
        return date, context.strip(), symptom.strip(), takeaway
    if " -> " in rest:
        context, symptom = rest.split(" -> ", 1)
        return date, context.strip(), symptom.strip(), takeaway

    return date, rest, None, takeaway


def make_entry_id(repo: str, date: str | None, raw: str) -> str:
    payload = f"{repo}|{date or ''}|{raw.strip()}".encode("utf-8")
    digest = hashlib.sha1(payload).hexdigest()[:8]
    return f"{repo}:{digest}"


def parse_file(path: Path, meta: RepoMeta) -> list[PapercutEntry]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    entries: list[PapercutEntry] = []

    current_line: int | None = None
    current_parts: list[str] = []

    def flush() -> None:
        nonlocal current_line, current_parts
        if current_line is None or not current_parts:
            return
        raw = " ".join(part.strip() for part in current_parts if part.strip())
        date, context, symptom, takeaway = split_entry_text(raw)
        entries.append(
            PapercutEntry(
                id=make_entry_id(meta.repo, date, raw),
                repo=meta.repo,
                dir=meta.dir_name,
                is_worktree=meta.is_worktree,
                remote=meta.remote,
                file=str(path),
                line=current_line,
                date=date,
                context=context,
                symptom=symptom,
                takeaway=takeaway,
                raw=raw,
                also_seen_in=[],
            )
        )
        current_line = None
        current_parts = []

    in_code_fence = False
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code_fence = not in_code_fence
            if current_line is not None:
                current_parts.append(line)
            continue
        if in_code_fence:
            if current_line is not None:
                current_parts.append(line)
            continue

        bullet_match = BULLET_RE.match(line)
        if bullet_match and not line.startswith(("  ", "\t")):
            flush()
            current_line = idx
            current_parts = [bullet_match.group(1)]
        elif current_line is not None and line.startswith(("  ", "\t")) and stripped:
            current_parts.append(stripped)
        elif not stripped:
            flush()
        else:
            # Headings or prose lines outside bullets end any open bullet.
            flush()

    flush()
    return entries


def deduplicate_entries(entries: list[PapercutEntry]) -> tuple[list[PapercutEntry], int]:
    """Collapse exact duplicates across a repo and its worktrees, preferring the main checkout."""
    by_key: dict[tuple[str, str | None, str], PapercutEntry] = {}
    ordered: list[PapercutEntry] = []
    collapsed = 0

    # Process non-worktrees first so the canonical checkout owns the primary record.
    prioritized = sorted(entries, key=lambda e: (e.is_worktree, e.file, e.line))
    for entry in prioritized:
        key = (entry.repo, entry.date, entry.raw.strip())
        existing = by_key.get(key)
        if existing is None:
            by_key[key] = entry
            ordered.append(entry)
        else:
            collapsed += 1
            loc = f"{entry.file}:{entry.line}"
            if loc not in existing.also_seen_in:
                existing.also_seen_in.append(loc)

    ordered.sort(key=lambda e: (e.date or "0000-00-00", e.repo, e.line))
    return ordered, collapsed


def render_markdown(payload: dict) -> str:
    s = payload["summary"]
    repo_word = "repo" if s["repo_count"] == 1 else "repos"
    entry_word = "entry" if s["total_entries"] == 1 else "entries"
    lines = [
        f"# Papercut Scan ({s['total_entries']} {entry_word} across {s['repo_count']} {repo_word})",
        "",
        f"- Files scanned: {s['file_count']}",
        f"- Date range: {s['earliest_date'] or 'n/a'} → {s['latest_date'] or 'n/a'}",
    ]
    if s["duplicates_collapsed"]:
        lines.append(f"- Worktree duplicates collapsed: {s['duplicates_collapsed']}")
    lines.append("")
    lines.append("## By repo")
    for repo, count in sorted(s["by_repo"].items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"- **{repo}**: {count}")
    lines.append("")
    lines.append("## Entries")
    for e in payload["entries"]:
        wt = f" (worktree: {e['dir']})" if e["is_worktree"] else ""
        date = e["date"] or "undated"
        body = DATE_PREFIX_RE.sub(r"\2", e["raw"], count=1) if e["date"] else e["raw"]
        lines.append(f"- `[{e['id']}]` **{date}** `{e['repo']}`{wt} — {body}")
    return "\n".join(lines) + "\n"


def render_summary(payload: dict) -> str:
    s = payload["summary"]
    lines = [
        f"Entries: {s['total_entries']} | Repos: {s['repo_count']} | Files: {s['file_count']} | Range: {s['earliest_date'] or 'n/a'}..{s['latest_date'] or 'n/a'}"
    ]
    for repo, count in sorted(s["by_repo"].items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"  {count:3d}  {repo}")
    return "\n".join(lines) + "\n"


def build_report(
    targets: list[Path],
    *,
    max_depth: int = 3,
    since: str | None = None,
    repo_filter: str | None = None,
) -> dict:
    files = discover_files(targets, max_depth=max_depth)
    file_records = []
    all_entries: list[PapercutEntry] = []

    for path in files:
        meta = inspect_repo(path)
        if repo_filter and meta.repo != repo_filter and meta.dir_name != repo_filter:
            continue
        parsed = parse_file(path, meta)
        if since:
            parsed = [e for e in parsed if e.date and e.date >= since]
        file_records.append(
            {
                "file": str(path),
                "repo": meta.repo,
                "dir": meta.dir_name,
                "is_worktree": meta.is_worktree,
                "remote": meta.remote,
                "entries": len(parsed),
            }
        )
        all_entries.extend(parsed)

    entries, collapsed = deduplicate_entries(all_entries)
    by_repo: dict[str, int] = {}
    dates: list[str] = []
    for entry in entries:
        by_repo[entry.repo] = by_repo.get(entry.repo, 0) + 1
        if entry.date:
            dates.append(entry.date)

    return {
        "scanned_roots": [str(t.expanduser().resolve()) for t in targets],
        "filters": {"since": since, "repo": repo_filter, "max_depth": max_depth},
        "summary": {
            "total_entries": len(entries),
            "repo_count": len(by_repo),
            "file_count": len(file_records),
            "duplicates_collapsed": collapsed,
            "earliest_date": min(dates) if dates else None,
            "latest_date": max(dates) if dates else None,
            "by_repo": by_repo,
        },
        "files": file_records,
        "entries": [asdict(e) for e in entries],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Scan directories or files for PAPERCUTS.md ledgers."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        default=["."],
        help="Directories or PAPERCUTS.md files to scan (default: current directory).",
    )
    parser.add_argument(
        "--since",
        help="Only include entries on or after YYYY-MM-DD.",
    )
    parser.add_argument(
        "--repo",
        help="Only include entries matching this repo or directory name.",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=3,
        help="Maximum directory depth to descend when searching (default: 3).",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown", "summary"),
        default="json",
        help="Output format (default: json).",
    )
    args = parser.parse_args(argv)

    if args.since and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.since):
        print(f"error: --since must be YYYY-MM-DD, got {args.since!r}", file=sys.stderr)
        return 2

    payload = build_report(
        [Path(p) for p in args.paths],
        max_depth=args.max_depth,
        since=args.since,
        repo_filter=args.repo,
    )

    if args.format == "json":
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    elif args.format == "markdown":
        sys.stdout.write(render_markdown(payload))
    else:
        sys.stdout.write(render_summary(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
