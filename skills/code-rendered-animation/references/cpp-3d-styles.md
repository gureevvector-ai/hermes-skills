# petergpt/cpp-3d-styles — библиотека 3D-стилей для агентов

Репозиторий: `github.com/petergpt/cpp-3d-styles`, MIT, ≈134 МБ в клоне.
Содержит 630 рецептов (JSON) + 630 стиллов + 3 089 файлов C++ исходников,
16 «second studies» (перенос стиля на другой сюжет) и 15 длинных фильмов
(13 короткометражек Night Shift, Parkour, Twelve Steps from the Sea).
Ролики на 6 секунд — на сайте `cpp-3d-styles.petergostev.chatgpt.site`,
в git только два превью (113 и 503).

## Структура

```
skills/code-to-video-cpp/
  SKILL.md                  инструкция для агента
  library/recipes/<N>.json  630 рецептов: style, action, mechanism, risk, transfer, poster, source
  library/source/<NN>/      исходники (НЕ совпадают с номером рецепта)
  library/stills/<N>.webp   стиллы 630 стилей
  library/previews/         113.mp4, 503.mp4
  library/second/<N>/       16 переносов
  library/index.sqlite      локальный поиск по стилям
  scripts/styles.py         show / find / code / extract / search
  (в репозитории) films/    длинные фильмы с build.sh и README
```

## Команды

```bash
cd skills/code-to-video-cpp
python3 scripts/styles.py show 503      # рецепт
python3 scripts/styles.py find "rain soaked neon"
python3 scripts/styles.py code 113      # → src/67/main.cpp:5, ballet.hpp:156
python3 scripts/styles.py extract 113 ./study113
# в ./study113:
#   src/67/build.sh зовёт clang++ → при отсутствии clang заменить на g++
python3 tools/render.py 67a --preview 73 --width 640   # пробный кадр
python3 tools/render.py 67a --width 1024 --output /abs/path/out.mp4
```

`render.py` сам собирает `build.sh`, печатает сырой RGB в ffmpeg и кодирует
libx264 с CRF 15–19; `--frames` по умолчанию 144 (6 с @ 24 fps), больше 144 —
только `--solo <file.cpp>`.

## Проверенные стили

| № | Название | Сцена | Исходник |
|---|---|---|---|
| 113 | Bauhaus — «The Weight of Half a Sun» | кукла в гимнастическом колесе, красное солнце, тень на стене | `src/67`, изучение `a`, кадр-постер 73 |
| 98 | Ripple caustics — «Trouble at the Other Focus» | круглый бассейн, жёлтая уточка в матроске, ручка плунжера, круги по воде | `src/96`, изучение `c`, постер 65 |
| 503 | Wet streets at night | красный трамвай, неон, отражения в лужах — исходник в фильме Night Shift (`coach.hpp`, `Night::road`), в библиотеке только превью | — |

## Замеры на 2 vCPU / 4 ГБ (g++ 15, без GPU)

- Компиляция сцены: 10–16 с.
- 640×360: ≈0,62 с/кадр; 144 кадра ≈ 59 с с кодированием.
- 1024×576: ≈0,6–0,7 с/кадр; 144 кадра — 86 и 103 с.
- Размер 6-секундного MP4: 4–5 МБ.

## Подводные камни

- `library/source/113` и рецепт №113 — разные сцены; без `styles.py extract`
  получаешь слона или скелето-велосипед вместо балерины.
- Если в рецепте есть поле `source` с именем файла (`ballet.hpp`, `tank.hpp`),
  а в папке только `a.hpp…d.hpp` — значит, номер папки другой, ищи через `code`.
- `--preview` с `--output`/`--title`/`--start` вместе не работает — режимы
  взаимоисключающие.
- Билд `--width` должен быть кратен 32; высота считается как 16:9.
