#!/usr/bin/env python3
"""Weekly update check for github.com/petergpt/cpp-3d-styles + rebuild of the KB.

Exit codes: 0 ok. Prints nothing when there are no changes (watchdog pattern for
a no_agent cron job), unless --verbose is passed. On changes: pulls, rebuilds
graph.json/graph.sqlite/ontology.md and prints a short Telegram-friendly report.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

KB = Path(os.environ.get("CPP3D_KB", str(Path.home() / "cpp3d-kb")))
SCRIPTS = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CPP3D_HOME", Path.home() / "cpp3d")).resolve()
STATE = KB / "state.json"
UPDATES = KB / "updates"


def sh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=REPO, capture_output=True, text=True)


def counts_from_db() -> dict:
    import sqlite3
    c = sqlite3.connect(KB / "graph.sqlite")
    by_type = dict(c.execute("SELECT type, COUNT(*) FROM nodes GROUP BY type").fetchall())
    out = {
        "styles": by_type.get("style", 0), "units": by_type.get("source_unit", 0),
        "films": by_type.get("film", 0), "shots": by_type.get("shot", 0),
        "second_takes": by_type.get("second_take", 0), "tags": by_type.get("tag", 0),
        "nodes": sum(by_type.values()),
        "edges": c.execute("SELECT COUNT(*) FROM edges").fetchone()[0],
        "symbols": c.execute("SELECT COUNT(*) FROM symbols").fetchone()[0],
    }
    c.close()
    return out


def main() -> int:
    verbose = "--verbose" in sys.argv
    old = json.loads(STATE.read_text()) if STATE.exists() else {}
    old_commit = old.get("commit", "")
    old_counts = {k: v for k, v in old.get("counts", {}).items()}

    fetch = sh("git", "fetch", "--quiet", "origin")
    if fetch.returncode != 0:
        print(f"cpp-3d-styles: git fetch не удался — {fetch.stderr.strip()[:200]}", file=sys.stderr)
        return 1
    local = sh("git", "rev-parse", "HEAD").stdout.strip()
    remote = sh("git", "rev-parse", "origin/main").stdout.strip()

    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    if local == remote:
        old["last_checked"] = stamp
        STATE.write_text(json.dumps(old, ensure_ascii=False, indent=1))
        if verbose:
            print(f"cpp-3d-styles: изменений нет (commit {local[:10]}, проверено {stamp})")
        return 0

    # changes: fast-forward main, then rebuild
    branch = sh("git", "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != "main":
        sh("git", "checkout", "-q", "main")
    pull = sh("git", "merge", "--ff-only", "origin/main")
    if pull.returncode != 0:
        print(f"cpp-3d-styles: git merge --ff-only origin/main не удался — {(pull.stderr or pull.stdout).strip()[:300]}", file=sys.stderr)
        return 1
    before_ids = set()
    if (KB / "graph.sqlite").exists():
        import sqlite3
        c = sqlite3.connect(KB / "graph.sqlite")
        before_ids = {r[0] for r in c.execute("SELECT id FROM nodes")}
        c.close()

    log = sh("git", "log", "--oneline", "--no-decorate", f"{old_commit}..HEAD").stdout.strip().splitlines() if old_commit else []
    stat = sh("git", "diff", "--shortstat", f"{old_commit}..HEAD").stdout.strip() if old_commit else ""

    build = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "build.py")], capture_output=True, text=True)
    if build.returncode != 0:
        print(f"cpp-3d-styles: обновление подтянуто, но build.py упал:\n{build.stderr[-800:]}", file=sys.stderr)
        return 1
    new_counts = counts_from_db()

    import sqlite3
    c = sqlite3.connect(KB / "graph.sqlite")
    after_ids = {r[0] for r in c.execute("SELECT id FROM nodes")}
    new_styles = sorted(int(r[0].split(":")[1]) for r in ({"id": x} for x in after_ids - before_ids) if r["id"].startswith("style:"))
    new_films = sorted(x for x in after_ids - before_ids if x.startswith("film:"))
    new_shots = sorted(x for x in after_ids - before_ids if x.startswith("shot:"))
    c.close()

    old_state = {k: old.get("counts", {}).get(k, 0) for k in ("styles", "units", "films", "shots", "second_takes", "symbols", "nodes", "edges")}
    new_state = {k: new_counts.get(k, 0) for k in old_state}
    deltas = {k: new_state[k] - old_state[k] for k in old_state if new_state[k] != old_state[k]}

    lines = []
    lines.append(f"**cpp-3d-styles: обновление** ({stamp})")
    lines.append(f"commit {old_commit[:10]} → {remote[:10]}")
    if stat:
        lines.append(f"git: {stat}")
    if log:
        lines.append("Новые коммиты:")
        lines.extend(f"• {l[:160]}" for l in log[:12])
        if len(log) > 12:
            lines.append(f"• … ещё {len(log) - 12}")
    if deltas:
        lines.append("Изменения индекса: " + ", ".join(f"{k} {old_state[k]}→{new_state[k]}" for k in deltas))
    else:
        lines.append("Индекс пересобран, число узлов не изменилось.")
    if new_styles:
        lines.append("Новые стили: " + ", ".join(f"#{n}" for n in new_styles[:40]) + (" …" if len(new_styles) > 40 else ""))
    if new_films:
        lines.append("Новые фильмы: " + ", ".join(new_films[:10]))
    if new_shots:
        lines.append(f"Новых шотов: {len(new_shots)}")
    lines.append(f"KB: {KB} (graph.sqlite, graph.json, ontology.md пересобраны)")
    report = "\n".join(lines)

    UPDATES.mkdir(exist_ok=True)
    (UPDATES / f"{time.strftime('%Y-%m-%d')}.md").write_text(report + "\n", encoding="utf-8")
    (UPDATES / "latest.md").write_text(report + "\n", encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
