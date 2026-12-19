---
name: radial-diagrams
description: "Concentric ring/wheel diagrams from a sketch or model."
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Diagram, Wheel, Pillow, Model, Formalization]
    related_skills: [branded-social-posters]
---

# Radial Diagrams

Formalise a hand-drawn target/wheel into a clean raster: a centre mark, two or
more rings of labelled sectors, optional vector arrow. The output is a diagram,
not a poster — no headline, no hashtags, no brand chrome unless asked.

## When to Use

- "формализуй в изображение", "перерисуй схему", a photo of a notebook wheel
- layered models: центр → внутренние сферы → внешние области
- any "мишень / колесо / контур влияния" sketch that must become an asset

Not for: channel posters with copy (`branded-social-posters`), chart
infographics (`baoyu-infographic`).

## 1. Get the text before drawing anything

Handwriting in photos is not reliably transcribable: three reads of the same
sketch returned three different label sets, all confident and all plausible.
Ask the user for the labels by ring — `центр / внутреннее кольцо / внешнее
кольцо` — and take them verbatim: their case, their word order, no synonyms,
no "improvement". One question beats a published diagram built on invented words.

- Ring sizes need not match sector counts (5 outer + 4 inner works fine) — put the
  user's words where they said, in the order they gave.
- "Расположи текст большого кольца в соответствии с малым" means radial
  correspondence, not a shared grid: four outer labels go on the same angles as
  the inner ones and the fifth sits between two of them, so outer sectors become
  uneven. Build boundaries as midpoints between neighbouring label angles
  (`(a1 - (a1 - a2) % 360 / 2) % 360`), not as a fixed step. Ask which alignment
  they mean before redrawing — the answer changes the geometry, not just spacing.

## 2. Geometry

```
canvas 1080×1200, caption at the bottom        (φ variant: 1080×1350)
centre (540, 560); r = 150 / 320 / 470          (φ variant: (540, 675), 180 / 291 / 471)
band label radius = midpoint of the band        (φ variant: golden point, see below)
```

Ring bands: `draw.arc(bbox, -a1, -a0, width=r_out - r_in)` — PIL angles are
degrees **clockwise from 3 o'clock**, so a math angle `a` (CCW, up positive)
must be negated. Separators are radial lines from `r_in` to `r_out` at each
sector boundary. Sector mid-angle = `offset + i*step + step/2`.

Golden-ratio variant ("переделай под золотое сечение"): radii form a geometric
progression `R_IN : R_MID : R_OUT = 1 : φ : φ²` (`R_MID = round(R_IN*φ)`, `R_OUT
= round(R_MID*φ)`), so the inner and outer bands are equal and the middle band is
narrower — that contrast is the whole effect. PIL rejects float radii/widths:
`round()` them before `arc()`/`ellipse()`.

Label placement in the same system: put each ring label at the golden point of its
band, not the midpoint — `r = r_in + (r_out - r_in)/φ` (0.618 of the band from the
inner edge, biased outward). Apply it per band independently; the middle and outer
labels then step outward with the same rhythm as the radii.

## 3. Labels follow the arc

Render each label onto its own transparent RGBA layer, rotate it, and paste
centred on `(r_mid, angle)`. Two points that decide whether it is readable:

```python
rot = 90 - angle_deg                  # tangent to the circle
if 180 < (angle_deg % 360) < 360:     # bottom half
    rot += 180                        # else it reads upside down
```

Measure with `draw.textlength` and centre by the rotated layer's size; paste
`(x - w/2, y - h/2)`. Without the bottom-half flip the lower labels come out
mirrored/unreadable and the whole wheel looks broken.

## 4. Centre mark and vector

A vector arrow starting at the centre crosses the glyph: with a ~96 px letter
start the shaft at r ≈ 80 and end it ~24 px short of the inner ring. Add a
dashed arc at r ≈ 104 (7° dashes on a 14° step) when the concept is rotation,
and keep the user's caption wording under the wheel.

## 5. Verify before delivering

`vision_analyze` the full render and ask it to name the label in every sector;
then crop a single word and ask for it letter by letter. The model misreads
rotated Cyrillic (a correct «семья» came back as «себя»), so a suspicious word
means re-check, not re-draw — read the letters before changing the render.

## 6. Deliver

`MEDIA:/abs/path.png` plus a plain sector map (top / right / bottom / left, or
clockwise from top) so ring order and word placement can be checked in one
glance. Offer the variants that usually follow: square 1080×1080, light
background, reordered sectors.

## Pitfalls

- The bottom-half `+180` flip is the defect that ships; render, then look at the
  bottom labels first.
- The caption is the user's phrasing, not yours — they will correct the exact
  words ("фокус вектора в контуре моего влияния") and expect the fix, not a
  synonym.
- Iterate through the generator script (`templates/wheel.py`), never rebuild the
  layout inline: each revision needs the measured radii still in place.
- Keep the palette from the brand site when the diagram belongs to a branded
  channel; a neutral mono scheme is better than an invented accent.
