"""Concentric-ring diagram scaffold (Pillow). Copy, edit CONFIG, run.

Layout: centre mark + inner ring + outer ring, labels following the arc.
Verified: 5 outer / 4 inner sectors, Cyrillic labels, vector arrow.
"""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# --- CONFIG ---------------------------------------------------------------
W, H = 1080, 1200
OUT = "/home/hermes/diagram.png"
FONT_DIR = "/home/hermes/.hermes/cache/scratch/fonts/"   # Manrope[wght].ttf / JetBrainsMono[wght].ttf

CX, CY = 540, 560
R_IN, R_MID, R_OUT = 150, 320, 470

OUTER = ["прорывы", "навыки", "польза", "союзы", "исследования"]
MIDDLE = ["семья", "здоровье", "общение", "дело"]
OUTER_OFFSET, MIDDLE_OFFSET = 54, 45          # sector boundary offsets, degrees
CENTER = "Я"
CAPTION = "Поворачивающаяся стрелка — фокус вектора в контуре моего влияния"

BG1, BG2 = (12, 38, 43), (6, 18, 22)
CYAN, WHITE, MUTED = (8, 184, 204), (240, 247, 249), (150, 182, 189)
# --------------------------------------------------------------------------


def font(name, size, weight=None):
    f = ImageFont.truetype(FONT_DIR + name, size)
    if weight is not None:
        try:
            f.set_variation_by_axes([weight])   # variable fonts open at their lightest axis
        except Exception:
            pass
    return f


img = Image.new("RGB", (W, H), BG2)
d = ImageDraw.Draw(img)
for y in range(H):
    t = y / (H - 1)
    d.line([(0, y), (W, y)], fill=tuple(int(BG1[i] + (BG2[i] - BG1[i]) * t) for i in range(3)))

glow = Image.new("RGB", (W, H), (0, 0, 0))
ImageDraw.Draw(glow).ellipse([CX - 520, CY - 520, CX + 520, CY + 520], fill=(0, 70, 78))
img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(160)), 0.6)
d = ImageDraw.Draw(img)

d.ellipse([CX - R_OUT, CY - R_OUT, CX + R_OUT, CY + R_OUT], fill=(13, 42, 48))
d.ellipse([CX - R_MID, CY - R_MID, CX + R_MID, CY + R_MID], fill=(10, 33, 38))


def draw_ring(r_in, r_out, n, offset, colour):
    step = 360 / n
    for i in range(n):
        a0, a1 = offset + i * step, offset + (i + 1) * step
        d.arc([CX - r_out, CY - r_out, CX + r_out, CY + r_out], -a1, -a0,
              fill=colour, width=r_out - r_in)
    for i in range(n):
        a = math.radians(offset + i * step)
        d.line([(CX + r_in * math.cos(a), CY - r_in * math.sin(a)),
                (CX + r_out * math.cos(a), CY - r_out * math.sin(a))], fill=(24, 62, 70), width=2)


draw_ring(R_MID, R_OUT, len(OUTER), OUTER_OFFSET, (17, 52, 59))
draw_ring(R_IN, R_MID, len(MIDDLE), MIDDLE_OFFSET, (13, 43, 49))
d.ellipse([CX - R_OUT, CY - R_OUT, CX + R_OUT, CY + R_OUT], outline=(28, 84, 94), width=3)
d.ellipse([CX - R_MID, CY - R_MID, CX + R_MID, CY + R_MID], outline=(24, 76, 86), width=2)
d.ellipse([CX - R_IN, CY - R_IN, CX + R_IN, CY + R_IN], outline=CYAN, width=3)
d.ellipse([CX - R_IN + 6, CY - R_IN + 6, CX + R_IN - 6, CY + R_IN - 6], fill=(9, 29, 34))


def arc_label(radius, angle_deg, text, fnt, fill):
    """Paste text tangent to the circle at (radius, angle)."""
    x = CX + radius * math.cos(math.radians(angle_deg))
    y = CY - radius * math.sin(math.radians(angle_deg))
    tw = int(d.textlength(text, font=fnt))
    th = fnt.size
    pad = 12
    layer = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((pad, pad - int(th * 0.12)), text, font=fnt, fill=fill)
    rot = 90 - angle_deg
    if 180 < (angle_deg % 360) < 360:      # bottom half: flip, else it reads upside down
        rot += 180
    rot = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
    img.paste(rot, (int(x - rot.width / 2), int(y - rot.height / 2)), rot)


fo, fm = font("Manrope.ttf", 34, 700), font("Manrope.ttf", 32, 600)
for i, name in enumerate(OUTER):
    arc_label((R_MID + R_OUT) / 2, OUTER_OFFSET + i * (360 / len(OUTER)) + 180 / len(OUTER), name, fo, WHITE)
for i, name in enumerate(MIDDLE):
    arc_label((R_IN + R_MID) / 2, MIDDLE_OFFSET + i * (360 / len(MIDDLE)) + 180 / len(MIDDLE), name, fm, (196, 214, 220))

fya = font("Manrope.ttf", 96, 800)
d.text((CX - d.textlength(CENTER, font=fya) / 2, CY - 86), CENTER, font=fya, fill=WHITE)

# vector arrow: starts outside the glyph, stops short of the inner ring
ang, START, L = 38, 80, R_IN - 24
d.line([(CX + START * math.cos(math.radians(ang)), CY - START * math.sin(math.radians(ang))),
        (CX + L * math.cos(math.radians(ang)), CY - L * math.sin(math.radians(ang)))], fill=CYAN, width=7)
ex, ey = CX + L * math.cos(math.radians(ang)), CY - L * math.sin(math.radians(ang))
for sgn in (+1, -1):
    a2 = math.radians(ang + 180 + sgn * 26)
    d.line([(ex, ey), (ex + 22 * math.cos(a2), ey - 22 * math.sin(a2))], fill=CYAN, width=7)
for k in range(0, 360, 14):                       # rotation hint
    d.arc([CX - 104, CY - 104, CX + 104, CY + 104], -(k + 7), -k, fill=(10, 104, 114), width=4)

fc = font("Manrope.ttf", 27, 500)
d.text((CX - d.textlength(CAPTION, font=fc) / 2, H - 96), CAPTION, font=fc, fill=MUTED)

img.save(OUT)
print(OUT, img.size)
