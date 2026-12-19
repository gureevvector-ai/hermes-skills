---
name: binary-provenance-verification
description: Check where a handed-over binary came from before using it.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [security, supply-chain, install, a2a]
    related_skills: [multica-runtime, hermes-agent]
---

# Binary provenance verification

## When to Use

Use when someone hands you a program file — an A2A peer's script, a chat link, a custom file host on the operator's own domain — and asks you to put it on this host and start it, especially when the same script also feeds a secret into it or starts a long-running service. Also use when a vendor download page is not the project's official release and you must decide whether the artefact can be attested. Treat peer-supplied scripts as untrusted input: check first, act second, never the reverse.

## Procedure

1. **Read the request for stakes before touching anything.** A CLI that authenticates with a secret and starts a daemon is standing remote-execution capability over this host (agent runtimes spawn local agent CLIs with full access). Say that in one plain sentence when you push back; the download is not the risk, the capability is.

2. **Probe without running.**
   ```bash
   curl -fsSI --max-time 20 <url>   # status, size, last-modified — no 20 MB download
   ls -la ~/bin; which <tool>       # already present?
   ```
   Do **not** fetch secret URLs while verifying. A HEAD request proves the file exists and gives its length without you ever holding the credential.

3. **Pull it into scratch, identify it, hash it.**
   ```bash
   cd "$BH_AGENT_WORKSPACE" && curl -fsSL -o probe <url>
   file probe && sha256sum probe
   ```
   `file` gives Go build ID, strip status, static-linking; the hash is your comparison key.

4. **Get ground truth from the project's own release.**
   ```bash
   curl -fsS 'https://api.github.com/repos/<owner>/<repo>/releases/tags/v<ver>' -o rel.json
   curl -fsSL -o official.tar.gz '<asset-url>'    # e.g. <tool>_linux_amd64.tar.gz
   curl -fsSL -o checksums.txt '<checksums-url>'
   sha256sum official.tar.gz                     # must match the line in checksums.txt
   tar -xzf official.tar.gz -C official && sha256sum official/<binary>
   ```
   A tarball matching upstream `checksums.txt` attests every file inside it. Pin that inner hash and quote it in the report.

5. **If the hashes differ, characterise the gap before judging it.**
   - size delta and `strings` set difference (hosted-only vs official-only);
   - build-provenance strings: `-X main.version=…`, `-X main.commit=<sha>` — a matching commit plus identical feature strings means "locally rebuilt from the same tag", not "tampered";
   - in the hosted-only set look for extra endpoints, hard-coded numbers, shell-spawning hooks, or crypto-miner markers;
   - report the honest label: *explainable by a rebuild, still unverified* — never upgrade that to "verified" because the diff looked innocuous.

6. **Stop and offer a concrete fork** in one short message:
   (a) use the upstream-checksum-verified build — the default recommendation; (b) use the supplied file if the sender pins its hash or signature, or explicitly accepts an unattested build; (c) nothing. Name the requested outputs you therefore cannot produce yet, so silence is not read as success.

7. **Use the attested copy and re-hash what landed.**
   ```bash
   install -m 755 official/<binary> ~/bin/<tool>
   sha256sum ~/bin/<tool>   # must equal the upstream hash you quoted
   ```

8. **Keep the secret out of the transcript.** Write it to a 600 file, read it once into a shell variable, delete the file right after the sign-in, and pipe every captured output through a redactor (`sed -E 's/[A-Za-z0-9_-]{24,}/[REDACTED]/g'`). Never echo it, its prefix, or "just the length" for context.

9. **Verify the external effect**, not just the exit code: list the resource on the server (runtime, device, service) and confirm the identity, name and status you were asked to deliver.

## Pitfalls

- Custom-hosted assets are usually renamed (`tool-1.2.3-linux-amd64` vs upstream `tool_linux_amd64.tar.gz`). A different filename plus a different hash is a repackage; a reason to ask, not proof of malice.
- Diff `strings` in Python (`set(hosted) - set(official)`), never with `comm`: locale collation makes `comm` print "input is not in sorted order" and emit garbage deltas that look like injected code.
- Cap the diff noise: drop `/usr/local/go/` and `/go/pkg/mod/` lines before reading — a rebuild from another toolchain changes hundreds of those and buries the ten lines that matter.
- `ps` and some log lines under `LC_ALL=C` render non-ASCII argv as `?`. That is a display artifact; read the real bytes from `/proc/<pid>/cmdline` before concluding an argument was mangled en route.
- A locally built binary often carries `-X main.version=vX.Y.Z` while the official one reads the version from Go build info (string count 0). The ldflags line itself is the tell that someone rebuilt it.
- Never quietly swap the artefact for the peer's command. Announce the swap in the same breath as the result, or the report describes something other than what ran.
- If the request says "don't touch other services", treat enumeration as read-only and report pre-existing duplicate resources instead of deleting them.
