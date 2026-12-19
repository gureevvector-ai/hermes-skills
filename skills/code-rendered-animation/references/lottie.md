# diffusionstudio/lottie — text-to-lottie

`github.com/diffusionstudio/lottie`, MIT, ≈5,9 тыс. звёзд. Навык для
claude code / codex / любого агента с Agent Skills: агент пишет **Lottie JSON**
(векторная анимация), а не пиксели.

## Установка и запуск

```bash
npx skills add diffusionstudio/lottie
```

Внутри: `skills/text-to-lottie/SKILL.md` (тонкая инструкция) + `references/`
(player-contract, lottie-spec-map, recipe-logo, recipe-typography,
recipe-lower-thirds, recipe-loaders-icons, recipe-ui-microinteractions,
motion-taste, design-taste) + evals. Игрок — Vite-приложение (SolidJS +
canvaskit-wasm, т.е. Skottie): сцена берётся из
`public/projects/<project>/<scene>/lottie.json` и обновляется на лету;
в браузере есть Properties с слотами и Export.

Требуется Node (на хосте было v24 / npm 11). Браузера на сервере нет — кадры
рендерит Skottie из `canvaskit-wasm/full` в Node: `scripts/render_lottie.js`,
подробности и грабли в `references/lottie-svg-logo.md`. В Telegram Lottie не
проигрывается — нужен MP4/WebM.

## Что такое Lottie и Skottie Slots

- Lottie/Bodymovin — JSON: ключевые кадры, формы, тайминги; килобайты вместо
  видео, масштабируется без потерь; играется в браузере (lottie-web), в
  мобильных приложениях (React Native Skia), импортируется в After Effects.
- Skottie — рендерер Lottie от Skia (движок Chrome/Android).
- Слоты — редактируемые параметры сцены (цвет, толщина штриха, градиент,
  текст), которые пользователь крутит в панели Properties без правки JSON.

## Приёмы из README (работают лучше на практике)

1. Давать агенту конкретные ассеты: SVG-логотип, скриншот, реальные данные.
2. Писать на языке моушн-дизайна: ease-in/out, trim-path, camera push.
3. Просить контролы явно — по умолчанию агент экспонирует только фон.
4. Указывать FPS и число кадров словами (например, 150 кадров, 30 fps).

## Оговорки

- Проект живой, но без обновлений с июля 2026 — формат Lottie стабильный,
  новых фич ждать не стоит.
- Хорошая ниша — веб/CRM: лоадеры, состояния кнопок, микроанимации, логотипы.
  Для фотореалистичного кино не подходит.
- Примеры, которые агент реально выдал в демо: 350 свечей в 150 кадрах,
  логотип Spotify с trim-path и слотами цвета/ширины, путь «hello» с градиентом.
