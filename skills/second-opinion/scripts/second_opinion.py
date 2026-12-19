#!/usr/bin/env python3
"""Второе мнение: один бриф → несколько моделей разных вендоров параллельно.

Модели друг друга не видят: каждая получает только бриф (+ вложенные файлы).

  second_opinion.py --brief brief.md --out runs/topic-2026-12-09
  second_opinion.py --brief brief.md --include a.py b.diff --models x-ai/grok-4.7,openai/gpt-6.2-astra
  SECOND_OPINION_MODELS="anthropic/claude-fable-5.2,google/gemini-4-neon" second_opinion.py --brief b.md

Пишет в каталог прогона: NN-<model>.md на каждую модель, manifest.json (статус, токены, стоимость,
время, ошибка). Упавшая модель отмечается как FAILED и НЕ заменяется другой.
Код возврата: 0 — ответили все, 5 — ответили не все (см. manifest).
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

API = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODELS = (
    "anthropic/claude-fable-5.2",
    "openai/gpt-6.2-astra",
    "google/gemini-4-neon",
)
MAX_INCLUDE_CHARS = 30_000
MAX_TOTAL_INCLUDE = 120_000


def api_key(cli_key: str = "") -> str:
    if cli_key.strip():
        return cli_key.strip()
    env = Path.home() / ".hermes" / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("OPENROUTER_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit("ОШИБКА: нет ключа OpenRouter: передай --api-key или положи OPENROUTER_API_KEY в env-файл профиля")
    return ""


def build_prompt(brief: str, includes: list[Path]) -> str:
    parts, total = [brief.rstrip()], 0
    for p in includes:
        text = p.read_text(encoding="utf-8", errors="replace")
        if len(text) > MAX_INCLUDE_CHARS:
            cut = text[:MAX_INCLUDE_CHARS]
            total += len(cut)
            if total > MAX_TOTAL_INCLUDE:
                break
            parts.append(f"\n\n=== ФАЙЛ: {p} (обрезан до {MAX_INCLUDE_CHARS} зн.) ===\n{cut}\n... [обрезано]")
        else:
            total += len(text)
            if total > MAX_TOTAL_INCLUDE:
                break
            parts.append(f"\n\n=== ФАЙЛ: {p} ===\n{text}")
    return "\n".join(parts)


def ask(model: str, prompt: str, key: str, timeout: int = 420, max_tokens: int = 6000) -> dict:
    t0 = time.time()
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "usage": {"include": True},
    }
    r = None
    for attempt in range(3):
        try:
            r = requests.post(
                API,
                json=body,
                timeout=timeout,
                headers={
                    "Authorization": f"Bearer {key}",
                    "HTTP-Referer": "https://gureevvector.ru/",
                    "X-Title": "second-opinion",
                },
            )
        except requests.RequestException as e:
            if attempt == 2:
                return {"model": model, "requested": model, "status": "FAILED",
                        "error": f"{type(e).__name__}: {e}", "sec": round(time.time() - t0, 1)}
            time.sleep(3 * (attempt + 1))
            continue
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(4 * (attempt + 1))
            continue
        break
    if r is None:
        return {"model": model, "requested": model, "status": "FAILED",
                "error": "все попытки отклонены провайдером", "sec": round(time.time() - t0, 1)}
    if r.status_code != 200:
        return {"model": model, "requested": model, "status": "FAILED",
                "error": f"HTTP {r.status_code}: {r.text[:300]}", "sec": round(time.time() - t0, 1)}
    j = r.json()
    if j.get("error"):
        return {"model": model, "requested": model, "status": "FAILED",
                "error": json.dumps(j["error"], ensure_ascii=False)[:300], "sec": round(time.time() - t0, 1)}
    choices = j.get("choices") or []
    if not choices or not (choices[0].get("message") or {}).get("content"):
        return {"model": model, "requested": model, "status": "FAILED",
                "error": "пустой ответ", "sec": round(time.time() - t0, 1)}
    text = choices[0]["message"]["content"]
    u = j.get("usage") or {}
    return {
        "model": j.get("model") or model,
        "requested": model,
        "status": "OK",
        "text": text,
        "tokens_in": u.get("prompt_tokens"),
        "tokens_out": u.get("completion_tokens"),
        "cost_usd": u.get("total_cost"),
        "sec": round(time.time() - t0, 1),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True, help="файл брифа")
    ap.add_argument("--out", required=True, help="каталог прогона")
    ap.add_argument("--include", nargs="*", default=[], help="файлы, вложить в бриф")
    ap.add_argument("--models", default=os.environ.get("SECOND_OPINION_MODELS", ""),
                    help="список моделей через запятую")
    ap.add_argument("--timeout", type=int, default=420)
    ap.add_argument("--max-tokens", type=int, default=int(os.environ.get("SECOND_OPINION_MAX_OUT", "6000")))
    ap.add_argument("--api-key", default="", help="ключ OpenRouter (иначе берётся из env-файла профиля)")
    a = ap.parse_args()

    brief = Path(a.brief).read_text(encoding="utf-8")
    includes = [Path(p) for p in a.include]
    missing = [str(p) for p in includes if not p.exists()]
    if missing:
        sys.exit(f"ОШИБКА: нет файлов для --include: {', '.join(missing)}")
    prompt = build_prompt(brief, includes)

    models = [m.strip() for m in a.models.split(",") if m.strip()] or list(DEFAULT_MODELS)
    if len(models) < 2:
        sys.exit("ОШИБКА: нужно минимум 2 модели — одно мнение это не второе мнение")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "brief.md").write_text(brief, encoding="utf-8")
    (out / "prompt.md").write_text(prompt, encoding="utf-8")

    key = api_key(a.api_key)
    with ThreadPoolExecutor(max_workers=len(models)) as pool:
        results = list(pool.map(lambda m: ask(m, prompt, key, a.timeout, a.max_tokens), models))

    manifest = {"started": time.strftime("%Y-%m-%dT%H:%M:%S"), "brief": str(a.brief),
                "prompt_chars": len(prompt), "include": [str(p) for p in includes], "runs": []}
    order = {m: i for i, m in enumerate(models)}
    for i, res in enumerate(sorted(results, key=lambda r: order.get(r.get("requested"), 99)), 1):
        slug = res["requested"].replace("/", "_").replace(":", "-")
        row = {k: v for k, v in res.items() if k != "text"}
        if res["status"] == "OK":
            path = out / f"{i:02d}-{slug}.md"
            path.write_text(f"# {res['model']}\n\n{res['text']}\n", encoding="utf-8")
            row["file"] = str(path)
            row["chars"] = len(res["text"])
        manifest["runs"].append(row)

    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    ok = [r for r in manifest["runs"] if r["status"] == "OK"]
    bad = [r for r in manifest["runs"] if r["status"] != "OK"]
    print(f"Ответили: {len(ok)}/{len(models)}")
    for r in manifest["runs"]:
        if r["status"] == "OK":
            print(f"  OK   {r['requested']:38s} {r.get('chars', 0):>6} зн.  "
                  f"in={r.get('tokens_in')} out={r.get('tokens_out')} ${r.get('cost_usd')} {r['sec']}s → {r['file']}")
        else:
            print(f"  FAIL {r['requested']:38s} {r.get('error')}")
    if bad:
        print(f"\nВНИМАНИЕ: {len(bad)} модел(и) не ответили. Мнений было {len(ok)}, не {len(models)}. "
              "Пиши это в сводке прямо, не подменяй молча.")
    print(f"\nМанифест: {out / 'manifest.json'}")
    return 0 if not bad else 5


if __name__ == "__main__":
    sys.exit(main())
