#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""duty_collect.py — сбор аномалий cron для цифрового дежурного.

usage: duty_collect.py [--hermes-home DIR] [--json]

Читает <HERMES_HOME>/cron/jobs.json и <HERMES_HOME>/cron/executions.db
(executions.db — только на чтение). Вывод детерминированный: без времени
«сейчас» и относительных дат, чтобы cron-режим monitor будил агента только
при изменении состояния.

Строки (при --json — {"anomalies": [...], "count": N}):
  OK
  job:<имя>|status=<last_status>|streak=<n>|kind=<вид>|key=<job_id>|error=<…>
  incident:<имя джобы>|<state>|<failure_type>|since=<first_seen_at>|key=<job_id>|error=<…>

exit 0 всегда: это сборщик, аномалии — не его ошибка.
"""
import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path


def norm(s, n=160):
    s = str(s).replace("\r", " ").replace("\n", " ").replace("|", "/")
    s = " ".join(s.split())
    return s[:n] if len(s) > n else s


def load_jobs(home: Path):
    p = home / "cron" / "jobs.json"
    if not p.is_file():
        return []
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(d, dict):
        return d.get("jobs", []) or []
    return d if isinstance(d, list) else []


def job_anomalies(jobs):
    out = []
    for j in jobs:
        if not j.get("enabled", True):
            continue
        name = str(j.get("name") or j.get("id") or "?")
        jid = str(j.get("id") or "?")
        st = j.get("last_status")
        kind = None
        if st and str(st) not in ("ok",):
            kind = "status"
        else:
            for field, k in (("last_error", "error"), ("last_fire_error", "fire"),
                             ("last_delivery_error", "delivery")):
                if j.get(field):
                    kind = k
                    break
            if kind is None and int(j.get("failure_streak") or 0) > 0:
                kind = "streak"
        if kind is None:
            continue
        err = ""
        for field in ("last_error", "last_fire_error", "last_delivery_error", "last_failure"):
            if j.get(field):
                err = norm(j.get(field), 160)
                break
        out.append("job:%s|status=%s|streak=%s|kind=%s|key=%s|error=%s" % (
            norm(name, 80), norm(st or "", 24), int(j.get("failure_streak") or 0),
            kind, jid, err))
    return out


def incident_anomalies(home: Path, jobs):
    db = home / "cron" / "executions.db"
    if not db.is_file():
        return []
    names = {str(j.get("id")): str(j.get("name") or j.get("id")) for j in jobs}
    out = []
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db.as_posix(), uri=True, timeout=2)
    except sqlite3.Error:
        return []
    try:
        rows = con.execute(
            "SELECT job_id, state, failure_type, first_seen_at, closed_at, error "
            "FROM cron_incidents").fetchall()
        for job_id, state, ftype, first_seen, closed_at, error in rows:
            if closed_at or str(state).lower() == "closed":
                continue
            out.append("incident:%s|%s|%s|since=%s|key=%s|error=%s" % (
                norm(names.get(str(job_id), job_id), 80), norm(state, 40),
                norm(ftype or "", 40), norm(first_seen or "", 40),
                job_id, norm(error or "", 160)))
    except sqlite3.Error:
        pass
    finally:
        con.close()
    return out


def collect(home: Path):
    jobs = load_jobs(home)
    lines = sorted(set(job_anomalies(jobs) + incident_anomalies(home, jobs)))
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hermes-home", default=os.environ.get("HERMES_HOME") or str(Path.home() / ".hermes"))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    lines = collect(Path(a.hermes_home).expanduser())
    if a.json:
        print(json.dumps({"count": len(lines), "anomalies": lines}, ensure_ascii=False, indent=1))
    elif lines:
        print("\n".join(lines))
    else:
        print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
