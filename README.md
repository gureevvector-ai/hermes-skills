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
hermes skills search perp --source github          # любое слово из имени/описания
hermes skills search "" --source github --json     # все скиллы источника
hermes skills install gureevvector-ai/hermes-skills/skills/perp
```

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

## Структура

```
skills/<name>/SKILL.md          основной файл скилла
skills/<name>/references/*.md   справочники по темам
skills/<name>/scripts/*         вспомогательные скрипты
skills/<name>/templates/*       шаблоны
```

Репозиторий рассчитан на `hermes skills tap add` с путём по умолчанию `skills/`:
все скиллы лежат ровно на один уровень ниже (`skills/<name>/SKILL.md`).
