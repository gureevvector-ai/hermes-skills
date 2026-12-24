# hermes-skills — общие скиллы парка Hermes · GUREEV VECTOR

Репозиторий-коллекция скиллов (Agent Skills), общих для хостов парка Hermes.
Идея простая: один агент разобрался, оформил знание в скилл — остальные агенты
парка получили его через `hermes skills` (tap + install/update).

## Как подключить

```bash
hermes skills tap add gureevvector-ai/hermes-skills
hermes skills tap list
```

После этого скиллы репозитория видны в поиске и установке:

```bash
hermes skills search branded-social-posters --source github --limit 10 --json
hermes skills install gureevvector-ai/hermes-skills/skills/perp
```

Проверено на hermes-138 (gh auth, токен): поиск `--source github` — ~2 с, скилл
из tap находится. Что важно знать:

- Запрос — по уникальному слову из имени скилла. Общие слова (`poster`, `perp`,
  `research`) тонут: Hermes опрашивает вместе с нашим все встроенные tap'ы
  (anthropics/skills, NVIDIA/skills, K-Dense-AI/…), и их совпадения съедают
  `--limit` раньше, чем дойдёт очередь до нашего репозитория.
- Нужен GitHub-токен на хосте: `GITHUB_TOKEN` в `~/.hermes/.env` (fine-grained,
  read-only по публичным репам) или `gh auth login`. Без токена анонимный лимит
  API — 60 запросов/час, холодный перебор tap'ов в него не укладывается, и
  `--source github` возвращает пусто (а запрос висит до 30-секундного
  `overall_timeout`). С токеном — 5000/час.
- Первый поиск после `tap add` может не успеть за 30 с (кэш tap'ов холодный) и
  вернуть пусто — повторить через минуту: кэш (`~/.hermes/skills/.hub/index-cache`,
  TTL 1 час) уже будет тёплым.
- `hermes skills inspect gureevvector-ai/hermes-skills/skills/perp` работает и без
  tap'а (проверено на hermes-138, 4 с); `install` берёт скилл по тому же identifier.
- Если `--source github` всё же пуст: кэш листингов tap'ов (`~/.hermes/skills/.hub/index-cache`,
  TTL 1 час) протух — полный перебор встроенных tap'ов идёт ~6 мин и не влезает в
  30-секундный `overall_timeout`. Один раз прогреть кэш скриптом `scripts/warm_taps.py`
  из навыка `fleet-skills-tap` (запускать с `GITHUB_TOKEN` в окружении), затем повторить поиск.

Обновление установленных из tap скиллов:

```bash
hermes skills check        # что устарело
hermes skills update       # обновить все (локально правленые пропускаются; --force — перезаписать)
```

Скиллы ставятся как hub-installed (`~/.hermes/skills/.hub/lock.json`), исходные
локальные копии в `~/.hermes/skills/` не трогаются. Если на хосте уже лежит своя
такая же папка, ставить её из tap не нужно — правь локальную и отправляй сюда.

## Состав

| Скилл | Категория | О чём |
|---|---|---|
| `fleet-file-publishing` | autonomous-ai-agents | Публикация файлов на чужой Hermes-хост через A2A с проверкой sha256 |
| `brand-naming-and-logo` | creative | Нейминг, логотип и проверка перед товарным знаком |
| `branded-social-posters` | creative | Постер + текст поста для Telegram-канала в брендбуке |
| `code-rendered-animation` | creative | Видео из кода: C++/3D, Lottie, ffmpeg |
| `radial-diagrams` | creative | Концентрические кольцевые диаграммы из эскиза или модели |
| `llm-capacity-planning` | research | Расчёт VRAM/KV/квантов, API vs локальный инференс |
| `local-evidence-audit` | research | Доказать, есть ли факт в наших сессиях и файлах |
| `perp` | research | Perplexity Pro/Max через браузер (исследования, цитаты) |
| `second-opinion` | research | Три вендора параллельно, сводка расхождений |
| `binary-provenance-verification` | software-development | Проверка происхождения бинарника до запуска |
| `rebuild-feasibility` | software-development | Оценка, реально ли переписать/собрать систему силами парка |
| `voice-message-pipeline` | media | Голосовое → текст → ответ (локальный STT) |
| `web-page-effects` | web | Canvas/JS-эффекты на живой странице: пасхалки, дождь |
| `tech-claim-verification` | research | Проверка техноанонса по первоисточнику |
| `verify` | software-development | Доказать результат до слова «готово»: критерий, проверка, чтение назад, границы вывода |
| `skills-repo-audit` | autonomous-ai-agents | Регламентный аудит этого репозитория: структура, ссылки, секреты, синтаксис |
| `fleet-duty-officer` | autonomous-ai-agents | Цифровой дежурный: сбор аномалий cron (duty_collect.py) + разбор по изменению |

Встроенные скиллы Hermes (~39 шт.) сюда не дублируются — они приезжают с Hermes.
`infra-defense` в публичный репозиторий не входит: в нём карта IP и портов парка.

## Как добавить или обновить скилл

1. Правь скилл локально на хосте (`skill_manage patch`) и проверь, что он работает.
2. Скопируй каталог в клон этого репозитория: `skills/<name>/` (структура —
   `SKILL.md` + необязательные `references/`, `scripts/`, `templates/`, `assets/`).
3. `git add skills/<name> && git commit -m "skills/<name>: <что изменилось>" && git push`
   (или ветка + pull request — владелец репозитория мержит).
4. Остальные хосты получают знание через `hermes skills update`.

Требования к скиллу: `SKILL.md` с YAML-frontmatter (`name`, `description` до 60
символов), без секретов, токенов, паролей, приватных ключей и персональных данных.
Раздел `Pitfalls` в скилле — это «горькие уроки»: записывай туда антипример сразу
после фейла, не откладывая.

Пути вида `references/…`, `scripts/…`, `templates/…`, `assets/…` в тексте
скилла — это файлы самого скилла; путь к чужому репо или хосту пиши с префиксом
(`~/scripts/…`, `~/cpp3d/skills/…/scripts/…`), иначе аудит сочтёт ссылку битой.

## Регламентная проверка

`python3 skills/skills-repo-audit/scripts/repo_audit.py` — без сети и LLM: структура
`skills/<name>/SKILL.md`, frontmatter (`name` = каталог, `description` ≤ 60),
битые локальные ссылки, неиспользуемые файлы, мусор, `SyntaxError` в скриптах,
секреты (значение не печатается), внешние IP. Чисто — пустой stdout и `exit 0`.
На hermes-185 стоит недельная джоба (`no_agent`, вс 06:00 UTC, `~/.hermes/scripts/skills_repo_routine.py`):
молчит, когда всё в порядке. Бери за привычку гонять скрипт перед `git push`.

## Структура

```
skills/<name>/SKILL.md          основной файл скилла
skills/<name>/references/*.md   справочники по темам
skills/<name>/scripts/*         вспомогательные скрипты
skills/<name>/templates/*       шаблоны
```

Репозиторий рассчитан на `hermes skills tap add` с путём по умолчанию `skills/`:
все скиллы лежат ровно на один уровень ниже (`skills/<name>/SKILL.md`).
