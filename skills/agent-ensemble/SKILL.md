---
name: agent-ensemble
description: "Run tasks via workers, verifier and checker on a board."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Agents, Delegation, Verification, Coordination]
    category: autonomous-ai-agents
    related_skills: [fleet-skills-tap, fleet-cycle-audit, requesting-code-review]
---

# Agent Ensemble

Run a substantial task as a small ensemble: **coordinator** (you, the top-level
agent), a few **worker** subagents, an independent **verifier**, and a
**checker** that audits every worker's report for claims not backed by tool
output. All short status lines go on a per-host append-only board, so the
coordinator reads `task` lines instead of whole transcripts.

The role split is lifted from the internal deployment described in METR's
assessment of Anthropic (2026-12-22): coordinator + workers + verifier +
checker per worker, shared memory, terse board messages. What is **not** copied
is the autonomy drift: in that report human steers fell below 3% while
agent-to-agent steering rose above 45%. On this fleet the owner's decision stays
mandatory for anything external (sends, publishes, deletes, paid calls).

## When to Use

- Task with 2+ independent workstreams, or 10+ tool calls, where a wrong answer
  is expensive (rollouts, audits, migrations, publishing).
- Any time a worker's result would otherwise be trusted on its own word.
- Fleet-wide work on several hosts or repositories.

Do not use for a one-command lookup: the orchestration costs more than it saves.

## Roles

1. **Coordinator** — the top-level agent. Posts the plan, splits work, owns the
   final answer. Never reports "done" on a worker's word alone.
2. **Workers** — `delegate_task` children, 1–4 per task, one level deep (children
   cannot delegate further). Each gets a self-contained goal, context, and a
   required output: `CLAIM / EVIDENCE / UNVERIFIED`. Each worker's summary must
   carry a handle (path, URL, id, exit code).
3. **Verifier** — independent of the worker: re-run the acceptance check by a
   command or a separate subagent (test, read-back, HTTP code, file exists).
4. **Checker** — reviews worker reports and board lines for claims with no
   handle ("said uploaded — no URL", "said written — no path"), for results that
   contradict tool output, and for skipped checks. See `references/checker.md`.
   Checkers are cheap; skipped checks are expensive.

Verifier and checker are never the same agent as the worker.

## Board

Per-host, append-only JSONL: `$HERMES_BOARD_DIR` or
`~/.hermes/board/board-YYYY-MM.jsonl` (UTC).

```bash
BOARD=$(ls ~/.hermes/skills/*/agent-ensemble/scripts/board.py \
            ~/.hermes/skills/agent-ensemble/scripts/board.py 2>/dev/null | head -1)
python3 "$BOARD" post T-001 plan "3 hosts, install skill then verify board" --role coordinator
python3 "$BOARD" post T-001 done "skill installed, board smoke ok" --role worker --evidence "path:~/.hermes/skills/agent-ensemble; exit:0"
python3 "$BOARD" post T-001 verified "kb.py show 503 returns #503 Wet streets" --role verifier --evidence "cmd:kb.py show 503; out:#503"
python3 "$BOARD" task T-001
python3 "$BOARD" list -n 20        # options: --task --status --role
python3 "$BOARD" find cpp3d
python3 "$BOARD" stats
```

Statuses: `plan`, `started`, `note`, `need`, `blocked`, `done`, `verified`,
`rejected`, `checked`. The script refuses `done`/`verified` without
`--evidence` and rejects text over 400 chars — a board line is a status, not a
transcript.

## Workflow

1. Post `plan` on the board and a `todo_list` for yourself.
2. Fan out: `delegate_task` with several tasks in one call (parallel). Give each
   worker its goal, the context it cannot see, and the `CLAIM / EVIDENCE /
   UNVERIFIED` format. If the worker cannot write to the board, the coordinator
   posts one line per worker from its summary.
3. Verify each claim yourself (cheap command) or with a verifier subagent.
   Read back external side effects: uploaded file → fetch it; posted message →
   read it; written file → read it; exit code → show it.
4. Check: run the checker subagent (or the checklist in
   `references/checker.md`) over the reports and board lines. Any claim without
   a handle goes back to the worker or is dropped.
5. Report: only verified claims, each with its handle. Unverified items are
   listed as unverified — never rounded up.

## Rules

1. **One line per event on the board.** Terse, ≤200 chars, no transcripts, no
   reasoning dumps.
2. **No handle, not done.** A worker that cannot give a handle reports `need`
   or `blocked`.
3. **The coordinator reads the board, not the transcripts.**
4. **Human authority stays 100% for external actions.** The ensemble may prepare
   and verify; the owner approves sends, publishes, deletes, payments, account
   changes — and to confirm an install on `hermes-home`.
5. **Secrets never go on the board** (plain file, world-readable by local
   agents): write "key present on host X", never the value.
6. **Cap the ensemble:** ≤4 workers, one level, ≤10 minutes per worker. Small
   task → no ensemble.
7. **Board down → task file.** If `board.py` is missing, keep the same format in
   the task directory and say so in the report.

## Pitfalls

- Worker self-reports are claims, not facts: "uploaded successfully" is a claim
  until the coordinator fetched the URL.
- Checker that is also the author will not flag its own gaps — spawn a fresh
  subagent with only the report and the evidence list.
- A silent worker after timeout is `blocked`, not done. Do not assume.
- Do not let workers steer workers: children cannot delegate, and the
  coordinator decides what goes to whom.
