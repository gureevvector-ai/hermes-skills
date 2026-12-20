#!/usr/bin/env python3
"""Build the ontology graph + searchable index of github.com/petergpt/cpp-3d-styles.

Reads the repo clone at $CPP3D_HOME (default ~/cpp3d) and writes into this
folder: graph.json, graph.sqlite, ontology.md, state.json.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

KB = Path(os.environ.get("CPP3D_KB", str(Path.home() / "cpp3d-kb")))
SCRIPTS = Path(__file__).resolve().parent
REPO = Path(os.environ.get("CPP3D_HOME", Path.home() / "cpp3d")).resolve()
LIB = REPO / "skills/code-to-video-cpp/library"
RECIPES = LIB / "recipes"
SOURCE = LIB / "source"
SECOND = LIB / "second"

CODE_EXT = {".hpp", ".h", ".cpp", ".cc", ".cxx", ".inc", ".ipp", ".inl", ".tpp"}
KEYWORDS = {
    "if", "for", "while", "switch", "catch", "else", "return", "sizeof", "do",
    "try", "namespace", "struct", "class", "enum", "union", "template",
    "static_assert", "alignas", "decltype", "requires", "noexcept", "operator",
}
FUNC_RE = re.compile(
    r"^(?:template\s*<[^>]*>\s*)?"
    r"(?:[\w:<>,\s\*&~]+?\s+)?"
    r"((?:[A-Za-z_]\w*::)*[A-Za-z_]\w*|~[A-Za-z_]\w*)\s*\([^;{}()]*\)"
    r"\s*(?:const\s*)?(?:noexcept\s*)?(?:override\s*)?(?:final\s*)?\{",
    re.M,
)


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True).stdout.strip()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "x"


# --------------------------------------------------------------------------
# graph containers
# --------------------------------------------------------------------------
class Graph:
    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: list[dict] = []
        self._edge_seen: set[tuple[str, str, str]] = set()

    def node(self, nid: str, ntype: str, label: str, text: str = "", path: str = "", **props):
        if nid not in self.nodes:
            self.nodes[nid] = {
                "id": nid, "type": ntype, "label": label,
                "path": path, "text": text, "props": props,
            }
        else:  # merge props, keep first label/text
            self.nodes[nid]["props"].update(props)
            if text and not self.nodes[nid]["text"]:
                self.nodes[nid]["text"] = text
        return nid

    def edge(self, src: str, rel: str, dst: str, **props):
        key = (src, rel, dst)
        if key in self._edge_seen:
            return
        self._edge_seen.add(key)
        self.edges.append({"src": src, "rel": rel, "dst": dst, **({"props": props} if props else {})})


G = Graph()
SYMBOLS: list[tuple] = []  # (unit, file, line, name, kind)


def scan_code(unit: str, base: Path, rel_to_repo: bool = False):
    """Index function definitions / mains under base; return file stats."""
    files = []
    for root, dirs, fnames in os.walk(base):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("work", "out", "__pycache__")]
        for fn in sorted(fnames):
            p = Path(root) / fn
            if p.suffix.lower() not in CODE_EXT and fn not in ("build.sh", "run.sh", "README.md", "recipe.json"):
                continue
            rel = p.relative_to(base).as_posix()
            try:
                txt = p.read_text(errors="ignore")
            except OSError:
                continue
            loc = txt.count("\n") + 1
            files.append({"file": rel, "loc": loc, "bytes": p.stat().st_size})
            if p.suffix.lower() in CODE_EXT:
                for m in FUNC_RE.finditer(txt):
                    name = m.group(1)
                    short = name.split("::")[-1].lstrip("~")
                    if short in KEYWORDS or len(short) < 2:
                        continue
                    line = txt.count("\n", 0, m.start()) + 1
                    kind = "main" if short == "main" else "function"
                    SYMBOLS.append((unit, rel, line, name, kind))
    return files


# --------------------------------------------------------------------------
# 1. styles + source units
# --------------------------------------------------------------------------
def load_styles():
    style_nodes = {}
    for p in sorted(RECIPES.glob("*.json"), key=lambda x: int(x.stem)):
        d = json.loads(p.read_text())
        n = d["number"]
        rid = d["id"]
        is_ext = bool(d.get("extension"))
        unit = rid if is_ext else rid[:-1]
        take = rid[-1]
        rec = d["recipe"]
        nid = f"style:{n}"
        text = " ".join([
            d.get("style", ""), d.get("title", ""), d.get("description", ""),
            d.get("action", ""), d.get("mechanism", ""), d.get("risk", ""),
            d.get("transfer", ""), rec.get("signature", ""), rec.get("form", ""),
            rec.get("surface", ""), rec.get("optics", ""), rec.get("timing", ""),
            rec.get("check", ""), rec.get("bypass", ""), rec.get("source", ""),
            " ".join(rec.get("tags", [])),
        ])
        visual = d.get("visual", {})
        G.node(
            nid, "style", f"#{n} {d.get('style','')} — {d.get('title','')}", text,
            path=str(p.relative_to(REPO)),
            number=n, code=rid, take=take, unit=unit, extension=is_ext,
            name=d.get("style"), title=d.get("title"), description=d.get("description"),
            action=d.get("action"), mechanism=d.get("mechanism"), risk=d.get("risk"),
            signature=rec.get("signature"), form=rec.get("form"), surface=rec.get("surface"),
            optics=rec.get("optics"), timing=rec.get("timing"), check=rec.get("check"),
            bypass=rec.get("bypass"), transfer=d.get("transfer"), source_hint=rec.get("source"),
            frame=rec.get("frame"), poster=d.get("poster"),
            collection=d.get("collection"), family=rec.get("family"), mood=rec.get("mood"),
            scale=rec.get("scale"), camera=rec.get("camera"), light=rec.get("light"),
            movement=rec.get("movement"), colour=visual.get("colour"),
            tags=rec.get("tags", []), palette=visual.get("palette"),
            classic=(d.get("classic") or {}).get("tradition"),
            has_control=bool(d.get("control")), control_label=(d.get("variant") or {}).get("label"),
            has_second=bool(d.get("other")), second_title=(d.get("other") or {}).get("title"),
            entry=d.get("entry", {}), near=visual.get("near", []),
            still=f"skills/code-to-video-cpp/library/stills/{n}.webp",
        )
        style_nodes[n] = d
    return style_nodes


def build_facets(styles):
    kinds = {
        "collection": "collection", "family": "family", "mood": "mood", "scale": "scale",
        "camera": "camera", "light": "light", "movement": "movement", "colour": "colour",
        "tradition": "classic",
    }
    per_kind = defaultdict(Counter)
    for n, d in styles.items():
        rec = d["recipe"]
        vals = {
            "collection": d.get("collection"), "family": rec.get("family"), "mood": rec.get("mood"),
            "scale": rec.get("scale"), "camera": rec.get("camera"), "light": rec.get("light"),
            "movement": rec.get("movement"), "colour": (d.get("visual") or {}).get("colour"),
            "tradition": (d.get("classic") or {}).get("tradition"),
        }
        for k, v in vals.items():
            if not v:
                continue
            per_kind[k][v] += 1
            fid = f"facet:{k}/{slug(str(v))}"
            G.node(fid, f"facet_{k}", f"{k}: {v}", str(v), value=v, kind=k)
            rel = {"collection": "in_collection", "family": "has_family", "mood": "has_mood",
                   "scale": "has_scale", "camera": "has_camera", "light": "has_light",
                   "movement": "has_movement", "colour": "has_colour",
                   "tradition": "classic_tradition"}[k]
            G.edge(f"style:{n}", rel, fid)
        for t in rec.get("tags", []):
            tid = f"tag:{slug(t)}"
            G.node(tid, "tag", t, t, tag=t)
            G.edge(f"style:{n}", "has_tag", tid)
    return per_kind


def build_units(styles):
    """One unit node per library/source directory; link styles to units."""
    unit_styles = defaultdict(list)
    for n, d in styles.items():
        unit = d["id"] if d.get("extension") else d["id"][:-1]
        unit_styles[unit].append(n)
    stats = {}
    for unit in sorted(os.listdir(SOURCE)):
        base = SOURCE / unit
        if not base.is_dir():
            continue
        files = scan_code(f"library/source/{unit}", base)
        code_loc = sum(f["loc"] for f in files if Path(f["file"]).suffix.lower() in CODE_EXT)
        uid = f"unit:{unit}"
        desc = ", ".join(
            f"#{n} {styles[n].get('style')} ({styles[n]['id'][-1]})" if not styles[n].get("extension")
            else f"#{n} {styles[n].get('style')}"
            for n in sorted(unit_styles.get(unit, []))
        )
        G.node(uid, "source_unit", f"source/{unit}: {desc}", desc, path=str(base.relative_to(REPO)),
               unit=unit, styles=sorted(unit_styles.get(unit, [])), files=[f["file"] for f in files],
               loc=code_loc, file_count=len(files))
        for n in unit_styles.get(unit, []):
            G.edge(f"style:{n}", "built_from", uid)
        stats[unit] = {"loc": code_loc, "files": len(files)}
    return stats


def link_styles(styles):
    second_titles = {}
    for n, d in styles.items():
        # control variant
        variant = d.get("variant") or {}
        if d.get("control"):
            G.node(f"style:{n}", "style", f"#{n} {d.get('style')}", control=d["control"], control_label=variant.get("label"))
        # second take
        other = d.get("other")
        if other:
            sid = f"second:{n}"
            G.node(sid, "second_take", f"second take #{n}: {other.get('title','')}", (other.get("note") or "") + " " + " ".join(other.get("terms", [])),
                   path=f"skills/code-to-video-cpp/library/second/{n}",
                   style=n, title=other.get("title"), note=other.get("note"),
                   terms=other.get("terms", []), frames=other.get("frames"))
            G.edge(f"style:{n}", "has_second_take", sid)
            G.edge(sid, "adapts", f"style:{n}")
            for t in other.get("terms", []):
                tid = f"tag:{slug(t)}"
                G.node(tid, "tag", t, t, tag=t)
                G.edge(sid, "has_tag", tid)
            second_titles[n] = {"title": other.get("title"), "note": other.get("note")}
        # near neighbours (visual similarity)
        for rank, code in enumerate((d.get("visual") or {}).get("near", []), 1):
            # near entries are recipe codes like 64d -> find number via recipe lookup later
            G.edge(f"style:{n}", "visually_near", f"code:{code}", rank=rank)
    # resolve code:XX nodes to style:N
    code2num = {d["id"]: n for n, d in styles.items()}
    remap = {}
    for e in G.edges:
        if e["dst"].startswith("code:"):
            code = e["dst"][5:]
            n = code2num.get(code)
            if n is not None:
                e["dst"] = f"style:{n}"
    # drop any that are still unresolved, and self loops
    G.edges[:] = [e for e in G.edges if not e["dst"].startswith("code:") and e["src"] != e["dst"]]
    G._edge_seen = {(e["src"], e["rel"], e["dst"]) for e in G.edges}


# --------------------------------------------------------------------------
# 2. films and shots
# --------------------------------------------------------------------------
SHOT_FIELDS_NOTE = {
    "film01": "night-shift", "film02": "night-shift", "film03": "night-shift", "film04": "night-shift",
    "film06": "night-shift", "film08": "night-shift", "film10": "night-shift", "film11": "night-shift",
    "film12": "night-shift", "film15": "night-shift", "film16": "night-shift", "film19": "night-shift",
    "film21": "night-shift",
}


def parse_ns_shot_actions(readme: str) -> dict[str, dict]:
    """Parse the `## Shot list` markdown table: | `ID` | Start | Frames | Action | [source](source/) |"""
    out = {}
    for line in readme.splitlines():
        m = re.match(r"^\|\s*`([0-9A-Za-z]+)`\s*\|\s*([0-9:]+)\s*\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", line)
        if m:
            sid, start, frames, action, source = m.groups()
            sm = re.search(r"\(([^)]*)\)", source)
            out[sid] = {"action": action.strip(), "start": start, "frames": int(frames),
                        "source": sm.group(1).strip() if sm else source.strip()}
    return out


def build_films(styles):
    films_dir = REPO / "films"
    series_ids = {}

    def series(key, title):
        fid = f"series:{key}"
        G.node(fid, "series", title, title, key=key)
        series_ids[key] = fid
        return fid

    # ---- Night Shift ----
    ns = films_dir / "night-shift"
    s_ns = series("night-shift", "Night Shift — 13 short films, 291 shots")
    if ns.is_dir():
        for fm in sorted(p for p in ns.iterdir() if p.is_dir() and (p / "cut.json").is_file()):
            cut = json.loads((fm / "cut.json").read_text())
            readme = (fm / "README.md").read_text() if (fm / "README.md").is_file() else ""
            shots_readme = parse_ns_shot_actions(readme)
            fm_id = f"film:ns-{fm.name[-2:]}"
            nskey = f"ns-{fm.name[-2:]}"
            h1 = readme.splitlines()[0].lstrip("# ").strip() if readme else cut.get("title", fm.name)
            G.node(fm_id, "film", f"Night Shift {fm.name[-2:]} · {cut.get('title', h1)}", readme[:4000],
                   path=str(fm.relative_to(REPO)), series="night-shift", title=cut.get("title", h1),
                   size=cut.get("size"), fps=cut.get("fps", 24), shots=len(cut.get("shots", [])),
                   readme=str((fm / "README.md").relative_to(REPO)) if (fm / "README.md").is_file() else None)
            G.edge(fm_id, "in_series", s_ns)
            for s in cut.get("shots", []):
                sid = s["id"]
                extra = shots_readme.get(sid, {})
                node_id = f"shot:{nskey}:{sid}"
                text = " ".join(str(x) for x in [cut.get("title", h1), s.get("shot"), extra.get("action"),
                                                  s.get("unit"), f"night shift {fm.name[-2:]}"] if x)
                G.node(node_id, "shot", f"{fm.name[-2:]}·{sid} {s.get('shot','')} — {extra.get('action','')}", text,
                       path=str((fm / extra.get("source", s.get("unit", ""))).relative_to(REPO)) if extra.get("source") else str(fm.relative_to(REPO)),
                       film=cut.get("title", h1), film_dir=fm.name, shot_id=sid, unit=s.get("unit"),
                       shot_name=s.get("shot"), frames=s.get("frames"), start=s.get("start"),
                       grain_start=s.get("grain_start"), action=extra.get("action"),
                       source_dir=extra.get("source") or s.get("unit"))
                G.edge(fm_id, "has_shot", node_id)
                G.edge(node_id, "in_film", fm_id)
                for word in re.findall(r"[A-Za-z]{4,}", " ".join([s.get("shot", ""), extra.get("action", "")])):
                    w = word.lower()
                    if w in {"from", "with", "that", "this", "then", "into", "over", "under", "through", "across", "shot", "scene"}:
                        continue
                    tid = f"tag:{slug(w)}"
                    if tid in G.nodes and G.nodes[tid]["type"] == "tag":
                        G.edge(node_id, "has_tag", tid)

    # ---- Twelve Steps from the Sea ----
    tw = films_dir / "twelve-steps-from-the-sea"
    if (tw / "cut.json").is_file():
        cut = json.loads((tw / "cut.json").read_text())
        readme = (tw / "README.md").read_text() if (tw / "README.md").is_file() else ""
        fm_id = "film:twelve-steps"
        G.node(fm_id, "film", f"Twelve Steps from the Sea — {len(cut.get('scenes', []))} shots", readme[:4000],
               path=str(tw.relative_to(REPO)), series="twelve-steps", title=cut.get("title"),
               fps=cut.get("fps"), width=cut.get("width"), height=cut.get("height"),
               shots=len(cut.get("scenes", [])), readme=str((tw / "README.md").relative_to(REPO)))
        for sc in cut.get("scenes", []):
            node_id = f"shot:twelve:{sc.get('id')}"
            unit = sc.get("unit", "")
            text = " ".join(str(x) for x in [cut.get("title"), sc.get("note"), unit, sc.get("shot"), sc.get("finish")] if x)
            G.node(node_id, "shot", f"twelve·{sc.get('id')} {unit}/{sc.get('shot','')} — {sc.get('note','')}", text,
                   path=str((tw / unit).relative_to(REPO)) if unit else str(tw.relative_to(REPO)),
                   film="Twelve Steps from the Sea", shot_id=sc.get("id"), unit=unit,
                   shot_name=sc.get("shot"), finish=sc.get("finish"), frames=sc.get("frames"), note=sc.get("note"))
            G.edge(fm_id, "has_shot", node_id)
            G.edge(node_id, "in_film", fm_id)

    # ---- Sora in C++ ----
    sr = films_dir / "sora-in-cpp"
    if (sr / "shots.json").is_file():
        sj = json.loads((sr / "shots.json").read_text())
        readme = (sr / "README.md").read_text() if (sr / "README.md").is_file() else ""
        fm_id = "film:sora"
        G.node(fm_id, "film", f"Sora in C++ — {len(sj.get('shots', []))} shots", readme[:4000],
               path=str(sr.relative_to(REPO)), series="sora", title="Sora in C++", fps=sj.get("fps"),
               shots=len(sj.get("shots", [])), readme=str((sr / "README.md").relative_to(REPO)))
        for sc in sj.get("shots", []):
            node_id = f"shot:sora:{sc.get('id')}"
            unit_dir = sr / "shots" / sc["id"]
            text = " ".join(str(x) for x in ["Sora in C++", sc.get("title"), sc.get("id")] if x)
            G.node(node_id, "shot", f"sora·{sc.get('id')} — {sc.get('title','')}", text,
                   path=str(unit_dir.relative_to(REPO)) if unit_dir.is_dir() else str(sr.relative_to(REPO)),
                   film="Sora in C++", shot_id=sc.get("id"), title=sc.get("title"),
                   frames=sc.get("frames"), width=sc.get("width"), height=sc.get("height"),
                   poster=sc.get("poster"))
            G.edge(fm_id, "has_shot", node_id)
            G.edge(node_id, "in_film", fm_id)

    # ---- Parkour ----
    pk = films_dir / "parkour"
    if (pk / "README.md").is_file():
        readme = (pk / "README.md").read_text()
        fm_id = "film:parkour"
        G.node(fm_id, "film", "Parkour in C++ — 5 shots", readme[:4000],
               path=str(pk.relative_to(REPO)), series="parkour", title="Parkour in C++",
               fps="30000/1001", shots=5, readme=str((pk / "README.md").relative_to(REPO)))
        for i, m in enumerate(re.finditer(r"^\|\s*(\d+)[–-](\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$", readme, re.M), 1):
            a, b, scene, where = m.groups()
            node_id = f"shot:parkour:{i}"
            text = f"Parkour in C++ {scene} {where}"
            G.node(node_id, "shot", f"parkour·{i} {scene}", text, path=str(pk.relative_to(REPO)),
                   film="Parkour in C++", shot_id=str(i), frames_from=int(a), frames_to=int(b),
                   scene=re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", scene), where=where)
            G.edge(fm_id, "has_shot", node_id)
            G.edge(node_id, "in_film", fm_id)

    # ensure every film has its in_series edge and every series a has_film edge
    series_titles = {
        "night-shift": "Night Shift — 13 short films, 291 shots",
        "sora": "Sora in C++ — 10 shots",
        "twelve-steps": "Twelve Steps from the Sea — 20 shots",
        "parkour": "Parkour in C++ — 5 shots",
    }
    for n in list(G.nodes.values()):
        if n["type"] != "film":
            continue
        s = n["props"].get("series")
        if not s:
            continue
        sid = f"series:{s}"
        if sid not in G.nodes:
            G.node(sid, "series", series_titles.get(s, s), series_titles.get(s, s), key=s)
        G.edge(n["id"], "in_series", sid)
        G.edge(sid, "has_film", n["id"])


# --------------------------------------------------------------------------
# 3. standalone example + docs
# --------------------------------------------------------------------------
def build_extras():
    we = REPO / "examples/wet-enamel"
    if we.is_dir():
        files = scan_code("example:wet-enamel", we)
        readme = (we / "README.md").read_text() if (we / "README.md").is_file() else ""
        G.node("example:wet-enamel", "example", "examples/wet-enamel — Wet enamel and brass", readme[:4000],
               path=str(we.relative_to(REPO)), files=[f["file"] for f in files],
               loc=sum(f["loc"] for f in files))
    doc_specs = [
        ("AGENTS.md", "repo agent guide: styles.py show/find/code/extract"),
        ("README.md", "repo overview"),
        ("skills/code-to-video-cpp/SKILL.md", "skill: find a look / make a film"),
        ("skills/code-to-video-cpp/references/atlas.md", "style lookup commands, adapt workflow"),
        ("skills/code-to-video-cpp/references/filmmaking.md", "production and review workflow"),
        ("skills/code-to-video-cpp/references/motion.md", "motion and animation recipes"),
        ("skills/code-to-video-cpp/references/photography.md", "camera, light, lens"),
        ("skills/code-to-video-cpp/references/performance.md", "performance/acting review"),
        ("skills/code-to-video-cpp/references/rendering.md", "rasteriser, performance, rendering"),
        ("skills/code-to-video-cpp/references/printing.md", "print / encode"),
        ("skills/code-to-video-cpp/references/sound.md", "score and sound"),
        ("skills/code-to-video-cpp/references/direction.md", "direction"),
        ("skills/code-to-video-cpp/references/screening.md", "screening checklist"),
        ("docs/maintainers.md", "repository maintenance, render a frame yourself"),
        ("films/README.md", "film index (16 longer films)"),
        ("films/night-shift/README.md", "Night Shift index, studio.py usage"),
        ("films/night-shift/BUILD.md", "Night Shift full build guide"),
        ("films/sora-in-cpp/README.md", "Sora in C++ shots, film.py/extend.py usage"),
        ("films/twelve-steps-from-the-sea/README.md", "Twelve Steps, preview.py usage"),
        ("films/parkour/README.md", "Parkour shots, print.py usage"),
    ]
    for rel, desc in doc_specs:
        p = REPO / rel
        if p.is_file():
            G.node(f"doc:{rel}", "doc", f"{rel} — {desc}", desc, path=rel)


def scan_film_code():
    """Index symbols in film/example C++ sources so that e.g. Night::expose is findable."""
    for base in [REPO / "films", REPO / "examples"]:
        if not base.is_dir():
            continue
        for root, dirs, fnames in os.walk(base):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("work", "out", "__pycache__")]
            for fn in fnames:
                p = Path(root) / fn
                if p.suffix.lower() not in CODE_EXT:
                    continue
                txt = p.read_text(errors="ignore")
                rel = p.relative_to(REPO).as_posix()
                for m in FUNC_RE.finditer(txt):
                    name = m.group(1)
                    short = name.split("::")[-1].lstrip("~")
                    if short in KEYWORDS or len(short) < 3:
                        continue
                    line = txt.count("\n", 0, m.start()) + 1
                    SYMBOLS.append((f"repo/{p.relative_to(REPO).parts[0]}/{p.relative_to(REPO).parts[1]}", rel, line, name, "function"))


# --------------------------------------------------------------------------
# 4. write outputs
# --------------------------------------------------------------------------
def write_sqlite(path: Path):
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript("""
    CREATE TABLE nodes(id TEXT PRIMARY KEY, type TEXT, label TEXT, path TEXT, props TEXT);
    CREATE TABLE edges(src TEXT, rel TEXT, dst TEXT, props TEXT, PRIMARY KEY(src,rel,dst));
    CREATE INDEX edges_dst ON edges(dst, rel);
    CREATE INDEX edges_src ON edges(src, rel);
    CREATE TABLE symbols(scope TEXT, file TEXT, line INT, name TEXT, short TEXT, kind TEXT,
                         PRIMARY KEY(scope,file,line,name));
    CREATE INDEX symbols_short ON symbols(short);
    CREATE VIRTUAL TABLE nodes_fts USING fts5(id UNINDEXED, label, text, tokenize='porter unicode61');
    """)
    con.executemany("INSERT INTO nodes VALUES(?,?,?,?,?)", [
        (n["id"], n["type"], n["label"], n["path"], json.dumps(n["props"], ensure_ascii=False))
        for n in G.nodes.values()])
    con.executemany("INSERT OR IGNORE INTO edges VALUES(?,?,?,?)", [
        (e["src"], e["rel"], e["dst"], json.dumps(e.get("props", {}), ensure_ascii=False))
        for e in G.edges])
    con.executemany("INSERT OR IGNORE INTO symbols VALUES(?,?,?,?,?,?)", [
        (s[0], s[1], s[2], s[3], s[3].split("::")[-1].lstrip("~"), s[4]) for s in SYMBOLS])
    con.executemany("INSERT INTO nodes_fts(id, label, text) VALUES(?,?,?)", [
        (n["id"], n["label"], n["text"]) for n in G.nodes.values()])
    con.commit()
    con.close()


def write_json(path: Path, meta: dict):
    data = {
        "meta": meta,
        "node_types": dict(Counter(n["type"] for n in G.nodes.values())),
        "edge_types": dict(Counter(e["rel"] for e in G.edges)),
        "nodes": list(G.nodes.values()),
        "edges": G.edges,
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1))


def write_ontology(meta, per_kind):
    counts = Counter(n["type"] for n in G.nodes.values())
    ecounts = Counter(e["rel"] for e in G.edges)
    L = []
    A = L.append
    A("# Онтология примеров cpp-3d-styles\n")
    A(f"Построено: {meta['built_at']} · репозиторий: `{REPO}` · commit `{meta['commit'][:10]}` ({meta.get('commit_date','')})\n")
    A("## Классы (типы узлов)\n")
    A("| Тип | Кол-во | Что это |\n|---|---:|---|")
    desc = {
        "style": "стиль-рецепт: 6-секундный этюд (папка recipe + C++ исходник в library/source)",
        "source_unit": "папка C++ исходников в library/source (общая на 4 этюда для №1–500, отдельная на каждый для №501–630)",
        "second_take": "перенос стиля на другой сюжет (library/second/<N>)",
        "film": "длинный фильм (16 шт.: 13 Night Shift + Sora, Twelve Steps, Parkour)",
        "series": "серия фильмов (night-shift, sora, twelve-steps, parkour)",
        "shot": "кадр/шот фильма с адресом исходников",
        "example": "отдельный пример вне библиотеки (examples/wet-enamel)",
        "doc": "инструкции и справочники репозитория",
        "tag": "материал/предмет/техника из recipe.tags",
        "facet_collection": "коллекция рецепта (20 значений)",
        "facet_family": "семейство стиля (15)",
        "facet_mood": "настроение (10)",
        "facet_scale": "масштаб сцены (8)",
        "facet_camera": "движение камеры (12)",
        "facet_light": "схема света (13)",
        "facet_movement": "движение в кадре (15)",
        "facet_colour": "доминирующий цвет (9)",
        "facet_tradition": "классическая традиция (100 рецептов)",
    }
    for t, c in counts.most_common():
        A(f"| `{t}` | {c} | {desc.get(t,'')} |")
    A("\n## Связи (типы рёбер)\n")
    A("| Ребро | Кол-во | Смысл |\n|---|---:|---|")
    edesc = {
        "in_collection": "style → facet_collection", "has_family": "style → facet_family",
        "has_mood": "style → facet_mood", "has_scale": "style → facet_scale",
        "has_camera": "style → facet_camera", "has_light": "style → facet_light",
        "has_movement": "style → facet_movement", "has_colour": "style → facet_colour",
        "classic_tradition": "style → facet_tradition",
        "has_tag": "style/second_take/shot → tag",
        "built_from": "style → source_unit (где лежит C++)",
        "has_second_take": "style → second_take", "adapts": "second_take → style",
        "visually_near": "style → style (до 10 ближайших по visual.near, rank=1..10)",
        "in_series": "film → series", "has_film": "series → film",
        "has_shot": "film → shot", "in_film": "shot → film",
    }
    for r, c in ecounts.most_common():
        A(f"| `{r}` | {c} | {edesc.get(r,'')} |")
    A("\n## Фасеты\n")
    for k, ctr in per_kind.items():
        A(f"**{k}** ({len(ctr)}): " + ", ".join(f"{v} ({c})" for v, c in ctr.most_common()))
        A("")
    A("## Словарь полей узла style\n")
    A("`number, code (=unit+take, напр. 126c), take, unit, name, title, description, action, mechanism, risk, signature, "
      "form, surface, optics, timing, check, bypass, transfer, source_hint, frame, poster, collection, family, mood, scale, "
      "camera, light, movement, colour, tags, palette, classic, has_control, control_label, has_second, second_title, "
      "entry{main,start,shared,keep,change}, near, still`")
    A("\nБиндинг: номер стиля ≠ папка исходника. `style:<n>` --built_from--> `unit:<dir>`; "
      "внутри study — `recipe.json` и `src/<unit>/`. Карта `entry.start` / `entry.main` — файл:строка входа.")
    A("\n## Индексы в graph.sqlite\n")
    A("- `nodes(id, type, label, path, props)` — узел + JSON-свойства")
    A("- `edges(src, rel, dst, props)` — связи")
    A("- `nodes_fts(id, label, text)` — FTS5 (porter + unicode61)")
    A("- `symbols(scope, file, line, name, short, kind)` — приблизительный индекс функций C++ (regex)")
    A("\n## Как ходить по графу (быстро)\n")
    A("```bash\n"
      f"python3 {SCRIPTS}/kb.py find \"rain soaked neon reflection\"   # FTS по стилям/шотам/тегам\n"
      f"python3 {SCRIPTS}/kb.py show 503                              # карточка + входы + соседи\n"
      f"python3 {SCRIPTS}/kb.py facet light --value Night              # все стили со светом Night\n"
      f"python3 {SCRIPTS}/kb.py near 113                              # визуальные соседи + общая техника\n"
      f"python3 {SCRIPTS}/kb.py path 503 113                          # кратчайший путь по графу\n"
      f"python3 {SCRIPTS}/kb.py films                                 # 16 фильмов, их шоты\n"
      f"python3 {SCRIPTS}/kb.py shot ns-08 07                          # шот ночного фильма с исходниками\n"
      f"python3 {SCRIPTS}/kb.py symbol expose                         # где в C++ функция/класс\n"
      f"python3 {SCRIPTS}/kb.py stats\n```")
    (KB / "ontology.md").write_text("\n".join(L) + "\n")


def main():
    if not (LIB / "recipes").is_dir():
        raise SystemExit(f"Repo not found at {REPO}")
    KB.mkdir(parents=True, exist_ok=True)
    styles = load_styles()
    per_kind = build_facets(styles)
    build_units(styles)
    link_styles(styles)
    build_films(styles)
    build_extras()
    scan_film_code()

    commit = git("rev-parse", "HEAD")
    commit_date = git("log", "-1", "--format=%ci")
    commit_msg = git("log", "-1", "--format=%s")
    meta = {
        "repo": str(REPO),
        "repo_url": "https://github.com/petergpt/cpp-3d-styles",
        "commit": commit, "commit_date": commit_date, "commit_subject": commit_msg,
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "counts": {
            "styles": sum(1 for n in G.nodes.values() if n["type"] == "style"),
            "units": sum(1 for n in G.nodes.values() if n["type"] == "source_unit"),
            "films": sum(1 for n in G.nodes.values() if n["type"] == "film"),
            "shots": sum(1 for n in G.nodes.values() if n["type"] == "shot"),
            "second_takes": sum(1 for n in G.nodes.values() if n["type"] == "second_take"),
            "tags": sum(1 for n in G.nodes.values() if n["type"] == "tag"),
            "nodes": len(G.nodes), "edges": len(G.edges), "symbols": len(SYMBOLS),
        },
    }
    write_json(KB / "graph.json", meta)
    write_sqlite(KB / "graph.sqlite")
    write_ontology(meta, per_kind)
    (KB / "state.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(json.dumps(meta["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
