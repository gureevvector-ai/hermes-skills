# Local evidence scan — commands and reporting

## 1. Sessions: full scan across profiles

`session_search` ranks and samples; this is the exhaustive check. Run one query
per term, all profile DBs:

```python
import glob, os, re, sqlite3
paths = ['~/.hermes/state.db'] + glob.glob('~/.hermes/profiles/*/state.db')
rx = re.compile(r'GISP|ГИСП', re.I)
for p in map(os.path.expanduser, paths):
    if not os.path.exists(p):
        continue
    con = sqlite3.connect('file:' + p + '?mode=ro', uri=True)
    for row in con.execute(
        'SELECT id, session_id, role, timestamp, content, tool_calls '
        'FROM messages'):
        blob = ' '.join(str(x) for x in row[4:] if x)
        if rx.search(blob):
            print(p, row[0], row[1], row[2], row[3], blob[:200])
```

Exclude the current `session_id` and the lines in `a2a_audit.jsonl` /
`a2a_conversations/` — they echo the incoming question.

Open a specific hit for context with `session_search(session_id=...,
around_message_id=...)` or `hermes --resume <session_id>`.

## 2. Files and archives

Names first, then content:

```bash
find <root> -iname '*gisp*'
grep -rIl --exclude-dir=node_modules --exclude-dir=.git -e 'ГИСП' -e 'GISP' <root>
```

Extract Office/zip text before grepping (stdlib only, no `unzip` dependency):

```python
import re, zipfile
def docx_text(p):
    with zipfile.ZipFile(p) as z:
        xml = z.read('word/document.xml').decode('utf-8', 'ignore')
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', xml))
```

For a `.zip` of documents, iterate members whose names end in
`.md/.txt/.json/.csv/.html`, decode and search each — exported project
archives carry the real wording.

## 3. Repositories

```bash
git log --all --format='%h %ad %s' --date=iso
git ls-remote --heads origin
git log --diff-filter=D --summary   # deletions/renames
git show <commit>:<path>             # old content without checkout
```

One commit and one branch is itself a finding: no rename trail exists in this
clone, and the remote must be checked separately if it has more branches.

## 4. Reporting template

```
**Нет данных.** <одной строкой: чего именно не найдено>

**Что есть** (если есть только идентификаторы):
- `<name>` — <файл/док>, <дата>; это идентификатор, а не вариант названия.

**Проверено (read-only):**
1. state.db всех профилей (default, orkestrator, …) — до текущего запроса
   вхождений 0.
2. Файлы проекта: <пути/архивы> — только <что нашлось>.
3. Git: <ветки/коммиты>.
4. A2A-логи, кэш — только служебные упоминания.

**Ограничение:** <Drive/хост/репозиторий недоступен> — если источник там,
следов на этом узле не останется.
```

For a positive hit, replace the verdict with the evidence list, each line:
`<path>:<line>` or `<session_id> @ <date>` → short quote → classification
(real content / incidental / prior query).
