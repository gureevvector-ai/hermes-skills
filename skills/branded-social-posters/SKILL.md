---
name: branded-social-posters
description: "Channel posts: branded poster image + post copy."
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Poster, Social, Telegram, Branding, Pillow, Content]
    related_skills: [humanizer, claude-design, radial-diagrams, tech-claim-verification]
---

# Branded Social Posters

Produce the pair an announcement actually needs: a raster poster in the user's
brand palette and the post text that ships with it. Recurring ask for anyone
running a Telegram channel ("пост и постер для канала с моим брендом").

Render with Pillow to PNG. Do **not** reach for HTML+screenshot: it needs a
headless browser that may not start, while Pillow needs nothing.

When the order is an illustrated card carrying a long quoted text (a poem, a
congratulation — «создай изображение по тексту и наложи текст, стиль любой»),
a generated image with the text already on it is an accepted route: one request
through the `perp` channel (Perplexity, strong model in Search mode) returns
the whole card and keeps Cyrillic text legible. Download the returned URL,
check sha256 against what the peer reported, and `vision_analyze` it line by
line against the source before delivering — a dropped or reworded line shows
up only when you read it back. Keep the Pillow layout below when the poster
must match the brand palette or carry numbers.

## When to Use

- "пост и постер для канала", "картинка к посту", "сделай обложку/карточку"
- an announcement, a bug note, or a product update that ships with one image
- a poster that must match an existing brand palette and the brand's site

Not for: multi-slide decks or chart infographics (`baoyu-infographic`),
HTML artifacts (`claude-design`), or a sketched wheel/target that has to become
a labelled ring diagram (`radial-diagrams`).

## Before you design: check the numbers

Forwarded promo copy (hashtags, `@handle`, bold numbers) is a claim, not a fact.
When the post rests on someone else's numbers, check the primary source first —
the repo, the model card, the paper — and treat these as suspect until proven:

- "N % исходного качества", "0 % отказов", "в X раз дешевле/быстрее": usually
  self-reported, taken from a tiny prompt sample, or an internal cost *model*.
  The card's own metrics file frequently gives a much smaller figure.
- "Работает на N ГБ памяти": true for mmap/paging, meaningless for speed.
- Parameter counts in a model name (35B) can disagree with the weights (56B);
  quote the safetensors total, not the brand.

If the source contradicts the promo, do not typeset the promo figure — correct
it and say so, or drop the number. When the figures are the author's own run
rather than the vendor's, the footer must say so (`данные прогона: @handle`).
For a B2B or institutional channel, translate "обход ограничений" / "uncensored"
material into its engineering angle (what it costs, what degrades) and say why —
do not amplify hype the audience reads as risk.

The API-level checks for a repo, package or model card live in
`tech-claim-verification` — load it when a forwarded announcement carries a stack
of figures.

## 1. Take the palette from the brand, never from taste

Fetch the user's site, follow the stylesheet link, and count hex codes — the
accent and background are in there:

```bash
curl -sL https://<site> -A 'Mozilla/5.0' | grep -o 'href="[^"]*\.css[^"]*"'
curl -sL https://<site>/static/styles.css | grep -o '#[0-9a-fA-F]\{6\}' | sort | uniq -c | sort -rn
```

Use the two or three most frequent real colors (background, ink, accent). If the
site is unreachable, ask once — do not invent a palette and then restyle.

### Эталон брендбука GUREEV VECTOR v3.1.1

Сайт может отдать 403 — тогда палитра берётся не с сайта, а из `tokens.json`
эталона. На этом хосте эталона нет: он лежит у пира `hermes-193` в
`/home/hermes/etalon/GUREEV_VECTOR_ETALON_v3.1.1/v3.1.1/`. Запросить файлы через
A2A (процедура — `fleet-file-publishing`) и сверить sha256 до использования:

- `GUREEV_VECTOR_v3.1.1_tokens.json` (3 626 Б, sha `0e18b960…e9e3a707`):
  `brand.graphite #26343D`, `brand.teal #08B8CC`, `teal.ui #079CAD`,
  `teal.text #057C8A`, `teal.strong #045C66`, `text.secondary #5E6B75`,
  `border.input #7D8B96`, `border.decor #D7DEE3`, `bg.base #FFFFFF`,
  `bg.subtle #F2F5F7`; шрифты Inter + JetBrains Mono, веса 700/400.
- `GUREEV_VECTOR_v3.1.1_MASTER.svg` (15 498 Б, viewBox `0 0 2172 724`,
  sha `f0ca7324…7e28b54`): два пути — графит `#26343D` (иконка + буквы,
  17 подобъектов) и бирюза `#08B8CC` (9 подобъектов).
- `GUREEV_VECTOR_v3.1.1_ICON_SQUARE.svg` (5 384 Б, sha `5ce33c70…11d057`),
  моно-версии и PNG 32/48/64/180/192/512, favicon.ico.

Не использовать старые HEX и системные шрифты: правило брендбука требует только
токены `tokens.json`, Inter и JetBrains Mono, `ICON_SQUARE` 32 px в шапке,
`MASTER` 232 px в теле; готовую страницу проверяют `check-brand-page.py` на
ноль расхождений. Для анимации логотипа из MASTER.svg — навык
`code-rendered-animation`, тема `lottie-svg-logo`.

## 2. Fonts: download, do not assume

Minimal Linux images ship without any TTF. On this host the brand TTFs (Inter and
JetBrains Mono, variable, Cyrillic present) already exist — take them from here
instead of downloading:

- `/home/hermes/lottie-skill/src/assets/fonts/Inter-VariableFont_opsz,wght.ttf`
- `/home/hermes/lottie-skill/src/assets/fonts/JetBrainsMono-VariableFont.ttf`

`~/work/fonts` Manrope/IBMPlex files are 14-byte ASCII stubs (only Montserrat and
PT Sans there are real) — `ls -l` any candidate before trusting it; a real TTF is
hundreds of kilobytes.

Otherwise pull from `google/fonts`. A variable font opens at its lightest axis, so
the weight must be pinned — but a font can carry **several axes**: Inter has
`opsz` (14–32) then `wght` (100–900), and `set_variation_by_axes([800])` writes
800 into `opsz` (clamped to 32) while `wght` stays 400: headlines come out
regular and nothing errors. Map values by axis name:

```python
from PIL import ImageFont
f = ImageFont.truetype(path, 88)
axes = f.get_variation_axes()   # [{'minimum':..,'default':..,'maximum':..,'name':b'Optical size'}, ...]
vals = []
for a in axes:
    n = a['name'].decode() if isinstance(a['name'], bytes) else str(a['name'])
    vals.append(800 if 'eight' in n else a['default'])
f.set_variation_by_axes(vals)
```

Useful pairs: `ofl/manrope/Manrope[wght].ttf` (UI/headline, one axis, Cyrillic
OK), `ofl/jetbrainsmono/JetBrainsMono[wght].ttf` (code/prompt text),
`ofl/unbounded/Unbounded[wght].ttf` (display). Verify glyphs by measuring a
Cyrillic string before laying out.

Fonts cached in a scratch directory get pruned when idle, so a render that
suddenly fails on a missing TTF is a cache miss, not a layout bug — re-fetch and
re-run instead of touching geometry:

```bash
F=~/.hermes/cache/scratch/fonts; mkdir -p "$F"
curl -sL -o "$F/Manrope.ttf" 'https://raw.githubusercontent.com/google/fonts/main/ofl/manrope/Manrope%5Bwght%5D.ttf'
curl -sL -o "$F/JetBrainsMono.ttf" 'https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf'
```

## 3. Layout 1080×1350 (4:5 feed)

Order that reads well and fills the frame:

1. header: wordmark in caps with letter-spacing + site on the right, hairline
2. kicker: category label in the accent color, letterspaced
3. headline: 2 lines, 88–96 px, weight 800
4. subhead: one sentence of context, 30–32 px, muted
5. evidence card: the reproduced input (prompt/command) in mono, accent border,
the decisive character highlighted with a filled rectangle
6. legend: 1–2 bullet rows contrasting "without X" / "with X"
7. second card: the outcome (quoted answer) — keep it short; this is what
   removes the empty band most first drafts have
8. footer: hashtags left, source credit right

`templates/poster.py` is this layout as a copy-and-edit scaffold (CONFIG at the
top; helpers for tracking, wrapping, and block heights).

When the post is a product/news announcement (not a bug with a reproducing
prompt), keep two cards but change their content: `ЧТО УМЕЕТ` with 2–3
accent-dot bullets, then `КАК ПОДКЛЮЧАЕТСЯ` with one sentence and the price line
in mono; do not invent a prompt card for a news item. Eyebrow stays
`<SUBJECT> · <EVENT>` (e.g. `HERMES MOBILE · ЗАПУСК`), headline two lines.

When the post is a benchmark or a set of figures, swap the two cards for a
**stat strip + bar rows**: one rounded card holding 4 headline numbers (big value,
small label beneath, thin dividers between cells), then rows of
`name · meta line · bar · score`. Scale bars from a stated floor (`шкала 70–100`)
so a 100 does not look like a rounding of 97, right-align the mono score, and
print `table bottom` against the footer y like any other block.

## 4. Geometry is arithmetic, not eyeballing

Measure, never guess: wrap with `draw.textlength`, advance by `int(size * lh)`,
and keep the running `y` so each block knows where it ends. Print the last
block's bottom and the footer line's y; if `bottom > footer_y`, shrink a card or
a gap — do not ship an overlap.

A large empty band between content and footer is the second most common defect:
fill it with the outcome card, not with more margin.

## 5. Verify with vision before delivering

Render, then `vision_analyze` the full image with a checklist (не обрезан ли
текст, нет ли наложений, ровные ли отступы, сбалансирован ли по вертикали).
Then crop the dense region and ask again about the one element you are unsure of.
Expect two iterations — one for overflow, one for balance.

## 6. The post text

- Russian, restrained, factual; no emoji strings, at most one in the body
- claim only what the user's own evidence shows; put the reproduction prompt in
  a code block so it can be copied
- end with hashtags, then a credit line for the source (`Находка: @handle`)
- deliver as: poster as `MEDIA:/abs/path.png` + text in a fenced block the user
  can copy in one tap
- "собери пост и постер вместе" means one ready package, not two answers: ship
the image and the full caption in the SAME message, post copy in a single
fenced block, nothing else in between. Optionally save the pair to a folder
(`poster.png` + `post.txt`) so it can be handed off as a unit.

## 7. Publishing to the channel

"Публикуй" means: send photo + caption and prove it is live.

1. Check the bot that lives on THIS host: `getMe`, then `getChatMember` for
the channel (look at `status` and `can_post_messages`). Telegram resolves
`getChat` by @username even for a bot that is not a member, while `getChat`
by the numeric `-100…` id answers `chat not found` and `getChatMember`
answers `member list is inaccessible` — that is not an outage, that bot is
simply not a channel admin.
2. If this host's bot is not the admin, do not ask the owner to add it:
broadcast one read-only question to the fleet (`a2a_broadcast.py`
from the `fleet-file-publishing` skill): getMe + getChatMember per bot. One peer will
report `administrator` and `can_post_messages: true` — the post goes out as
that peer's SendMessage task, with the caption copied verbatim between
markers and a request for `message_id` back. На этом парке проверено: админ канала
@gureevvector_orkestrator — бот @GUREEV_VECTOR_HERMES_BOT на `hermes-193`, у бота 185 прав
публикации нет; начинать с 193, а веерный опрос задавать, только если он больше не админ.
3. Getting the image to that peer: do not base64-chunk a ~150 KB PNG over
A2A. Upload the poster to a temporary file host (`curl -F file=@poster.png
https://<host>`), verify with curl that the URL returns `image/png` and the
exact byte size, then hand that URL to the peer for `sendPhoto(photo=<url>,
caption=<text>)` — Telegram downloads it itself. Temp hosts change: some
answer with an HTML page, or redirect `/dl/…` to a page instead of the file;
grep the page for the direct link and retest with curl before handing it
over. For a plain-text caption (bullets, `—`, `$`) send without `parse_mode`
so nothing needs escaping.
4. After the peer returns `message_id`, verify yourself from this host:
`https://t.me/s/<channel>` contains the opening words of the caption and
`tgme_widget_message_photo_wrap`, then give the owner
`https://t.me/<channel>/<id>`.

## Pitfalls

- When the source is a photo of handwriting (a sketched diagram, a napkin plan),
  transcribe before designing and confirm it: read the image twice and compare.
  If two readings disagree, stop and ask for a straight top-down photo or for the
  labels typed out — vision models complete cursive from context and will invent
  plausible words confidently. Typesetting an invented label is worse than one
  extra question, and the user cannot tell it is wrong until it is published.
- Do not print a model/version/product detail the user's own screenshot
  contradicts. Use the neutral wording in the post and tell the user the
  discrepancy separately, letting them pick.
- Do not restate the article in the poster: headline + one evidence card + one
  outcome card is the whole budget.
- Telegram caps a photo caption at 1024 characters (visible text; HTML tags don't
  count). Count the copy with tags stripped before sending, trim wording to fit,
  and send via `sendPhoto` with `parse_mode=HTML`. Never split the text across a
  photo caption and a second message unless the user asks.
- Publish only when the bot is an admin with `can_post_messages`; verify a real
  post by fetching `https://t.me/s/<channel>` and finding the message id, not just
  from a successful API response.
- A highlighted character needs a tight rectangle sized from `textlength`, not a
  fixed width offset by eye.
- Save the generator as a script file and iterate on it; rebuilding the layout
  inline each revision loses the measured positions.
