#!/usr/bin/env python3
"""4:5 branded poster generator. Edit CONFIG, run, check the printed geometry.

Deps: Pillow. Fonts: two variable TTFs (see CONFIG['fonts']) downloaded from
raw.githubusercontent.com/google/fonts/main/ofl/...
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

CONFIG = {
    "out": "/tmp/poster.png",
    "size": (1080, 1350),
    "margin": 84,
    "fonts": {
        "ui": "/path/to/Manrope.ttf",          # variable, weight axis 200..800
        "mono": "/path/to/JetBrainsMono.ttf",  # variable, weight axis 100..800
    },
    # take these from the brand's stylesheet, do not invent
    "bg_top": (16, 46, 52),
    "bg_bottom": (8, 24, 28),
    "accent": (8, 184, 204),
    "ink": (240, 247, 249),
    "muted": (154, 186, 193),
    "card": (10, 32, 37),
    "line": (28, 58, 65),
    "brand": "BRAND NAME",
    "site": "example.ru",
    "kicker": "LLM · НАБЛЮДЕНИЕ",
    "headline": ["Строка первая:", "«строка вторая»"],
    "subhead": "Одно предложение контекста: что произошло и при каких условиях.",
    "prompt_label": "ПРОМПТ",
    "prompt": "Текст запроса, который воспроизводит эффект:",
    "highlight_last": True,          # box the trailing character
    "legend": [                       # (is_accent, text)
        (False, "без « : » — корректный ответ"),
        (True, "с « : » — модель путается"),
    ],
    "quote_label": "ОТВЕТ МОДЕЛИ",
    "quote": "Короткая цитата ответа, ради которой сделан постер.",
    "hashtags": "#tag1   #tag2   #tag3",
    "credit": "источник: @handle",
}

C = CONFIG
W, H = C["size"]
M = C["margin"]
INNER = W - 2 * M


def font(kind, size, weight=None):
    f = ImageFont.truetype(C["fonts"][kind], size)
    if weight is not None:
        try:
            # variable fonts open at the lightest axis; some (Inter) have two
            # axes (opsz, wght), so map by axis name instead of [weight]
            vals = []
            for a in f.get_variation_axes():
                n = a["name"].decode() if isinstance(a["name"], bytes) else str(a["name"])
                vals.append(weight if "eight" in n else a["default"])
            f.set_variation_by_axes(vals)
        except Exception:
            pass
    return f


def tracked(d, xy, s, f, fill, tracking=0.0):
    x, y = xy
    if not tracking:
        d.text((x, y), s, font=f, fill=fill)
        return
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + tracking


def wrap(d, s, f, maxw):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur) if cur else None
            cur = w
    if cur:
        lines.append(cur)
    return lines


def paragraph(d, xy, s, f, fill, maxw, lh):
    x, y = xy
    for ln in wrap(d, s, f, maxw):
        d.text((x, y), ln, font=f, fill=fill)
        y += int(f.size * lh)
    return y


img = Image.new("RGB", (W, H), C["bg_bottom"])
d = ImageDraw.Draw(img)
for y in range(H):
    t = y / (H - 1)
    d.line([(0, y), (W, y)],
           fill=tuple(int(C["bg_top"][i] + (C["bg_bottom"][i] - C["bg_top"][i]) * t) for i in range(3)))

glow = Image.new("RGB", (W, H), (0, 0, 0))
ImageDraw.Draw(glow).ellipse([560, -420, 1500, 520], fill=(0, 88, 98))
img = Image.blend(img, Image.blend(img, glow.filter(ImageFilter.GaussianBlur(180)), 0.55), 0.55)
d = ImageDraw.Draw(img)

# header
f_mark = font("ui", 27, 800)
tracked(d, (M, 78), C["brand"], f_mark, C["ink"], 7.5)
f_small = font("ui", 21, 500)
d.text((W - M - d.textlength(C["site"], font=f_small), 84), C["site"], font=f_small, fill=C["muted"])
d.line([(M, 136), (W - M, 136)], fill=C["line"], width=1)

# kicker
tracked(d, (M, 192), C["kicker"], font("ui", 22, 700), C["accent"], 6)

# headline
f_head = font("ui", 88, 800)
y = 252
for ln in C["headline"]:
    d.text((M, y), ln, font=f_head, fill=C["ink"])
    y += 100

y = paragraph(d, (M, y + 26), C["subhead"], font("ui", 31, 500), C["muted"], INNER, 1.45)

# evidence card
cy = y + 36
card_h = 190
d.rounded_rectangle([M, cy, W - M, cy + card_h], radius=26, fill=C["card"], outline=(12, 90, 100), width=2)
tracked(d, (M + 36, cy + 24), C["prompt_label"], font("ui", 19, 700), C["accent"], 4)
f_mono = font("mono", 32, 500)
px, py = M + 36, cy + 80
d.text((px, py), C["prompt"], font=f_mono, fill=C["ink"])
if C["highlight_last"]:
    tw, cw = d.textlength(C["prompt"], font=f_mono), d.textlength(C["prompt"][-1], font=f_mono)
    d.rectangle([px + tw - cw - 3, py + 3, px + tw + 4, py + 41], fill=(14, 74, 82))
    d.text((px + tw - cw, py), C["prompt"][-1], font=f_mono, fill=C["accent"])

# legend
f_leg = font("ui", 25, 500)
ly = cy + card_h + 24
for accent, text_value in C["legend"]:
    d.ellipse([M + 3, ly + 9, M + 13, ly + 19], fill=C["accent"] if accent else (120, 150, 158))
    d.text((M + 30, ly), text_value, font=f_leg, fill=C["ink"] if accent else C["muted"])
    ly += 42

# outcome card
ay, ah = ly + 54, 232
d.rounded_rectangle([M, ay, W - M, ay + ah], radius=26, fill=(9, 27, 32), outline=(22, 52, 59), width=2)
d.text((M + 30, ay + 8), "“", font=font("ui", 74, 800), fill=(20, 78, 87))
tracked(d, (M + 36, ay + 30), C["quote_label"], font("ui", 18, 700), C["muted"], 4)
paragraph(d, (M + 36, ay + 76), C["quote"], font("ui", 28, 500), (214, 228, 232), INNER - 72, 1.42)

# footer
d.line([(M, H - 146), (W - M, H - 146)], fill=C["line"], width=1)
d.text((M, H - 110), C["hashtags"], font=font("ui", 25, 700), fill=C["accent"])
f_src = font("ui", 22, 500)
d.text((W - M - d.textlength(C["credit"], font=f_src), H - 108), C["credit"], font=f_src, fill=C["muted"])

img.save(C["out"], "PNG")
print(C["out"], img.size, "outcome_bottom:", ay + ah, "footer_y:", H - 146)
# outcome_bottom must stay above footer_y; shrink ah or the gaps if it does not.
