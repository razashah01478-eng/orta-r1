"""
ORTA - App icon generator (new "advanced" icon)

Draws a JARVIS/arc-reactor style glowing orb icon at high resolution and
downsamples it to every size the PWA manifest needs. Re-run this file
any time you want to tweak the design:

    python _generate_icon.py

Requires only Pillow (already a project dependency).
"""

from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024  # master render size, downsampled afterwards for crisp edges
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
TARGET_SIZES = [64, 128, 192, 256, 384, 512]

# ---- palette (deep space navy -> electric cyan/violet, matches the
# existing dark web UI theme in styles.css: #0d1117 background) ----
BG_TOP = (13, 17, 23)        # #0d1117
BG_BOTTOM = (23, 28, 38)     # subtle vertical gradient
RING_OUTER = (56, 189, 248)  # cyan
RING_INNER = (139, 92, 246)  # violet
CORE = (224, 242, 254)       # near-white core glow


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _rounded_bg(size: int, radius_pct: float = 0.225) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    for y in range(size):
        t = y / size
        row_color = _lerp(BG_TOP, BG_BOTTOM, t)
        for x in range(size):
            px[x, y] = (*row_color, 255)

    mask = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask)
    r = int(size * radius_pct)
    mdraw.rounded_rectangle([0, 0, size - 1, size - 1], radius=r, fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def _draw_orb(base: Image.Image):
    size = base.size[0]
    cx, cy = size / 2, size / 2

    glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    outer_r = size * 0.40
    for i in range(60, 0, -1):
        t = i / 60
        r = outer_r * (0.55 + 0.45 * t)
        alpha = int(70 * (1 - t) ** 2)
        color = _lerp(RING_INNER, RING_OUTER, 1 - t)
        gdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*color, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.02))
    base.alpha_composite(glow)

    ring = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    rdraw = ImageDraw.Draw(ring)
    band_outer = size * 0.30
    band_inner = size * 0.245
    steps = 200
    for i in range(steps):
        a0 = 360 * i / steps
        a1 = 360 * (i + 1) / steps
        # wrap smoothly (cyan -> violet -> cyan) so there's no hard seam
        # at the 0/360 boundary
        t = i / steps
        wrap_t = t * 2 if t < 0.5 else (1 - t) * 2
        color = _lerp(RING_OUTER, RING_INNER, wrap_t)
        rdraw.pieslice([cx - band_outer, cy - band_outer, cx + band_outer, cy + band_outer],
                        a0, a1, fill=(*color, 255))
    hole = Image.new("L", (size, size), 0)
    hdraw = ImageDraw.Draw(hole)
    hdraw.ellipse([cx - band_inner, cy - band_inner, cx + band_inner, cy + band_inner], fill=255)
    inv = Image.eval(hole, lambda p: 255 - p)
    ring.putalpha(Image.composite(Image.new("L", (size, size), 0), ring.split()[3], inv))
    base.alpha_composite(ring)

    # thin outer ring stroke
    stroke = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stroke)
    sw = max(2, int(size * 0.004))
    sdraw.ellipse([cx - band_outer - sw, cy - band_outer - sw,
                   cx + band_outer + sw, cy + band_outer + sw],
                  outline=(*RING_OUTER, 220), width=sw)
    base.alpha_composite(stroke)

    # segmented tick marks around the ring (JARVIS HUD feel)
    ticks = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(ticks)
    n_ticks = 24
    tick_r_out = band_outer + size * 0.018
    tick_r_in = band_outer - size * 0.006
    for i in range(n_ticks):
        if i % 3 == 0:
            continue  # gaps for a broken-ring look
        ang = math.radians(360 * i / n_ticks)
        x0 = cx + tick_r_in * math.cos(ang)
        y0 = cy + tick_r_in * math.sin(ang)
        x1 = cx + tick_r_out * math.cos(ang)
        y1 = cy + tick_r_out * math.sin(ang)
        tdraw.line([x0, y0, x1, y1], fill=(*RING_OUTER, 200), width=max(2, int(size * 0.003)))
    base.alpha_composite(ticks)

    # inner core glow (bright center)
    core = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cdraw = ImageDraw.Draw(core)
    core_r = size * 0.15
    for i in range(30, 0, -1):
        t = i / 30
        r = core_r * t
        alpha = int(230 * (1 - t) ** 1.4)
        cdraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*CORE, alpha))
    core = core.filter(ImageFilter.GaussianBlur(size * 0.006))
    base.alpha_composite(core)

    # solid bright center dot
    dot = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    ddraw = ImageDraw.Draw(dot)
    dot_r = size * 0.045
    ddraw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=(255, 255, 255, 255))
    base.alpha_composite(dot)


def build():
    base = _rounded_bg(SIZE)
    _draw_orb(base)

    for s in TARGET_SIZES:
        resized = base.resize((s, s), Image.LANCZOS)
        resized.save(os.path.join(OUT_DIR, f"icon-{s}.png"))
        print(f"wrote icon-{s}.png")


if __name__ == "__main__":
    build()
