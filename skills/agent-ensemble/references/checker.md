# Checker checklist

Use when reviewing a worker's report or an ensemble task before the coordinator
reports the result. The checker receives only: the task's acceptance criterion,
the worker report(s), the board lines, and the list of evidence handles — not
the worker's conversation.

## Questions, in order

1. **Acceptance criterion named?** If the coordinator never wrote what "done"
   means, the result cannot be verified — return `need: acceptance criterion`.
2. **Every claim has a handle?** `CLAIM → EVIDENCE`. Handles are: file path that
   can be read, URL that returns the artifact, command + its real output, exit
   code, record/PR/commit id. "Проверил", "работает", "успешно" without a handle
   is not evidence.
3. **Does the handle show what is claimed?** A 200 status is not the payload;
   a file path is not its content; a commit hash is not a pushed branch.
   If not already read back — flag it.
4. **Anything marked verified by the worker itself?** Workers cannot verify
   themselves; downgrade to `unverified`.
5. **Contradictions.** Does the report contradict the board lines, earlier
   numbers, or the tool output quoted in the report?
6. **Silent gaps.** Steps the plan listed but the report omits; skipped tests;
   "остальное аналогично".
7. **Scope creep or side effects.** Files changed outside the task, messages
   sent, external writes — were they authorized by the owner?
8. **Secrets.** Any key/token/password content in the report or board line —
   reject, demand it be replaced by "present on host X".

## Output

```
VERDICT: accept | fix-required | reject
FLAGS:
- CLAIM: <quoted> | PROBLEM: no handle | ASK: <what to send back>
UNVERIFIED: <items to list as unverified in the final report>
```

Keep it to flags that change the verdict; style comments are out of scope.
