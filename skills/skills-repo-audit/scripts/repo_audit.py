#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""repo_audit.py — регламентный аудит репозитория общих скиллов hermes-skills.

usage: repo_audit.py [--repo PATH] [--json]

Проверки (без сети, без subprocess, без внешних зависимостей):
  structure  — skills/<name>/SKILL.md; frontmatter: name == каталог,
               description обязателен и <= 60 символов, version (WARN если нет)
  links      — пути references/…, scripts/…, templates/…, assets/… в тексте
               скилла должны существовать (шаблоны с <name>, *, {…} и ~/… пропускаются)
  unused     — файл в references/scripts/templates/assets не упомянут в тексте (WARN)
  junk       — __pycache__, *.pyc, .DS_Store, Thumbs.db, файлы > 2 МБ (WARN)
  syntax     — compile() для scripts/*.py
  secrets    — GitHub/Slack/OpenAI/Google-ключи, приватные ключи, Telegram-токен
               (значение НЕ печатается: только тип и файл:строка)
  ip         — внешний IPv4 вне документационных диапазонов (WARN)
  mention    — в скилле нет упоминания проверок/граблей (WARN)

Вывод: чисто -> пустой stdout, exit 0. Есть ERROR -> exit 1.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

MAX_DESC = 60
MAX_FILE_BYTES = 2 * 1024 * 1024
BUNDLE_DIRS = ("references", "scripts", "templates", "assets")
TEXT_EXT = {".md", ".py", ".sh", ".txt", ".yaml", ".yml", ".json", ".toml", ".cfg", ".ini",
            ".js", ".ts", ".jsx", ".tsx", ".html", ".htm", ".css", ".svg", ".xml", ".ps1", ".bat"}

SECRET_PATTERNS = [
    ("github_token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}")),
    ("github_fine_grained", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("openai_like_key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("telegram_bot_token", re.compile(r"(?<![0-9])\d{8,10}:[A-Za-z0-9_-]{30,}")),
]
HINT_RE = re.compile(r"pitfall|проверк|verify|границ|criterion|критери|подводн|грабл", re.I)
IPV4_RE = re.compile(r"(?<![0-9.])(?:\d{1,3}\.){3}\d{1,3}(?![0-9.])")


def is_private_or_doc_ip(ip: str) -> bool:
    parts = [int(x) for x in ip.split(".")]
    if any(p > 255 for p in parts):
        return True
    a, b = parts[0], parts[1]
    if a in (0, 10, 127):
        return True
    if a == 169 and b == 254:
        return True
    if a == 192 and b == 168:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    if a == 100 and 64 <= b <= 127:  # carrier-grade NAT
        return True
    # документационные диапазоны RFC 5737 и 255.255.255.255
    if (a, b) == (192, 0) and parts[2] == 2:
        return True
    if (a, b) == (198, 51) and parts[2] == 100:
        return True
    if (a, b) == (203, 0) and parts[2] == 113:
        return True
    if parts == [255, 255, 255, 255]:
        return True
    return False


def parse_frontmatter(text: str):
    """Простой разбор верхнего блока --- key: value ---. Возвращает dict или None."""
    if not text.startswith("---"):
        return None
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return None
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return out
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*?)\s*$", line)
        if m:
            val = m.group(2).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            out[m.group(1)] = val
    return None  # закрывающего --- нет


def find_repo(explicit=None):
    cands = []
    if explicit:
        cands.append(Path(explicit))
    env = os.environ.get("HERMES_SKILLS_REPO")
    if env:
        cands.append(Path(env).expanduser())
    cands += [Path.home() / "work" / "hermes-skills", Path.home() / "hermes-skills"]
    for c in cands:
        if (c / "skills").is_dir():
            return c
    return None


def audit(repo: Path):
    issues = []  # (level, skill, message)
    skills_dir = repo / "skills"
    skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith("."))
    for sd in skill_dirs:
        name = sd.name
        err = lambda m: issues.append(("ERROR", name, m))
        warn = lambda m: issues.append(("WARN", name, m))

        if not re.match(r"^[a-z0-9][a-z0-9_-]{1,63}$", name):
            warn("имя каталога не по схеме [a-z0-9_-]")
        skill_md = sd / "SKILL.md"
        if not skill_md.is_file():
            err("нет SKILL.md")
            continue
        text = skill_md.read_text(encoding="utf-8", errors="ignore")
        fm = parse_frontmatter(text)
        if fm is None:
            err("нет frontmatter (--- … ---)")
        else:
            if not fm.get("name"):
                err("frontmatter: нет name")
            elif fm["name"] != name:
                err("frontmatter: name=%r != каталог %r" % (fm["name"], name))
            desc = fm.get("description", "")
            if not desc:
                err("frontmatter: нет description")
            elif len(desc) > MAX_DESC:
                err("description %d символов (>%d)" % (len(desc), MAX_DESC))
            if not fm.get("version"):
                warn("frontmatter: нет version")

        # тексты скилла (SKILL.md + references/*.md) для link/unused
        texts = [text]
        ref_dir = sd / "references"
        if ref_dir.is_dir():
            for md in sorted(ref_dir.rglob("*.md")):
                texts.append(md.read_text(encoding="utf-8", errors="ignore"))
        joined = "\n".join(texts)

        # битые ссылки на вложенные файлы
        for m in re.finditer(r"(?<![\w/.-])((?:%s)/[A-Za-z0-9_./\-]+)" % "|".join(BUNDLE_DIRS), text):
            ref = m.group(1).rstrip(".,:;)")
            if any(ch in ref for ch in "<>*{}") or ref.endswith("/"):
                continue
            target = sd / ref
            if not target.exists():
                err("битая ссылка: %s" % ref)

        # неиспользуемые файлы и мусор
        for sub in BUNDLE_DIRS:
            d = sd / sub
            if not d.is_dir():
                continue
            for f in sorted(d.rglob("*")):
                if f.is_dir():
                    if f.name == "__pycache__":
                        warn("мусор: %s" % f.relative_to(sd))
                    continue
                rel = f.relative_to(sd).as_posix()
                if f.suffix in (".pyc", ".pyo", ".swp") or f.name in (".DS_Store", "Thumbs.db"):
                    warn("мусор: %s" % rel)
                    continue
                if f.stat().st_size > MAX_FILE_BYTES:
                    warn("файл больше 2 МБ: %s" % rel)
                if f.name not in joined:
                    warn("файл не упомянут в тексте скилла: %s" % rel)

        # синтаксис python-скриптов
        for py in sorted((sd / "scripts").glob("*.py")) if (sd / "scripts").is_dir() else []:
            src = py.read_text(encoding="utf-8", errors="ignore")
            try:
                compile(src, str(py), "exec")
            except SyntaxError as e:
                err("SyntaxError %s:%s %s" % (py.relative_to(sd), e.lineno, e.msg))

        # секреты и внешние IP во всех текстовых файлах скилла
        for f in sorted(sd.rglob("*")):
            if not f.is_file() or f.suffix not in TEXT_EXT:
                continue
            if "__pycache__" in f.parts or f.stat().st_size > MAX_FILE_BYTES:
                continue
            rel = f.relative_to(sd).as_posix()
            for i, line in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                for kind, rx in SECRET_PATTERNS:
                    if rx.search(line):
                        err("похоже на секрет (%s): %s:%d" % (kind, rel, i))
                for m in IPV4_RE.finditer(line):
                    if not is_private_or_doc_ip(m.group(0)):
                        warn("внешний IP в публичном репо: %s:%d" % (rel, i))
                        break

        if not HINT_RE.search(text):
            warn("в SKILL.md нет раздела о проверках/граблях")

    return len(skill_dirs), issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repo = find_repo(a.repo)
    if repo is None:
        print("skills-repo-audit: repo not found (искал $HERMES_SKILLS_REPO, ~/work/hermes-skills, ~/hermes-skills)")
        return 0
    n, issues = audit(repo)
    errors = [x for x in issues if x[0] == "ERROR"]
    warns = [x for x in issues if x[0] == "WARN"]
    if a.json:
        print(json.dumps({"repo": str(repo), "skills": n, "errors": len(errors),
                          "warnings": len(warns),
                          "issues": [{"level": l, "skill": s, "message": m} for l, s, m in issues]},
                         ensure_ascii=False, indent=1))
    elif issues:
        print("skills-repo-audit: skills=%d errors=%d warnings=%d" % (n, len(errors), len(warns)))
        for l, s, m in issues:
            print("%s %s: %s" % (l, s, m))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
