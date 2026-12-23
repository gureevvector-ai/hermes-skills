#!/usr/bin/env python3
"""Agent-ensemble board: append-only coordination log, one JSONL per month.

Usage:
  board.py post TASK STATUS TEXT... --role R [--evidence EV]
  board.py list [-n N] [--task T] [--status S] [--role R]
  board.py task TASK
  board.py find WORD
  board.py stats

Rules enforced here: status done|verified requires --evidence.
Board file: $HERMES_BOARD_DIR or ~/.hermes/board/board-YYYY-MM.jsonl (UTC).
"""
import argparse
import json
import os
import socket
import sys
from datetime import datetime, timezone
from pathlib import Path

STATUSES = {
    "plan", "started", "note", "need", "blocked", "done", "verified",
    "rejected", "checked",
}
EVIDENCE_REQUIRED = {"done", "verified"}
ROLES = {"coordinator", "worker", "verifier", "checker"}


def board_dir() -> Path:
    return Path(os.environ.get("HERMES_BOARD_DIR") or (Path.home() / ".hermes" / "board"))


def board_file(when: datetime) -> Path:
    return board_dir() / f"board-{when.strftime('%Y-%m')}.jsonl"


def host_tag() -> str:
    try:
        return socket.gethostname().split(".")[0]
    except Exception:
        return "?"


def append(rec: dict) -> Path:
    p = board_file(datetime.now(timezone.utc))
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return p


def iter_records(task=None, status=None, role=None):
    d = board_dir()
    if not d.is_dir():
        return
    files = sorted(d.glob("board-*.jsonl"))
    for p in files:
        with p.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                if task and r.get("task") != task:
                    continue
                if status and r.get("status") != status:
                    continue
                if role and r.get("role") != role:
                    continue
                yield r


def fmt(r: dict) -> str:
    ts = str(r.get("ts", ""))[:16].replace("T", " ") + "Z"
    ev = r.get("evidence") or ""
    tail = f" | ev: {ev}" if ev else ""
    return f"{ts} {r.get('host','?')}:{r.get('actor','?')} {r.get('task','?')} [{r.get('role','?')}] {r.get('status','?')}: {r.get('text','')}{tail}"


def cmd_post(a) -> int:
    status = a.status.lower()
    if status not in STATUSES:
        print(f"board: unknown status '{a.status}' (allowed: {', '.join(sorted(STATUSES))})", file=sys.stderr)
        return 2
    role = a.role.lower()
    if role not in ROLES:
        print(f"board: unknown role '{a.role}' (allowed: {', '.join(sorted(ROLES))})", file=sys.stderr)
        return 2
    evidence = (a.evidence or "").strip()
    if status in EVIDENCE_REQUIRED and not evidence:
        print(f"board: status '{status}' requires --evidence (path, url, exit code, id). "
              "No handle -> post 'need' or 'note' instead.", file=sys.stderr)
        return 2
    text = " ".join(a.text).strip()
    if not text:
        print("board: empty text", file=sys.stderr)
        return 2
    if len(text) > 400:
        print("board: text is a status line, not a transcript (max 400 chars)", file=sys.stderr)
        return 2
    now = datetime.now(timezone.utc)
    rec = {
        "ts": now.isoformat(timespec="seconds"),
        "task": a.task,
        "role": role,
        "status": status,
        "text": text,
        "evidence": evidence,
        "host": host_tag(),
        "actor": os.environ.get("HERMES_PROFILE", "default"),
    }
    p = append(rec)
    print(fmt(rec))
    print(f"(appended to {p})", file=sys.stderr)
    return 0


def cmd_list(a) -> int:
    recs = list(iter_records(task=a.task, status=a.status, role=a.role))
    if a.n:
        recs = recs[-a.n:]
    for r in recs:
        print(fmt(r))
    if not recs:
        print("(board: no matching records)", file=sys.stderr)
    return 0


def cmd_task(a) -> int:
    recs = list(iter_records(task=a.task))
    for r in recs:
        print(fmt(r))
    if not recs:
        print(f"(board: task '{a.task}' not found)", file=sys.stderr)
        return 1
    return 0


def cmd_find(a) -> int:
    q = a.word.lower()
    n = 0
    for r in iter_records():
        blob = " ".join(str(r.get(k, "")) for k in ("task", "text", "evidence", "role", "status")).lower()
        if q in blob:
            print(fmt(r))
            n += 1
    if not n:
        print(f"(board: nothing matches '{a.word}')", file=sys.stderr)
        return 1
    return 0


def cmd_stats(a) -> int:
    recs = list(iter_records())
    if not recs:
        print("(board is empty)", file=sys.stderr)
        return 0
    by_status, by_role, tasks = {}, {}, set()
    for r in recs:
        by_status[r.get("status", "?")] = by_status.get(r.get("status", "?"), 0) + 1
        by_role[r.get("role", "?")] = by_role.get(r.get("role", "?"), 0) + 1
        tasks.add(r.get("task"))
    print(f"records: {len(recs)}  tasks: {len(tasks)}  files: {[p.name for p in sorted(board_dir().glob('board-*.jsonl'))]}")
    print("status:", ", ".join(f"{k}={v}" for k, v in sorted(by_status.items())))
    print("role:  ", ", ".join(f"{k}={v}" for k, v in sorted(by_role.items())))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="board.py", description="agent-ensemble shared board")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("post", help="append a status line")
    p.add_argument("task")
    p.add_argument("status")
    p.add_argument("text", nargs="+")
    p.add_argument("--role", default="coordinator")
    p.add_argument("--evidence", default="")
    p.set_defaults(func=cmd_post)

    p = sub.add_parser("list", help="recent records")
    p.add_argument("-n", type=int, default=20)
    p.add_argument("--task")
    p.add_argument("--status")
    p.add_argument("--role")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("task", help="all records of one task")
    p.add_argument("task")
    p.set_defaults(func=cmd_task)

    p = sub.add_parser("find", help="substring search")
    p.add_argument("word")
    p.set_defaults(func=cmd_find)

    p = sub.add_parser("stats", help="counts")
    p.set_defaults(func=cmd_stats)

    a = ap.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
