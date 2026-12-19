#!/usr/bin/env python3
"""Read-only search for a term across Hermes sessions and artifact files.

Usage: scan_local.py TERM [--root DIR ...] [--max N]

Searches every profile state.db (messages.content/tool_calls/reasoning) and
walks .md/.txt/.json/.csv/.html/.py files plus .docx and .zip archives under
the given roots (default: ~/.hermes and the current directory). Prints hits as
`locator: snippet`. Never writes anything.
"""
import argparse
import glob
import os
import re
import sqlite3
import sys
import zipfile

TEXT_EXT = {'.md', '.txt', '.json', '.csv', '.html', '.htm', '.py',
            '.yaml', '.yml', '.log', '.ini', '.cfg'}
SKIP_DIRS = {'.git', 'node_modules', '.venv', 'venv', 'target', 'dist',
             'build', '__pycache__'}


def db_paths():
    home = os.path.expanduser('~/.hermes')
    cands = [os.path.join(home, 'state.db')]
    cands += glob.glob(os.path.join(home, 'profiles', '*', 'state.db'))
    return [p for p in cands if os.path.exists(p)]


def scan_db(path, rx, limit):
    hits = 0
    con = sqlite3.connect('file:' + path + '?mode=ro', uri=True)
    cols = {r[1] for r in con.execute('PRAGMA table_info(messages)')}
    fields = [c for c in ('content', 'tool_calls', 'reasoning') if c in cols]
    if not fields:
        return 0
    sql = 'SELECT id, session_id, role, timestamp, ' + ', '.join(fields) + \
          ' FROM messages'
    for row in con.execute(sql):
        blob = ' '.join(str(x) for x in row[4:] if x)
        if rx.search(blob):
            m = rx.search(blob)
            print(f'{path}#msg{row[0]} {row[1]} {row[2]} {row[3]}: '
                  f'{blob[max(0, m.start() - 120):m.start() + 220]!r}')
            hits += 1
            if hits >= limit:
                break
    return hits


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read('word/document.xml').decode('utf-8', 'ignore')
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', xml))


def scan_zip(path, rx, root, limit):
    hits = 0
    try:
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                if not name.lower().endswith(tuple(TEXT_EXT)):
                    continue
                text = z.read(name).decode('utf-8', 'ignore')
                for i, line in enumerate(text.splitlines(), 1):
                    if rx.search(line):
                        print(f'{path}!{name}:{i}: {line.strip()[:300]}')
                        hits += 1
                        if hits >= limit:
                            return hits
    except zipfile.BadZipFile:
        return 0
    return hits


def scan_roots(roots, rx, limit):
    hits = 0
    for root in roots:
        root = os.path.expanduser(root)
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d not in SKIP_DIRS]
            for f in fn:
                p = os.path.join(dp, f)
                low = f.lower()
                if rx.search(f):
                    print(f'{p}: (filename match)')
                    hits += 1
                if low.endswith('.docx'):
                    try:
                        text = docx_text(p)
                    except Exception:
                        continue
                    if rx.search(text):
                        m = rx.search(text)
                        print(f'{p}: {text[max(0, m.start() - 120):m.start() + 220]!r}')
                        hits += 1
                elif low.endswith('.zip'):
                    hits += scan_zip(p, rx, root, limit - hits)
                elif low.endswith(tuple(TEXT_EXT)):
                    try:
                        text = open(p, encoding='utf-8', errors='ignore').read()
                    except OSError:
                        continue
                    for i, line in enumerate(text.splitlines(), 1):
                        if rx.search(line):
                            print(f'{p}:{i}: {line.strip()[:300]}')
                            hits += 1
                            if hits >= limit:
                                return hits
                if hits >= limit:
                    return hits
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('term')
    ap.add_argument('--root', action='append', default=[])
    ap.add_argument('--max', type=int, default=200)
    ap.add_argument('--no-db', action='store_true')
    args = ap.parse_args()

    rx = re.compile(args.term, re.I)
    total = 0
    if not args.no_db:
        for p in db_paths():
            n = scan_db(p, rx, args.max - total)
            print(f'-- {p}: {n} hit(s)')
            total += n
            if total >= args.max:
                break

    roots = args.root or [os.path.expanduser('~/.hermes'), os.getcwd()]
    total += scan_roots(roots, rx, args.max - total)
    print(f'== total: {total} hit(s)', file=sys.stderr)


if __name__ == '__main__':
    main()
