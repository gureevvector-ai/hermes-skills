---
name: local-evidence-audit
description: "Prove whether a fact exists in our own sessions and files."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Research, Evidence, Audit, Sessions, Archive]
    category: research
    related_skills: [grounded-citations, codebase-inspection, obsidian]
---

# Local Evidence Audit

Answer questions of the form "did we ever have X?", "what names/versions/
decisions existed?", "where is the source of this page/document?" against the
*native* record: Hermes session history, artifact directories, repositories,
archives. The deliverable is either a hit with a verifiable locator, or an
explicit `нет данных` backed by a list of what was searched and what was out of
reach.

This is the local counterpart to `grounded-citations` (which handles fetched
web sources): here every claim cites a path, a `session_id`, or a git commit —
never a remembered fact.

## When to Use

- Owner or an A2A peer asks whether a document, page, name, decision, or
  artifact ever existed in this fleet.
- A question about naming variants, old titles, versions, or "what did we call
  it before" — the record may be spread across sessions and exported docs.
- Provenance questions: where did this file come from, is this the original,
  which node produced it.
- Verifying a peer's claim about something "we discussed/shipped" before
  repeating or acting on it.

## Rules (always on)

1. **Absence is a claim — earn it.** Never answer `нет данных` before searching
   every profile's `state.db`, the artifact roots, and the repositories that
   could hold it. Then say what you searched and what you could not reach.
2. **Search all profiles, not the current session.** `~/.hermes/state.db` plus
   `~/.hermes/profiles/*/state.db`; other profiles' sessions are invisible to
   the current one.
3. **Every hit carries a locator and a date.** `path:line`, `session_id` +
   timestamp, or commit hash; quote up to ~300 chars of the exact wording.
4. **Do not inflate a no-data answer.** Identifiers (repo name, domain, binary,
   service name) are not naming variants. If only identifiers exist, list them
   as "fixed identifiers, not variants" — never present them as candidates.
5. **Read-only by default.** State explicitly that nothing was changed when the
   task is an audit; do not "fix" files while searching.
6. **Secrets stay out.** If a scan surfaces credentials or personal data,
   report only that the artifact exists — never its content.
7. **Name the blind spots.** Unreachable hosts, unmounted drives, private repos
   without a client, and exports whose source (e.g. cloud drive) is not
   mounted all belong in the answer as limits, not as silent gaps.
8. **Answer in the requester's format and language; keep it compact.** For A2A
   peers: verdict first, then evidence, then limits. No secrets, no model or
   balance details.

## Procedure

① **Restate the exact object and its aliases.** "GISP" may appear as `ГИСП`,
`gisp`, domain, repo, or a codename. Build the term list before scanning;
include transliteration and case variants.

② **Scan sessions directly in SQLite.** `session_search` is a discovery tool
with lexical ranking and partial coverage — for "did it ever exist" use a full
`messages` scan across all profile DBs (see
`references/scan-recipe.md`, or run `scripts/scan_local.py <term>`).

③ **Scan artifact trees, including inside archives.** Exported `.docx` and
`.zip` are invisible to plain grep: extract text via Python `zipfile`
(`word/document.xml` stripped of tags; text members of zips). Search file
names too (`*term*`).

④ **Check repositories.** `git log --all`, `git ls-remote --heads origin`,
branches, and deleted-file history — a rename leaves traces in history even
when the working tree has one name.

⑤ **Cross-check the strong hits.** Open the file/session around the hit and
read enough context to classify it: real content, an incidental substring
(e.g. `/mob` inside a config path, "mobile" for "mob"), or a prior search
query echoing the term back.

⑥ **Report.** Verdict → evidence list with locators → what was checked →
limits. If nothing: `Нет данных` first line, then the coverage list. Keep
artifacts untouched and say so.

The reporting template and copy-paste commands live in
`references/scan-recipe.md`; `scripts/scan_local.py` runs steps ②–③ in one
pass.

## Pitfalls

- **Trusting `search_files` alone for dot-directories.** Its result can read
  `complete` while hidden/gitignored files were not verified; `~/.hermes`
  sessions and logs are exactly there. Confirm with a `grep -r` or the SQLite
  scan before declaring absence.
- **`session_search` as proof of absence.** Discovery mode returns a handful of
  ranked sessions (`sessions_searched` is small) and matches words, not
  meaning; a term can exist in a session it did not rank. Use the DB scan for
  exhaustiveness, `session_search` only to open a known thread.
- **Grepping binary formats.** `.docx`/`.zip`/`.pdf` return nothing or noise.
  Extract text first; do not conclude "not found" from a failed binary grep.
- **Counting your own query as a hit.** Today's inbound request, tool output,
  and audit log echo the search term back. Exclude the current `session_id`
  and the audit/context files when judging whether prior evidence exists.
- **Substring false positives.** `mob` matches "mobile"; `/api` matches paths
  in configs. Always read the surrounding line before reporting a hit.
- **Answering with borrowed identifiers when the ask was naming variants.**
  Domain/repo/service names are not candidate names; label them as what they
  are or the answer reads as fabricated content.
- **Implying total coverage.** If Drive, another host, or a private repo was
  not reachable, the absence applies only to this node — phrase it that way.

## Verification

Before sending: every named fact has a locator; every "no" names the roots and
profiles searched; the limits section lists at least the sources you know you
could not reach; no secret values, no model/provider or balance details.
