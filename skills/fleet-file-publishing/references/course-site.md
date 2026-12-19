# course.gureev-vector.ru — статический учебный сайт

Владелец — пир `hermes-129` (A2A :9905). На `hermes-193` лежит **устаревшая** копия
(`/srv/course`, index.html 43 689 Б) — не её править. Корень спрашивать у пира
(`nginx -T | grep -A3 course.gureev-vector.ru`): `root /srv/gv-course` на hermes-129.

## Устройство

- Один файл `/srv/gv-course/index.html` (~109 КБ): все стили инлайном в
  `<head><style>`, сборки нет, правка видна со следующего запроса.
- Статика: `assets/brand/…` (MASTER.svg, ICON_SQUARE.svg, Inter/JetBrains Mono
  woff2), `assets/pay.js`, `assets/gv-connector-1.0.0.zip`. Всего ~24 файла.
- Рядом с `index.html` лежат бэкапы `index.html.bak-<YYYYMMDD-HHMMSS>` — не удалять.
- Каркас страницы: `<header class="course-top">` (иконка → gureevvector.ru,
  `.course-back` «На главную») → `<section class="course-hero">` (MASTER.svg,
  `.kicker` «GUREEV VECTOR · учебный контур», `<h1>`, `.sub`, `nav.toc`) →
  `<main class="wrap">` → секции → `<footer class="wrap course-footer">`
  (2 строки: «внутренний материал» + юридические заявления о ТЗ).
- Секции: `<section id="mN" class="module">` → `.mhead` (`.badge` + `<h2>`)
  → `.lead` → `<details class="lesson"><summary><span class="num">N.1</span>…`
  → практика `.prac` с `ul.accept` → `<details class="check">`; тест — `.quiz`
  с `<details class="q" data-answer="b">` и радиокнопками `.opt`, кнопка `#check`
  и `#score`; глоссарий — `dl.gloss` с `div.term`.
- Подстраницы — каталоги: `/srv/gv-course/<slug>/index.html` отдаётся как
  `/<slug>/`; `/<slug>` без слэша nginx сам отдаёт 301 на `/<slug>/` — это норма.

## Новая страница на сайте (рецепт)

1. Скачать живой index.html (`requests.get('https://course.gureev-vector.ru/')`),
   вырезать `<head>` целиком — в нём весь `<style>`; новая страница получает тот же
   вид. Поменять `<title>`.
2. **В подпапке относительные `assets/…` не работают** — в новом файле пути к
   бренду и шрифтам переписать на абсолютные: `/assets/brand/…`.
3. Собрать body по каркасу выше. Локально: `html.parser`-валидатор (незакрытые
   теги; `</main>` не забыть перед футером), `sha256sum`, размер.
4. Ссылка с главной: в `/srv/gv-course/index.html` одна вставка после
   `<a class="course-back" href="https://gureevvector.ru/">На главную</a>`:
   `<a class="course-back" href="/<slug>/">…</a>`; бэкап
   `index.html.bak-<stamp>`; проверить `count('/<slug>/') == 1` (пир мог вставить
   её в прерванной попытке — тогда вторую не лепить).
5. Передача: `gzip -9 | base64 -w0` → A2A-чанки по ~5 КБ (`cat > /tmp/x.b64
   <<'B64EOF'` для первого, `cat >>` для остальных), последним сообщением —
   `base64 -d | gunzip | sha256sum` (сверить до записи), `mkdir -p`, бэкап,
   `install -m 644 … <slug>/index.html`, вставка ссылки, `curl -sI` → 200 и sha тела.
6. Сверка снаружи: `GET https://course.gureev-vector.ru/<slug>/` → 200, sha тела =
   локальному; главная содержит ссылку; `/assets/brand/…` отдают 200 (абсолютные
   пути).

## Курс «по эталону»

Когда владелец даёт чужой курс как эталон («сделай на русском») — сначала взять
официальные факты (число модулей, длительность, формат и порог экзамена) из
первоисточника, затем написать свой текст по тем же темам на своём стеке, с
таблицей «эталон → что у нас» и пометкой, какие цифры взяты из сторонних
разборов. Видео и слайды эталона не переводить и не копировать.
