#!/usr/bin/env python3
"""Unit tests for scan.py."""

from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

import scan


class ParseEntryTests(unittest.TestCase):
    def test_standard_entry_with_arrow_and_takeaway(self) -> None:
        date, ctx, symptom, takeaway = scan.split_entry_text(
            "**2026-10-30** — Grepping with an unquoted `--include=*` → zsh aborted with 'no matches found'. _Quote globs passed to grep._"
        )
        self.assertEqual(date, "2026-10-30")
        self.assertEqual(ctx, "Grepping with an unquoted `--include=*`")
        self.assertEqual(symptom, "zsh aborted with 'no matches found'.")
        self.assertEqual(takeaway, "Quote globs passed to grep.")

    def test_entry_without_arrow_preserves_snake_case(self) -> None:
        date, ctx, symptom, takeaway = scan.split_entry_text(
            "**2026-08-08** — `make install` fails with `node_modules` missing. _Run `npm ci` first._"
        )
        self.assertEqual(date, "2026-08-08")
        self.assertEqual(ctx, "`make install` fails with `node_modules` missing.")
        self.assertIsNone(symptom)
        self.assertEqual(takeaway, "Run `npm ci` first.")

    def test_entry_without_takeaway_does_not_misparse_snake_case(self) -> None:
        date, ctx, symptom, takeaway = scan.split_entry_text(
            "**2026-11-21** — Focusing a session via `foo_bar` and `baz_qux` → needs `-C <client>`."
        )
        self.assertEqual(date, "2026-11-21")
        self.assertEqual(ctx, "Focusing a session via `foo_bar` and `baz_qux`")
        self.assertEqual(symptom, "needs `-C <client>`.")
        self.assertIsNone(takeaway)

    def test_backticked_leading_underscore_does_not_swallow_entry(self) -> None:
        date, ctx, symptom, takeaway = scan.split_entry_text(
            '**2026-07-26** — Second stale-`.next` failure: `ENOENT ... _ssgManifest.js` and `rm -rf .next` fixed it. _Recurring, not a one-off._'
        )
        self.assertEqual(date, "2026-07-26")
        self.assertIn("_ssgManifest.js", ctx)
        self.assertIsNone(symptom)
        self.assertEqual(takeaway, "Recurring, not a one-off.")

    def test_multiline_continuation_and_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = root / "repo-a"
            a.mkdir()
            (a / "PAPERCUTS.md").write_text(
                "# Papercuts\n\n"
                "- **2026-10-01** — First issue → broke.\n"
                "  _Second line takeaway._\n"
                "- **2026-10-05** — Second issue → also broke. _Fix it._\n",
                encoding="utf-8",
            )
            report = scan.build_report([root])
            self.assertEqual(report["summary"]["total_entries"], 2)
            first = report["entries"][0]
            self.assertEqual(first["date"], "2026-10-01")
            self.assertEqual(first["takeaway"], "Second line takeaway.")

            filtered = scan.build_report([root], since="2026-10-03")
            self.assertEqual(filtered["summary"]["total_entries"], 1)
            self.assertEqual(filtered["entries"][0]["date"], "2026-10-05")

    def test_worktree_detection_and_duplicate_collapse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            main_repo = root / "demo"
            wt_repo = root / "demo-wt"
            main_repo.mkdir()
            subprocess.run(["git", "init", "-q", str(main_repo)], check=True)
            subprocess.run(
                ["git", "-C", str(main_repo), "config", "user.email", "t@example.com"],
                check=True,
            )
            subprocess.run(
                ["git", "-C", str(main_repo), "config", "user.name", "Test"],
                check=True,
            )
            shared_line = "- **2026-11-01** — Shared trap → failed. _Avoid it._\n"
            (main_repo / "README.md").write_text("# demo\n", encoding="utf-8")
            (main_repo / "PAPERCUTS.md").write_text(
                "# Papercuts\n\n" + shared_line, encoding="utf-8"
            )
            subprocess.run(["git", "-C", str(main_repo), "add", "README.md"], check=True)
            subprocess.run(
                ["git", "-C", str(main_repo), "commit", "-qm", "init"], check=True
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(main_repo),
                    "worktree",
                    "add",
                    "-q",
                    "-b",
                    "feat",
                    str(wt_repo),
                ],
                check=True,
            )
            (wt_repo / "PAPERCUTS.md").write_text(
                "# Papercuts\n\n"
                + shared_line
                + "- **2026-11-02** — Worktree-only trap → failed. _Use cp -Rc._\n",
                encoding="utf-8",
            )

            report = scan.build_report([root])
            self.assertEqual(report["summary"]["repo_count"], 1)
            self.assertEqual(report["summary"]["total_entries"], 2)
            self.assertEqual(report["summary"]["duplicates_collapsed"], 1)
            by_date = {e["date"]: e for e in report["entries"]}
            self.assertFalse(by_date["2026-11-01"]["is_worktree"])
            self.assertEqual(len(by_date["2026-11-01"]["also_seen_in"]), 1)
            self.assertTrue(by_date["2026-11-02"]["is_worktree"])
            self.assertEqual(by_date["2026-11-02"]["repo"], "demo")


if __name__ == "__main__":
    unittest.main()
