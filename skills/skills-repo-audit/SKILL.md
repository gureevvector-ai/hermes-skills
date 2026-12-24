---
name: skills-repo-audit
description: "Audit hermes-skills repo: structure, links, secrets."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [skills, fleet, audit, repo, routine, watchdog]
    category: autonomous-ai-agents
    related_skills: [fleet-skills-tap, verify]
---

# Регламентный аудит репозитория общих скиллов

Один скрипт проверяет `gureevvector-ai/hermes-skills` (клон `~/work/hermes-skills`)
без сети и без LLM: структура, frontmatter, битые пути, неиспользуемые файлы,
мусор, синтаксис python-скриптов, секреты, внешние IP. Чисто — молчит.

## When to Use

- Недельная регламентная джоба (cron, `no_agent`, воскресенье).
- Перед `git push` в репозиторий скиллов и после добавления нового скилла.
- «Проверь, что в общем репо скиллов всё живо».

## Что проверяет

| Уровень | Что |
|---|---|
| ERROR | нет `skills/<name>/SKILL.md`; имя во frontmatter ≠ имя каталога; нет `description` или он длиннее 60 символов; нет frontmatter; битая ссылка на `references/…`, `scripts/…`, `templates/…`, `assets/…`; `SyntaxError` в `scripts/*.py`; секрет (GitHub/Slack/OpenAI-ключ, приватный ключ, Telegram-токен) в текстовом файле |
| WARN | нет `version`; файл в `references/`/`scripts/`/`templates/`/`assets/` не упомянут в тексте скилла; мусор (`__pycache__`, `*.pyc`, `.DS_Store`), файл больше 2 МБ; внешний IP вне документационных диапазонов (в репо не должно быть карты парка); скилл без раздела о проверках/граблях (`Pitfall`, `Проверк`, `verify`) |

Значения секретов в вывод не печатаются — только тип и `файл:строка`.

## Запуск

```bash
AUDIT=$(ls ~/.hermes/skills/*/skills-repo-audit/scripts/repo_audit.py \
            ~/.hermes/skills/skills-repo-audit/scripts/repo_audit.py 2>/dev/null | head -1)
python3 "$AUDIT"                      # репо ищется: $HERMES_SKILLS_REPO, ~/work/hermes-skills, ~/hermes-skills
python3 "$AUDIT" --repo /path/to/checkout
python3 "$AUDIT" --json               # машинный вывод (всегда, даже когда чисто)
```

Семантика вывода: **пустой stdout и exit 0 — чисто** (тихий watchdog);
есть ERROR → строки `ERROR <skill>: …` и exit 1; только WARN → строки `WARN …`
и exit 0. Первая строка при находках: `skills-repo-audit: skills=N errors=N warnings=N`.

## Cron

Обёртка `~/.hermes/scripts/skills_repo_routine.py` находит скрипт скилла
по обоим раскладкам (`~/.hermes/skills/<name>/scripts/…` после hub-install и
`~/.hermes/skills/*/<name>/scripts/…` у локальной копии) и запускает его через
`runpy.run_path`. Джоба: `no_agent: true`, `deliver: telegram:<chat_id владельца>`,
расписание `0 6 * * 0`. Если клона репозитория на хосте нет — одна строка
`skills-repo-audit: repo not found …` (это сигнал, а не молчание).

## Pitfalls

- В репо есть публичные IP только в примерах — документационные диапазоны
  (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24) не флагуются; настоящий
  адрес хоста в публичном репо — всегда ошибка.
- Шаблоны ссылок с `<name>`, `*`, `{…}` и пути из `~/…` — не ссылки на файлы,
  скрипт их пропускает; не «чинить» их.
- Скрипт не делает `subprocess` и не ходит в сеть: синтаксис проверяется
  через `compile()`, а не `py_compile` — сканер скиллов пропускает скилл без
  `--force`.
- Клон репозитория может быть только на одном хосте парка (сейчас 185):
  на остальных джобу не заводить, иначе каждое воскресенье будет «repo not found».
