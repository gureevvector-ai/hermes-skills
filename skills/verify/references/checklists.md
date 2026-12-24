# Verify — copy-paste checklists

Commands are for a fresh shell. Every check ends with a handle that can be put
in the report: exit code, hash, status, path, quoted line.

## Files and edits

```bash
ls -l PATH && sha256sum PATH
stat -c '%y %s %n' PATH                 # mtime, size
head -c 400 PATH                        # read back what is really there
python3 -c "import json;d=json.load(open('PATH',encoding='utf-8'));print('ok',type(d).__name__,len(d))"   # JSON parses, not just exists
# YAML: parse with PyYAML if present, otherwise a structural check of indentation and keys
python3 -c "import yaml;print('ok',bool(yaml.safe_load(open('PATH',encoding='utf-8'))))" 2>/dev/null || grep -n '^[a-z_]*:' PATH | head
git -C REPO diff --stat && git -C REPO status --short
wc -l FILE; grep -n 'нужная строка' FILE
```

## Code and CLI

```bash
set -o pipefail
cmd arg1 arg2; echo "EXIT=$?"
pytest -q 2>&1 | tail -3            # expect "N passed"
python3 -m py_compile script.py && echo "compile ok"
bash -n script.sh && echo "syntax ok"
```

Criterion from the brief, e.g. `p90 CI < 5 min` or `exit 0`: measure it, quote
the number, do not paraphrase.

## Web page and UI

```bash
curl -s -o /tmp/p.html -w '%{http_code} %{size_download}\n' https://example.com/page
grep -c 'Ожидаемый текст' /tmp/p.html
curl -sL -A 'Mozilla/5.0' 'https://example.com/page' -o out.html   # when a page needs UA
```

JS-rendered pages: `browser_exec` → `page_info()`/`js('document.body.innerText')`
→ `capture_screenshot()` → `vision_analyze(<path>)`. Where Chromium does not
start (hermes-185: missing libs), say "браузерная проверка недоступна" and
verify at the HTTP/API level or from another host.

## HTTP API

```bash
curl -s -D hdr.txt -o body.json -w '%{http_code}\n' -X POST URL -H 'Content-Type: application/json' -d @payload.json
python3 -c "import json;d=json.load(open('body.json'));print(d.get('id'), d.get('status'))"
curl -s URL/items/<id>   # second read: the write really landed
```

## Databases

```bash
sqlite3 DB "SELECT COUNT(*) FROM t;"                     # before
sqlite3 DB "SELECT * FROM t WHERE id='<id>';"            # after — the row itself
sqlite3 DB ".schema t" | head
```

## Publications (channel, chat, mail)

- Telegram channel: `curl -sL 'https://t.me/s/<channel>' | grep -n '<фрагмент>'`
  or check the message link/id returned by the sender against `t.me/<channel>/<id>`.
- Email: presence in Sent / target folder via `himalaya` — not just `sent`.
- Any chat: quote the message id/handle in the report.

## Cron and watchdogs

```bash
# job is registered and enabled — list via cronjob_manage (action=list)
python3 - <<'EOF'
import json,os
j=json.load(open(os.path.expanduser('~/.hermes/cron/jobs.json')))
for x in j['jobs']:
    print(x.get('id'), x.get('name'), x.get('schedule'), x.get('enabled'))
EOF
# a test fire writes output here (name per job):
ls -t ~/.hermes/cron/output | head -5
```

For `no_agent` watchdogs: stdout empty on a clean sample = silent; non-empty =
delivered. Check both cases on test data.

## Host config (SOUL.md, config.yaml, profiles)

```bash
grep -c 'Цикл работы' ~/.hermes/SOUL.md ~/.hermes/profiles/*/SOUL.md
grep -n 'verify_on_stop' ~/.hermes/config.yaml ~/.hermes/profiles/*/config.yaml
python3 -c "import re;t=open('config.yaml',encoding='utf-8').read();print(re.findall(r'^[ \t]*verify_on_stop:\s*(\S+)',t,re.M))"
# live check for a non-default profile (does the rule reach the prompt?):
hermes -p <profile> chat -q 'Процитируй первую строку раздела «Цикл работы» из своих инструкций'
```

A peer's report counts only when it comes as `ls`/`grep`/`sha256sum` output
from its disk (see `fleet-file-publishing` for hash-verified file transfer).

## Delegated/our own claims

- Subagent result: re-run the acceptance check yourself or via an independent
  verifier; checker looks for claims without handles (`agent-ensemble`).
- Numeric totals: enumerate programmatically, compare with the declared count.
- Numbers from the web: check against the primary source (`tech-claim-verification`).

## Report lines that survive review

```
Проверено: curl -s -o /dev/null -w '%{http_code}' https://… → 200
Проверено: python3 -m py_compile scripts/x.py → exit 0
Проверено: sqlite3 state.db "select count(*) from t" → 13 до, 13 после
Проверено: sha256sum ~/file → 9f2c…  (совпал с исходным хостом)
Не проверено: рассылка на hermes-home — ждёт подтверждения владельца
```
