---
name: verify
description: "Use when finishing a task: prove the result before done."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [verification, evidence, quality-gate, read-back, checklists]
    category: software-development
    related_skills: [test-driven-development, dogfood, requesting-code-review, systematic-debugging, tech-claim-verification, agent-ensemble]
---

# Verify: prove the result before saying «готово»

A task is not finished because a tool returned `success`, a subagent said
"done", or the code looks right. It is finished when the stated acceptance
criterion was checked by a fresh command, a read-back from the target system,
or a test — and the report says what was proven, on what sample, and what
remains unknown.

Every claim needs a handle: a path, an exit code, an HTTP status, a sha256, an
id, a quoted line, a screenshot path. A claim without a handle is `UNVERIFIED`,
say so instead of implying it is done.

## When to Use

- Before the word «готово» in any reply that reports a change or a result.
- After editing files, running a migration/install/deploy, sending a message,
  publishing to a channel, creating or changing a cron job or host config.
- When a subagent, an A2A peer or a cron job returns a claim ("uploaded",
  "installed", "fixed") — self-reports are not facts.
- When `verify_on_stop` asks you to check your own answer; give it a concrete
  criterion and the command that demonstrates it.

Not for a pure lookup question with no state change (just answer it).

## Procedure

1. **Name the criterion first** (2–3 lines before acting): what must be true
   afterwards, observed by which command or read-back. If the task came with a
   number ("p95 < 500 ms", "17,4 ч", "exit 0"), use that number, do not invent a
   softer one after seeing the result.
2. **Pick the proof for the artifact type** (table below) and run it in a fresh
   process. Re-run, do not rely on the earlier tool output remembered in the
   session.
3. **Read the result like a stranger**: check the exit code, the actual bytes
   on disk, the actual HTTP body — not only stdout that looks reassuring.
4. **Failed? Try the case that should fail.** If the check cannot distinguish
   a broken result from a working one, it does not count as verification:
   add one negative case (wrong input, renamed file, empty list) and watch the
   check catch it. Fix the check before fixing the claim.
5. **On failure: replan** (see `systematic-debugging`), do not retry blindly.
6. **State the limits**: proven by which check / checked on this sample only /
   merely observed / unknown. A model or a test stand working does not prove
   the production system.
7. **Report**: what changed; by what it is verified (with the handle); what is
   left open. Only reusable lessons go to memory/skills — not the whole run.

## Proof by artifact type

| Artifact | Proof of completion |
|---|---|
| File written / edited | `ls -l`, `sha256sum`, read the file back; `git diff --stat` for tracked files; for JSON/YAML — parse it |
| Code / CLI | Run it; `cmd; echo EXIT=$?` — capture the exit code, not just text; unit test output (`pytest -q`, "N passed") |
| Web page (UI) | `curl -s -o /dev/null -w '%{http_code} %{size_download}\n' URL` plus the expected string in the body; JS-rendered — `browser_exec` + `capture_screenshot()` → `vision_analyze` (only on hosts where Chromium starts) |
| HTTP API | Status code + parsed JSON field (not just the status); read back the resource with a second GET/POST query |
| Database | `SELECT` the changed rows back; count before/after |
| Publication (channel, chat, email) | Fetch the target back: message id, `t.me/s/<channel>` text, sent-mail folder; "send returned ok" is not publication |
| Cron / scheduled job | `cronjob_manage list` shows the job and its next run; read the output file after a test fire; `no_agent` watchdog — empty stdout on a clean sample |
| Host config (SOUL.md, config.yaml) | `grep`/parse the actual file; for a profile separate from default — a live `hermes -p <profile> chat -q` turn or the prompt slice from `state.db` (`system_prompts`) |
| A2A / fleet change on a peer | Peer answers with facts from its disk: `ls`/`sha256sum`/`grep`, not "installed successfully" |
| Delegated subagent result | Re-run the acceptance check yourself or via an independent verifier; treat the summary as a claim |
| Numeric totals ("all N", "13 instances") | Count programmatically and compare to N; mismatch — re-fetch, never "go with what I have" |

Copy-paste commands for every row: `references/checklists.md`.

## What is NOT proof

- The tool call returned `success` (for external state, a write can be lost,
  drifted or overwritten — read it back from the target).
- A subagent's / peer's / cron agent's final summary about its own work.
- Code that "looks right", a test that was not run, a screenshot described
  but not viewed.
- The absence of an error message; an HTTP 200 whose body says `{"error": ...}`.
- Commands remembered from an earlier step of the same session.
- A criterion adjusted to fit the result after seeing it.

## Edge cases to check when they apply

- Zero / one / many: empty list, a single item, duplicates, pagination.
- Cyrillic and emoji in names/text; quotes and `$` in shell values.
- Idempotence: running the change twice does not duplicate or corrupt.
- Partial failure: one of N items failed — the report must show which, not
  round to "mostly done".
- Stale state: caches, TTL, old process holding the port, a copy on another
  host that was not updated.
- Wrong subject: verified the file we edited, not the other path with the same
  name; the right branch, the right host, the right profile.
- Time: UTC vs local date, "now" from `date` rather than guessed.

## Pitfalls

- A pipeline hides the exit code: `cmd | head` reports success of `head`. Use
  `set -o pipefail` or check `$?` before piping.
- `rg`/`grep` with no matches exits 1 — that is "not found", not "command broke".
  Distinguish in code, do not let `|| true` mask a real failure.
- Some APIs return JSON with raw control characters — `json.loads(txt,
  strict=False)`; and keep the raw body for the failure report.
- `web_extract` may fail with a backend error on a valid page: fallback is
  `curl -sL -A 'Mozilla/5.0' …` and parse locally, not "page unreachable".
- Chromium may be missing on a host (e.g. hermes-185): a browser check cannot
  run there — say so, and use HTTP-level checks or run it on another host.
- On an interrupted/replayed run, tool results from earlier in the session are
  evidence only once; state that they were not re-verified.
- Reusable lessons go to a skill (`skill_manage`) or memory; a repeated
  mistake goes to a rule or a gate, not just a comment in the report.

## Reporting template

```
Сделано: <1–2 строки>
Проверено: <команда → результат с handle: exit 0, sha256 …, строка …>
Пределы: <на какой выборке/хосте проверено; что не проверено и почему>
Осталось: <nothing | item + why>
```
