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

### GUREEV VECTOR · постеры и обложки

Для новых макетов GUREEV VECTOR применяйте брендбук 101.0. Правила этого раздела относятся только к GUREEV VECTOR.

- Начинайте с задачи автора. В примере совместной работы покажите исходный замысел, предложение ИИ и решение человека. Уточните у автора, что он проверил и что изменил.
- Сохраняйте полное название GUREEV VECTOR или ГУРЕЕВ ВЕКТОР. Слоган набирайте отдельно от логотипа. Учебные примеры и реконструкции помечайте явно.
- Используйте проверенный исходный MASTER.svg на светлом фоне и готовую белую версию на графитовом. Не меняйте геометрию, пропорции и цвета. Оставляйте с каждой стороны свободное поле не меньше высоты буквы G в словесной части знака.
- Основной текст — Inter, коды и числовые подписи — JetBrains Mono. Графит `#26343D`, акцент `#08B8CC`, ссылки на белом фоне `#057C8A`, фон `#FFFFFF` или `#F2F5F7`. Проверяйте контраст.
- Для статичного постера берите полный кадр GV_41 без обрезки крайних пластин. В ролике движутся пластины, логотип неподвижен. Проиграйте 4,8 секунды один раз, оставьте повтор зрителю. При сокращении движения покажите статичный кадр.
- До публикации дайте автору проверить итоговый макет, текст и канал.

## 2. Fonts: download, do not assume

Use the approved font files for this brand and check that each one loads and has the required glyphs. For GUREEV VECTOR, use Inter and JetBrains Mono with Cyrillic support. The following alternatives are for other brands only.

A variable font opens at its lightest axis, so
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
F=./fonts; mkdir -p "$F"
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

Give the author the PNG and caption for review. Publish only after they have approved the content and destination. Use the approved publishing account and the selected channel. Check the published caption and image, then return the link. If you cannot verify the destination or permissions, keep the draft private.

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
- A highlighted character needs a tight rectangle sized from `textlength`, not a
  fixed width offset by eye.
- Save the generator as a script file and iterate on it; rebuilding the layout
  inline each revision loses the measured positions.
