#!/usr/bin/env python3
"""Query the cpp-3d-styles ontology graph (graph.sqlite, built by build.py).

Commands:
  find QUERY...           FTS over styles, shots, second takes, docs, tags
  show KEY                card for a style number / code (126c) / node id, with entry points and neighbours
  facet KIND              list values of a facet (family|mood|scale|camera|light|movement|colour|collection|tradition)
  facet KIND --value V    styles with that facet value
  near N                  visually_near neighbours + shared facets/tags
  path A B                shortest path between two nodes
  films                   list the 16 films and their shot counts
  film KEY                shots of one film (key: ns-01..ns-21, sora, twelve-steps, parkour, or 'night-shift')
  shot FILM SHOT          one shot, its source dir and code files
  symbol NAME             C++ function/class definitions with file:line
  stats                   counts
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

KB = Path(os.environ.get("CPP3D_KB", str(Path.home() / "cpp3d-kb")))
SCRIPTS = Path(__file__).resolve().parent
DB = KB / "graph.sqlite"
STATE = KB / "state.json"


def con():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def props(row):
    try:
        return json.loads(row["props"] or "{}")
    except Exception:
        return {}


def resolve(c, key: str):
    key = str(key).strip().lstrip("#")
    if key.startswith(("style:", "unit:", "film:", "shot:", "second:", "facet:", "tag:", "doc:", "series:", "example:")):
        return key
    if re.fullmatch(r"\d+", key):
        return f"style:{key}"
    if re.fullmatch(r"\d{2,3}[a-d]", key, re.I):
        r = c.execute("SELECT id FROM nodes WHERE type='style' AND json_extract(props,'$.code')=?", (key.lower(),)).fetchone()
        return r["id"] if r else None
    r = c.execute("SELECT id FROM nodes WHERE type='style' AND lower(label) LIKE ? LIMIT 1", (f"%{key.lower()}%",)).fetchone()
    return r["id"] if r else None


def node(c, nid):
    r = c.execute("SELECT * FROM nodes WHERE id=?", (nid,)).fetchone()
    if not r:
        return None
    p = props(r)
    p["_path"] = r["path"]
    return {"id": r["id"], "type": r["type"], "label": r["label"], "props": p}


def fmt_node(n):
    p = n["props"]
    out = [f"{n['id']}  [{n['type']}]  {n['label']}"]
    if p.get("_path"):
        out.append(f"  path: {p['_path']}")
    return out


RU_EN = {
    "дождь": "rain", "дожди": "rain", "мокрый": "wet", "мокрые": "wet", "улица": "street", "улицы": "street",
    "ночь": "night", "ночной": "night", "неон": "neon", "отражение": "reflection", "отражения": "reflection",
    "вода": "water", "воду": "water", "стекло": "glass", "свет": "light", "солнце": "sun", "луна": "moon",
    "лес": "forest", "море": "sea", "океан": "sea", "город": "city", "поезд": "train", "трамвай": "tram",
    "снег": "snow", "огонь": "fire", "дым": "smoke", "туман": "fog", "тень": "shadow", "тени": "shadow",
    "бумага": "paper", "дерево": "wood", "металл": "metal", "латунь": "brass", "золото": "gold",
    "кисть": "painting", "картина": "painting", "живопись": "painting", "скульптура": "sculpture",
    "керамика": "ceramic", "ткань": "fabric", "шёлк": "silk", "шерсть": "wool", "механизм": "mechanism",
    "машина": "machine", "робот": "robot", "автомат": "automata", "кукла": "puppet", "марионетка": "marionette",
    "танцор": "dancer", "танец": "dance", "полёт": "flight", "птица": "bird", "рыба": "fish", "кит": "whale",
    "кот": "cat", "собака": "dog", "лошадь": "horse", "слон": "elephant", "цветы": "flowers", "сад": "garden",
    "под водой": "underwater", "подводный": "underwater", "космос": "space", "звёзды": "stars", "облака": "clouds",
    "закат": "sunset", "рассвет": "dawn", "зима": "winter", "осень": "autumn", "лето": "summer", "весна": "spring",
    "еда": "food", "хлеб": "bread", "кофе": "coffee", "чай": "tea", "книга": "book", "бумажный": "paper",
    "печать": "print", "гравюра": "print", "чернила": "ink", "акварель": "painting", "архитектура": "architecture",
    "здание": "architecture", "интерьер": "interior", "комната": "room", "мост": "bridge", "порт": "harbour",
    "поезд_": "train", "макро": "macro", "микро": "microscopic",
}


def cmd_find(c, a):
    q = " ".join(a.query)
    toks = re.findall(r"[\w#]+", q, re.UNICODE)
    norm = []
    for t in toks:
        tl = t.lower()
        norm.append(RU_EN.get(tl, tl))
    # split translated multiword values and keep ascii words >=2 chars
    words = []
    for n in norm:
        words.extend(w for w in re.findall(r"[a-z0-9]+", n.lower()) if len(w) > 1 or w.isdigit())
    if not words:
        return
    types = set(a.type.split(",")) if a.type else None
    rows = []
    for op in ("AND", "OR"):
        ftq = f" {op} ".join(f'"{w}"*' for w in words)
        try:
            rows = c.execute(
                "SELECT n.id, n.type, n.label, bm25(nodes_fts) AS rank FROM nodes_fts JOIN nodes n ON n.id=nodes_fts.id "
                "WHERE nodes_fts MATCH ? ORDER BY rank LIMIT 120", (ftq,)).fetchall()
        except sqlite3.OperationalError:
            rows = []
        if rows:
            break
    shown = 0
    for r in rows:
        if types and r["type"] not in types:
            continue
        print(f"{r['type']:12s} {r['id']:22s} {r['label'][:110]}")
        shown += 1
        if shown >= a.limit:
            break
    if not shown:
        print("(нет совпадений)")


def cmd_show(c, a):
    nid = resolve(c, a.key)
    n = node(c, nid) if nid else None
    if not n:
        print("not found")
        return
    p = n["props"]
    print(f"== {n['id']} [{n['type']}]\n{n['label']}")
    print(f"path: {p.get('_path')}")
    if n["type"] == "style":
        for k in ("description", "action", "mechanism", "risk", "signature", "form", "surface",
                  "optics", "timing", "check", "bypass", "transfer", "source_hint"):
            if p.get(k):
                print(f"  {k}: {p[k]}")
        facets = " | ".join(f"{k}={p.get(k)}" for k in ("collection", "family", "mood", "scale", "camera", "light", "movement", "colour") if p.get(k))
        print("  facets:", facets)
        print("  tags:", ", ".join(p.get("tags", [])))
        print("  code: id=%s unit=%s take=%s frame=%s poster=%s" % (p.get("code"), p.get("unit"), p.get("take"), p.get("frame"), p.get("poster")))
        if p.get("classic"):
            print("  classic:", p.get("classic"))
        if p.get("entry"):
            print("  entry:", json.dumps(p["entry"], ensure_ascii=False))
        if p.get("has_control"):
            print("  control variant:", p.get("control_label"))
        # neighbours
        for rel in ("built_from", "has_second_take", "visually_near"):
            rows = c.execute("SELECT dst, props FROM edges WHERE src=? AND rel=? ORDER BY COALESCE(json_extract(props,'$.rank'),0)", (nid, rel)).fetchall()
            if rows:
                if rel == "visually_near":
                    items = []
                    for r in rows[:6]:
                        t = c.execute("SELECT label FROM nodes WHERE id=?", (r["dst"],)).fetchone()
                        items.append(t["label"] if t else r["dst"])
                    print(f"  {rel}: " + "; ".join(items))
                else:
                    print(f"  {rel}: " + ", ".join(f"{r['dst']}" for r in rows))
        # sibling styles sharing the same unit
        u = c.execute("SELECT dst FROM edges WHERE src=? AND rel='built_from'", (nid,)).fetchone()
        if u:
            sib = c.execute("SELECT e.src, n.label FROM edges e JOIN nodes n ON n.id=e.src WHERE e.dst=? AND e.rel='built_from' AND e.src<>?", (u["dst"], nid)).fetchall()
            if sib:
                print("  siblings_in_unit:", "; ".join(f"{s['src']} {s['label'][:60]}" for s in sib))
    else:
        for k, v in p.items():
            if k in ("_path", "text"):
                continue
            sv = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
            print(f"  {k}: {sv[:400]}")
        rows = c.execute("SELECT rel, dst FROM edges WHERE src=? AND rel IN ('has_shot','has_film','in_film','adapts','built_from')", (nid,)).fetchall()
        for r in rows[:30]:
            t = c.execute("SELECT label FROM nodes WHERE id=?", (r["dst"],)).fetchone()
            print(f"  {r['rel']}: {r['dst']} {t['label'] if t else ''}")
        # if the node points to a source directory, list its C++ files
        try:
            repo = Path(json.loads(STATE.read_text())["repo"])
            base = repo / (p.get("_path") or "")
            if base.is_dir():
                fs = sorted(x.name for x in base.iterdir() if x.is_file())
                if fs:
                    print("  files:", ", ".join(fs[:40]))
        except Exception:
            pass


def cmd_facet(c, a):
    kind = a.kind
    ntype = f"facet_{kind}"
    if a.value:
        fid = None
        for r in c.execute("SELECT id, label FROM nodes WHERE type=?", (ntype,)):
            if r["label"].lower().endswith(f": {a.value.lower()}") or r["id"].endswith("/" + a.value.lower()):
                fid = r["id"]
                break
        if not fid:
            print("значение не найдено; список: kb.py facet", kind)
            return
        rows = c.execute("SELECT e.src, n.label FROM edges e JOIN nodes n ON n.id=e.src WHERE e.dst=? AND n.type='style' ORDER BY e.src", (fid,)).fetchall()
        print(f"{fid}: {len(rows)} стилей")
        for r in rows:
            print(f"  {r['src']:12s} {r['label'][:100]}")
        return
    rows = c.execute("""
      SELECT f.label, COUNT(*) AS n FROM edges e JOIN nodes f ON f.id=e.dst
      WHERE abs(e.src) = 0 OR 1 GROUP BY 1""").fetchall() if False else None
    rows = c.execute(
        "SELECT f.label, f.id, COUNT(*) AS n FROM edges e JOIN nodes f ON f.id=e.dst WHERE f.type=? GROUP BY f.id ORDER BY n DESC", (ntype,)).fetchall()
    print(f"{kind} ({len(rows)} значений):")
    for r in rows:
        print(f"  {r['label']:45s} {r['n']:4d}  {r['id']}")


def cmd_near(c, a):
    nid = resolve(c, a.key)
    n = node(c, nid) if nid else None
    if not n or n["type"] != "style":
        print("нужен номер стиля")
        return
    p = n["props"]
    near = c.execute("SELECT dst, json_extract(props,'$.rank') AS rank FROM edges WHERE src=? AND rel='visually_near' ORDER BY rank", (nid,)).fetchall()
    print(f"#{a.key} {n['label']} — visual.near:")
    for r in near:
        t = c.execute("SELECT label FROM nodes WHERE id=?", (r["dst"],)).fetchone()
        print(f"  {r['rank']}. {r['dst']:12s} {t['label'][:90] if t else ''}")
    # technique neighbours: rank the library by shared facets + shared tags
    keys = ("family", "mood", "scale", "camera", "light", "movement", "colour")
    mine = {f"{k}/{p.get(k)}" for k in keys if p.get(k)}
    mytags = set(p.get("tags", []))
    scores = Counter()
    for r in c.execute("SELECT id, props FROM nodes WHERE type='style' AND id<>?", (nid,)):
        q = json.loads(r["props"])
        s = sum(1 for k in keys if q.get(k) and f"{k}/{q.get(k)}" in mine)
        s += 0.4 * len(mytags & set(q.get("tags", [])))
        if s >= 4:
            scores[(r["id"], q.get("name"))] = round(s, 1)
    print("  shared technique (facets + tags):")
    for (sid, name), sc in scores.most_common(10):
        print(f"   {sc:5.1f}  {sid:12s} {name}")


def cmd_path(c, a):
    s = resolve(c, a.a)
    t = resolve(c, a.b)
    if not s or not t:
        print("не найден узел:", a.a, a.b)
        return
    prev = {s: None}
    rels = {}
    dq = deque([s])
    while dq:
        u = dq.popleft()
        if u == t:
            break
        for r in c.execute("SELECT CASE WHEN src=? THEN dst ELSE src END AS v, rel FROM edges WHERE src=? OR dst=?", (u, u, u)):
            if r["v"] not in prev:
                prev[r["v"]] = u
                rels[r["v"]] = r["rel"]
                dq.append(r["v"])
    if t not in prev:
        print("путь не найден")
        return
    path = []
    u = t
    while u:
        path.append(u)
        u = prev[u]
    path.reverse()
    print(" → ".join(f"{n}" for n in path))
    for i in range(1, len(path)):
        print(f"   {path[i-1]} --[{rels[path[i]]}]--> {path[i]}")


def cmd_films(c, a):
    for r in c.execute("SELECT id, label, props FROM nodes WHERE type='film' ORDER BY id"):
        p = json.loads(r["props"])
        print(f"{r['id']:22s} shots={p.get('shots')} series={p.get('series')} — {r['label']}")


def cmd_film(c, a):
    key = a.key.strip().lower()
    if key in ("night-shift", "ns"):
        rows = c.execute("SELECT id, label FROM nodes WHERE type='film' AND json_extract(props,'$.series')='night-shift' ORDER BY id").fetchall()
        for r in rows:
            print(r["id"], r["label"])
        return
    fid = key if key.startswith("film:") else f"film:{key}"
    if not c.execute("SELECT 1 FROM nodes WHERE id=?", (fid,)).fetchone():
        cand = c.execute("SELECT id FROM nodes WHERE type='film' AND label LIKE ? LIMIT 1", (f"%{a.key}%",)).fetchone()
        if not cand:
            print("фильм не найден")
            return
        fid = cand["id"]
    rows = c.execute("SELECT e.dst, n.label FROM edges e JOIN nodes n ON n.id=e.dst WHERE e.src=? AND e.rel='has_shot'", (fid,)).fetchall()
    print(f"{fid}: {len(rows)} шотов")
    for r in rows:
        print(f"  {r['dst']:24s} {r['label'][:110]}")


def cmd_shot(c, a):
    film = a.film.strip().lower()
    key = a.shot
    cands = [f"shot:{film}:{key}"]
    if film.startswith("film:ns-"):
        cands.append(f"shot:ns-{film[8:]}:{key}")
    if film.isdigit():
        cands.append(f"shot:ns-{film:0>2}:{key}")
    if film in ("twelve", "twelve-steps", "twelve-steps-from-the-sea"):
        cands.append(f"shot:twelve:{key}")
    for nid in cands:
        n = node(c, nid)
        if n:
            cmd_show(c, argparse.Namespace(key=nid))
            return
    print("шот не найден; попробуйте kb.py film <key>")


def cmd_symbol(c, a):
    pat = a.name
    rows = c.execute("SELECT scope, file, line, name, kind FROM symbols WHERE short LIKE ? OR name LIKE ? ORDER BY scope, file, line",
                     (f"%{pat}%", f"%{pat}%")).fetchall()
    print(f"{len(rows)} определений (показано до {a.limit}):")
    for r in rows[: a.limit]:
        print(f"  {r['file']}:{r['line']}  {r['name']}  [{r['kind']}]")

    if len(rows) > a.limit:
        # summary by scope
        sc = Counter(r["scope"] for r in rows)
        print("  по scope:", ", ".join(f"{k}={v}" for k, v in sc.most_common(8)))


def cmd_stats(c, a):
    counts = Counter(r["type"] for r in c.execute("SELECT type FROM nodes"))
    print(json.dumps(json.loads(STATE.read_text())["counts"], ensure_ascii=False, indent=1))
    ec = dict(c.execute("SELECT rel, COUNT(*) FROM edges GROUP BY rel").fetchall())
    print("edges:", ec)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("find"); p.add_argument("query", nargs="+"); p.add_argument("--type"); p.add_argument("--limit", type=int, default=15); p.set_defaults(fn=cmd_find)
    p = sub.add_parser("show"); p.add_argument("key"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("facet"); p.add_argument("kind"); p.add_argument("--value"); p.set_defaults(fn=cmd_facet)
    p = sub.add_parser("near"); p.add_argument("key"); p.set_defaults(fn=cmd_near)
    p = sub.add_parser("path"); p.add_argument("a"); p.add_argument("b"); p.set_defaults(fn=cmd_path)
    p = sub.add_parser("films"); p.set_defaults(fn=cmd_films)
    p = sub.add_parser("film"); p.add_argument("key"); p.set_defaults(fn=cmd_film)
    p = sub.add_parser("shot"); p.add_argument("film"); p.add_argument("shot"); p.set_defaults(fn=cmd_shot)
    p = sub.add_parser("symbol"); p.add_argument("name"); p.add_argument("--limit", type=int, default=40); p.set_defaults(fn=cmd_symbol)
    p = sub.add_parser("stats"); p.set_defaults(fn=cmd_stats)
    a = ap.parse_args()
    c = con()
    a.fn(c, a)


if __name__ == "__main__":
    main()
