# gureevvector.ru — карта сайта и правила правок

Пир-владелец: `hermes-193` (A2A :9904); SSH на веб-хост с нашей машины
не проходит, всё делается через A2A.

## Устройство

- Домен `https://gureevvector.ru/`: nginx 443 (Let's Encrypt) проксирует `/` на
  `uvicorn app.main:app` на 127.0.0.1:8088 — юнит `gv-orchestrator.service`
  (`~/.config/systemd/user/`), код `/home/hermes/projects/gv-orchestrator/{backend,web,artifacts}`,
  секреты `~/.secrets/gv-orchestrator.env`.
- **Сборки нет:** `FileResponse`/`StaticFiles` читают HTML и статику с диска на
  каждый запрос — правка в `web/` видна со следующего curl, nginx и сервис
  перезапускать не надо. Рестарт (`systemctl --user restart gv-orchestrator.service`)
  нужен только после правки `backend/app/main.py` (маршруты).
- **Главная — `web/site.html`** (маршрут `GET /`); `index.html` в корне нет.
  Остальные: `assistent.html`, `brand.html`, `components.html`, `privacy.html`,
  `projects.html`, `tatyana.html`, `terms.html`, кейсы в `web/projects/`.
- Статика: `web/static/site/{styles.css,script.js,assets/}`, бренд —
  `web/static/brand/` (SVG-эталон v3.1.1, шрифты). В шапке логотип —
  `img.wordmark-logo` внутри `a.wordmark`.
- **CSP:** `default-src 'self'; script-src 'self'; img-src 'self' data:; ...` —
  только внешние файлы с того же домена; инлайновый `<script>` с кодом не
  выполнится (JSON-LD `type="application/ld+json"` можно).
- Скрипты подключаются в `<head>`: `<script src="/static/site/script.js" defer></script>`;
  новый файл — следующей строкой с версией в query для сброса кэша:
  `<script src="/static/site/<name>.js?v=<YYYYMMDD>-<slug>" defer></script>`.
- Права: `web/` и `artifacts/` принадлежат `hermes` — запись без sudo; конфиг nginx только чтение.
- Бэкап по правилам проекта: `artifacts/<YYYY-MM-DD>/<task>/<file>.before` (не рядом в `web/`).
- Публичные страницы перечислены в `ПУБЛИЧНЫЕ_СТРАНИЦЫ` (`backend/app/main.py`).
  `GV_ANTIPARSING=true` даёт `X-Robots-Tag: noindex` на всё — не пугаться.
  Аварийное «сайт выключен» — `GV_SITE_OFF=true` (`tools/publish.py on|off|status`).

## Правка: рецепт

1. Скачать живой HTML (`requests.get('https://gureevvector.ru/')`) и найти
   нужный селектор/строку; локальная копия `web/site.html` может быть длинной
   одной строкой — сверять по подстроке, а не по строкам.
2. Отправить пиру задание (см. `fleet-file-publishing`): бэкап → файл
   (для JS/CSS — `gzip | base64 -w0` в том же сообщении, 4–8 КБ проходят
   целиком, sha256 в задании) → патч HTML одной вставкой → отчёт с sha.
3. Сверить у себя: тег в живом HTML, `sha256` отданного `/static/...` равен
   локальному, размер HTML изменился ровно на длину строки.
4. Проверка поведения — попросить пира прогнать в headless Chromium: элемент
   появился, исчез по таймеру, `console.error` = 0.

## Правка текстов и позиционирования («сущности»)

- **Сначала уточнить, какая «сущность» имеется в виду.** В проекте это и
  глоссарий/онтология (`docs/glossary.md`, `data/glossary.json`,
  `data/ontology.json`), и тексты страниц, и JSON-LD. Один вопрос с вариантами
  до правок дешевле, чем переписать не то.
- **Инвентаризация по доменам до правки.** Пройти по всем сайтам парка
  (gureevvector.ru, pay., course., demo., gisp., harness., ontology.) и
  посчитать вхождения «Ассистент»; если продукт есть только на одном — править
  только его и так и сказать. Список `server_name` брать у пира, не по памяти.
- **Замены — точными парами old→new**, каждая строка должна встречаться ровно
  один раз; просить у пира отчёт «сделано / не найдено» по каждой паре, бэкапы
  в `artifacts/<дата>/<task>/{site,assistent}.html.before`.
- **Править синхронно meta description, og:description и JSON-LD description** —
  иначе сущность в разметке остаётся старой. После правки: `json.loads` по
  JSON-LD, на живой странице новые строки есть, старых нет.
- **Позиционирование «Ассистента-референта» (решение владельца):** почта и
  календарь — не ядро, а точки входа (их бесплатно закрывают агенты вендоров);
  ядро — свой контур и данные, проверка по источникам и цитаты, нормативка и
  регламенты, отсутствие привязки к аккаунту вендора, подпись за человеком.
  Любой новый текст о продукте должен это отражать.

## Что уже установлено

- `web/static/site/matrix.js` — пасхалка «Матрица» на главной: слово `matrix`
  или тройной клик по `a.wordmark` накрывают экран canvas-дождём, из глифов
  проявляется логотип и осыпается; 3 с, `prefers-reduced-motion` — отключено.
  См. `web-page-effects`.
