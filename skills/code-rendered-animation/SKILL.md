---
name: code-rendered-animation
description: "Render video from code: C++ 3D styles, Lottie, ffmpeg."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [animation, video, render, cpp, lottie, agent-skills, cpu, ffmpeg]
    category: creative
    related_skills: [manim-video, ascii-video, tech-claim-verification]
---

# Code-Rendered Animation

Клип делается не нейросетью, а программой: агент выбирает рецепт стиля или
пишет рендерер, кадры считает код, ffmpeg собирает MP4. Результат
детерминированный и редактируемый: можно поправить тайминг камеры, не
перегенерируя всю сцену. Работает на CPU — GPU не требуется.

## When to Use

- Прислали репозиторий или навык «анимация кодом» (C++ 3D styles, Lottie
  text-to-lottie, движок, написанный моделью) и просят проверить или отрендерить.
- Нужен короткий клип, где важна точность геометрии или физики (оптика, вода,
  свет), а не «красивая картинка».
- Просят снять пробу со стиля и прислать ролик в чат: цель — реальный файл,
  а не пересказ README.

## Два семейства

| Семейство | Что это | Где детали |
|---|---|---|
| 3D-рендерер на C++ (сырой RGB в stdout → ffmpeg) | фотореализм и физика: оптика, вода, материалы, камера | `references/cpp-3d-styles.md` |
| Lottie (JSON + Skottie/lottie-web) | векторный UI: логотипы, лоадеры, титры, микровзаимодействия | `references/lottie.md` |

Третье, что встречается: движок, который модель написала под конкретную сцену
(Astra/CUDA-демо). Подхода это не меняет — кадры считаются кодом; проверять
надо только, что это действительно 3D, а не нейровидео, и что «реальное время»
не приписано по ролику.

## Procedure — C++ 3D styles

1. `git clone --depth 1 https://github.com/petergpt/cpp-3d-styles.git ~/cpp3d` (≈134 МБ).
2. **Найти исходник по номеру стиля через библиотеку, а не по имени папки:**
   `python3 ~/cpp3d/skills/code-to-video-cpp/scripts/styles.py code 113` → `src/67/main.cpp:5`
   и `python3 ~/cpp3d/skills/code-to-video-cpp/scripts/styles.py extract 113 ./study`.
   (Скрипт `styles.py` лежит в подпапке репозитория `~/cpp3d`.) Номер рецепта и папка в
   `library/source/` не совпадают (113 → `src/67`), поэтому прямой запуск
   `library/source/113` рендерит чужую сцену.
3. Сборка: `build.sh` зовёт `clang++`. Если clang нет, заменить на `g++`
   (g++ 15 собирает `-std=c++20` без правок).
4. Пробный кадр до полного рендера: `python3 tools/render.py 67a --preview 73 --width 640`
   и сверить кадр с описанием рецепта (не с названием папки).
5. Рендер: `python3 tools/render.py 67a --width 1024 --output /abs/out.mp4` —
   по умолчанию 144 кадра = 6 с при 24 fps, ffmpeg вызывает сам скрипт.
6. Проверить: `ffprobe` (длительность, размер, число кадров) и отправить
   `MEDIA:<абсолютный путь>`.

Готовый скрипт всей цепочки: `scripts/render_cpp_style.sh <номер> <out.mp4> [ширина]`.

## Pitfalls

- **Номер стиля ≠ папка исходника.** `library/source/<N>` — не тот исходник;
  работает только `styles.py extract <N>` / `code <N>`, и у одной папки бывает
  несколько изучений `a..d` — нужная буква видна в `code`/`run.sh`.
- **Рендерер пишет сырой RGB24 в stdout**, а не файл: без пайпа в ffmpeg
  получишь бинарный мусор. `tools/render.py` уже делает пайп и кодирование.
- **Тайминги на 2 vCPU / 4 ГБ:** 640×360 ≈ 0,4 с/кадр, 1024×576 ≈ 0,6–0,7 с/кадр;
  6-секундный клип — 1,5–2 минуты. 1024 — дефолт для «основного» ролика.
- **Глубже 144 кадров** — только через `--solo` со своим `main`; штатные
  изучения жёстко ограничены 0…143.
- **В репозитории нет всех видео.** Там стиллы, исходники и два превью (113 и 503);
  630 шестисекундных роликов живут на сайте — не обещать их в клоне.
- **Lottie не проигрывается в Telegram** — для канала нужен рендер в MP4/WebM/GIF.
- **Skottie есть только в `canvaskit-wasm/full`** (`require('canvaskit-wasm/full')`,
  экспорт `{default: init}`): в обычной сборке `CK.Skottie === undefined`, поэтому
  кадры рендерятся через `scripts/render_lottie.js`, а не через браузер.
- **Анимация логотипа из брендбука** — по `references/lottie-svg-logo.md`: пути
  MASTER.svg → Lottie `sh` (evenodd `r:2`) → маска-шторка с растушёвкой (`f`),
  жёсткий край бракуется; по буквам разрезать
  нельзя, если SVG — один путь на весь лок-ап.
- **Не запускать чужие `install.sh` / `npx` без чтения.** Здесь сборка из
  исходников, но репозитории с «одной командой установки» проверять глазами.

## References

| Файл | Содержимое |
|---|---|
| `references/cpp-3d-styles.md` | структура библиотеки, команды, замеры, примеры стилей |
| `references/lottie.md` | text-to-lottie: установка, плеер, слоты, ограничения |
| `references/lottie-svg-logo.md` | Lottie из SVG-логотипа: path→shape, маска-шторка, рендер Skottie в Node |
| `scripts/render_lottie.js` | Lottie JSON → PNG-кадры через canvaskit-wasm (Skottie), без браузера |
