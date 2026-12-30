# Hermes Skills · GUREEV VECTOR

Набор навыков для совместной работы человека и ИИ в Hermes Agent. Автор ставит задачу и выбирает результат. Агент помогает сравнивать источники, собирать материалы и проверять макеты.

Например, при подготовке [постера](skills/branded-social-posters/SKILL.md) автор определяет, что важно сказать аудитории. Агент проверяет числа в тексте, предлагает композицию и показывает макет. Автор сверяет данные с источником и решает, что публиковать.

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

Если навык не находится, проверьте список подключённых коллекций и повторите поиск по точному имени после обновления кэша. Команда `hermes skills inspect gureevvector-ai/hermes-skills/skills/perp` покажет описание до установки.

```bash
hermes skills check
hermes skills update
```

## Состав

| Скилл | Категория | О чём |
|---|---|---|
| `agent-ensemble` | autonomous-ai-agents | Разделение задачи между исполнителями и проверяющими |
| `fleet-skills-tap` | autonomous-ai-agents | Подключение коллекции и обновление кэша навыков |
| `cpp-3d-styles-kb` | creative | Связи между стилями и примерами трёхмерных сцен |
| `fleet-file-publishing` | autonomous-ai-agents | Проверка целостности файлов при публикации |
| `brand-naming-and-logo` | creative | Нейминг, логотип и проверка перед товарным знаком |
| `branded-social-posters` | creative | Постер + текст поста для Telegram-канала в брендбуке |
| `code-rendered-animation` | creative | Видео из кода: C++/3D, Lottie, ffmpeg |
| `radial-diagrams` | creative | Концентрические кольцевые диаграммы из эскиза или модели |
| `llm-capacity-planning` | research | Расчёт VRAM/KV/квантов, API vs локальный инференс |
| `local-evidence-audit` | research | Доказать, есть ли факт в наших сессиях и файлах |
| `perp` | research | Perplexity Pro/Max через браузер (исследования, цитаты) |
| `second-opinion` | research | Три вендора параллельно, сводка расхождений |
| `binary-provenance-verification` | software-development | Проверка происхождения бинарника до запуска |
| `rebuild-feasibility` | software-development | Оценка трудоёмкости пересборки системы |
| `voice-message-pipeline` | media | Голосовое → текст → ответ (локальный STT) |
| `web-page-effects` | web | Canvas/JS-эффекты на живой странице: пасхалки, дождь |
| `tech-claim-verification` | research | Проверка техноанонса по первоисточнику |
| `verify` | software-development | Доказать результат до слова «готово»: критерий, проверка, чтение назад, границы вывода |
| `skills-repo-audit` | autonomous-ai-agents | Регламентный аудит этого репозитория: структура, ссылки, секреты, синтаксис |
| `fleet-duty-officer` | autonomous-ai-agents | Цифровой дежурный: сбор аномалий cron (duty_collect.py) + разбор по изменению |

## Как предложить изменение

1. Создайте или обновите каталог `skills/<name>/`. В начале `SKILL.md` укажите имя каталога в поле `name` и краткое описание в поле `description` (до 60 символов).
2. Проверьте навык на примере. Добавьте в раздел `Pitfalls` ошибку, которую он помогает обнаружить. Проверьте пути к файлам и удалите из примеров персональные данные и сведения о закрытых системах.
3. Запустите локальную проверку `python3 skills/skills-repo-audit/scripts/repo_audit.py`. Она проверяет структуру, ссылки и синтаксис скриптов. Просмотрите изменения и откройте pull request.

## Структура

```
skills/<name>/SKILL.md          основной файл скилла
skills/<name>/references/*.md   справочники по темам
skills/<name>/scripts/*         вспомогательные скрипты
skills/<name>/templates/*       шаблоны
```

Репозиторий рассчитан на `hermes skills tap add` с путём по умолчанию `skills/`:
все скиллы лежат ровно на один уровень ниже (`skills/<name>/SKILL.md`).
