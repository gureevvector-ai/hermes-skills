---
name: cpp-3d-styles-kb
description: "Use when working with cpp-3d-styles: ontology graph."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [cpp, 3d, animation, ontology, graph, cpp-3d-styles]
    category: creative
    related_skills: [code-rendered-animation]
---

# cpp-3d-styles KB — навигация по графу примеров

## When to Use

Когда нужен любой пример, шот, стиль или техника из `github.com/petergpt/cpp-3d-styles` —
смотреть сначала сюда, а не в дерево файлов: подобрать стиль по описанию, найти фильм/шот
с исходниками, выяснить, в какой папке лежит C++ и с какой функции начинать.

## Где что лежит

- Скилл (переносимый текст + скрипты): `~/.hermes/skills/.../cpp-3d-styles-kb/scripts/{build,kb,update}.py`
- Клон репозитория: `~/cpp3d` (публичный, токен не нужен)
- База (у каждого хоста своя, SQLite + JSON): `~/cpp3d-kb` — `graph.sqlite`, `graph.json`,
  `ontology.md`, `state.json`, `updates/` (`CPP3D_KB` переопределяет путь)
- Если на хосте базы нет — восстановить:
  `git clone --depth 1 https://github.com/petergpt/cpp-3d-styles.git ~/cpp3d`,
  `python3 <skill>/scripts/build.py` (6 с, 141 МБ клона + 16 МБ базы)

## Команды (`scripts/kb.py`, читает только `graph.sqlite`)

Скрипты живут в каталоге скилла; путь к `kb.py`:
`KBQ=$(ls ~/.hermes/skills/*/cpp-3d-styles-kb/scripts/kb.py ~/.hermes/skills/cpp-3d-styles-kb/scripts/kb.py 2>/dev/null | head -1)`

```bash
python3 "$KBQ" find "rain soaked neon reflection" --type style   # FTS по стилям/шотам/тегам; RU→EN словарь встроен
python3 "$KBQ" show 503          # карточка стиля: описание, entry.start, unit, соседи по папке, second take
python3 "$KBQ" facet light       # значения фасета; --value Night — все стили с этим светом
python3 "$KBQ" near 113          # visual.near + похожие по фасетам/тегам (общая техника)
python3 "$KBQ" path 503 113      # путь по графу
python3 "$KBQ" films             # 16 фильмов; film ns-08 — шоты; film twelve-steps | sora | parkour
python3 "$KBQ" shot ns-08 07     # шот: папка кода, кадры, действие; shot twelve 03 / shot sora coffee
python3 "$KBQ" symbol expose --limit 40   # функции C++: файл:строка (приблизительно, regex)
python3 "$KBQ" stats
```

Полезные ключи: `style:<N>`, `unit:<dir>`, `film:ns-08|film:sora|film:twelve-steps|film:parkour`,
`shot:ns-08:07|shot:sora:coffee|shot:twelve:03`, `series:<key>`, `second:<N>`, `facet:<kind>/<value>`.

## Маршрут работы

1. `kb.py find` (2–4 слова про материал/свет/движение) → 1–3 кандидата; при желании `kb.py near N`
   или `kb.py facet` для фильтра.
2. `kb.py show N` → `entry.start` (файл:строка) и `unit` (папка C++).
3. Код: `python3 ~/cpp3d/styles.py code N` и `extract N ./study` (читает `library/recipes` и
   `library/source`; **номер стиля ≠ папка исходника**: 503 → `source/126c`, 113 → `source/67`).
4. Рендер и подводные камни — в скилле `code-rendered-animation` (его файлы
   `skills/code-rendered-animation/references/cpp-3d-styles.md` и
   `skills/code-rendered-animation/scripts/render_cpp_style.sh`).

## Подводные камни

- `graph.sqlite` нужно пересобирать после обновления репозитория: `python3 ~/.hermes/skills/.../cpp-3d-styles-kb/scripts/update.py`
  (или `build.py`), иначе индексы отстают от `~/cpp3d`.
- `kb.py symbol` — эвристика (regex по определениям), не парсер: возможны шум и пропуски;
  для точной карты — `entry` стиля и README шота.
- Шоты Night Shift нумеруются с ведущими нулями и бывают `100..102`; ключ шота — `shot:ns-<фильм>:<id>`.
- Фасетных значений и тегов тысячи; `kb.py facet` — список, потом `--value`.
- `update.py` без `--verbose` молчит, когда изменений нет (так устроена крон-джоба).

## Автообновление (на каждом хосте своё)

Еженедельно Hermes cron job `cpp-3d-styles weekly update` (`no_agent`, wrapper
`~/.hermes/scripts/cpp3d_kb_update.py`, который находит `scripts/update.py` скилла сам):
`git fetch` → при новом `origin/main` `merge --ff-only` → `build.py` → отчёт в свой чат
(новые коммиты, дельта узлов, новые стили/фильмы/шоты) и в `~/cpp3d-kb/updates/latest.md`.
Накат на новом хосте: `git clone --depth 1 https://github.com/petergpt/cpp-3d-styles.git ~/cpp3d` →
`python3 <skill>/scripts/build.py` → файл-обёртка → cron `every monday 9am`, timezone Europe/Moscow.
