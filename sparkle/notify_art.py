"""Random notification images: a bold science glyph on a randomly generated background (pycairo only)."""
import colorsys
import math
import os
import random
import time
from pathlib import Path

import cairo

SIZE = 128
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "sparkle" / "notif"
KEEP = 20
CREAM = (1.0, 0.97, 0.90)


def hsl(h, s, l, a=1.0):
    r, g, b = colorsys.hls_to_rgb(h % 1.0, l, s)
    return (r, g, b, a) if a != 1.0 else (r, g, b)


# --- glyphs: drawn in a unit square (-1..1), origin at centre; `ink` = main colour, `acc` = accent --------
def _ellipse(cr, rx, ry, rot=0.0):
    cr.save(); cr.rotate(rot); cr.scale(rx, ry); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()


def atom(cr, ink, acc):
    cr.set_line_width(0.11)
    cr.set_source_rgb(*ink)
    for k in range(3):
        _ellipse(cr, 1.0, 0.36, k * math.pi / 3); cr.stroke()
    cr.set_source_rgb(*acc); cr.arc(0, 0, 0.2, 0, 7); cr.fill()


def helix(cr, ink, acc):
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    n = 40
    for strand, col in ((0, ink), (math.pi, acc)):
        cr.set_source_rgb(*col); cr.set_line_width(0.14)
        for i in range(n + 1):
            y = -1 + 2 * i / n
            x = 0.5 * math.sin(y * 2 * math.pi * 1.1 + strand)
            (cr.move_to if i == 0 else cr.line_to)(x, y)
        cr.stroke()
    cr.set_line_width(0.08); cr.set_source_rgba(*ink, 0.85)
    for j in range(7):
        y = -0.86 + j * 0.287
        x = 0.5 * math.sin(y * 2 * math.pi * 1.1)
        cr.move_to(x, y); cr.line_to(-x, y); cr.stroke()


def planet(cr, ink, acc):
    cr.set_source_rgb(*acc); cr.arc(0, 0, 0.55, 0, 7); cr.fill()
    cr.save(); cr.rotate(-0.35); cr.set_line_width(0.13); cr.set_source_rgb(*ink)
    cr.save(); cr.scale(1.0, 0.3); cr.arc(0, 0, 1.0, 0, 2 * math.pi); cr.restore(); cr.stroke(); cr.restore()
    cr.set_source_rgba(0, 0, 0, 0.18); cr.arc(0.2, 0.2, 0.55, 0, 7); cr.clip_preserve(); cr.new_path()


def _star4(cr, x, y, r):
    cr.move_to(x, y - r)
    for i in range(1, 9):
        a = -math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.3
        cr.line_to(x + rr * math.cos(a), y + rr * math.sin(a))
    cr.close_path()


def moon(cr, ink, acc):
    cr.push_group()
    cr.set_source_rgb(*ink); cr.arc(-0.1, 0.05, 0.82, 0, 7); cr.fill()
    cr.set_operator(cairo.OPERATOR_DEST_OUT); cr.arc(0.3, -0.12, 0.7, 0, 7); cr.fill()
    cr.pop_group_to_source(); cr.paint()
    cr.set_source_rgb(*acc); _star4(cr, 0.55, -0.45, 0.42); cr.fill()


def eye(cr, ink, acc):
    cr.move_to(-1, 0); cr.curve_to(-0.5, -0.85, 0.5, -0.85, 1, 0); cr.curve_to(0.5, 0.85, -0.5, 0.85, -1, 0); cr.close_path()
    cr.set_source_rgb(*ink); cr.fill_preserve(); cr.set_line_width(0.1); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
    cr.set_source_rgb(*acc); cr.arc(0, 0, 0.44, 0, 7); cr.fill()
    cr.set_source_rgb(0.08, 0.08, 0.12); cr.arc(0, 0, 0.2, 0, 7); cr.fill()
    cr.set_source_rgb(1, 1, 1); cr.arc(0.12, -0.12, 0.07, 0, 7); cr.fill()


def bulb(cr, ink, acc):
    cr.set_source_rgb(*acc); cr.arc(0, -0.2, 0.62, 0, 7); cr.fill()
    cr.move_to(-0.3, 0.3); cr.line_to(0.3, 0.3); cr.line_to(0.22, 0.62); cr.line_to(-0.22, 0.62); cr.close_path(); cr.fill()
    cr.set_source_rgb(*ink); cr.set_line_width(0.12); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for y in (0.72, 0.9):
        cr.move_to(-0.2, y); cr.line_to(0.2, y); cr.stroke()
    cr.set_line_width(0.09)
    for a in (-2.4, -1.57, -0.74):                       # rays
        cr.move_to(0.8 * math.cos(a), -0.2 + 0.8 * math.sin(a)); cr.line_to(1.0 * math.cos(a), -0.2 + 1.0 * math.sin(a)); cr.stroke()


def flask(cr, ink, acc):
    cr.move_to(-0.22, -0.9); cr.line_to(0.22, -0.9); cr.line_to(0.22, -0.35); cr.line_to(0.82, 0.75)
    cr.curve_to(0.9, 0.92, 0.8, 0.95, 0.65, 0.95); cr.line_to(-0.65, 0.95)
    cr.curve_to(-0.8, 0.95, -0.9, 0.92, -0.82, 0.75); cr.line_to(-0.22, -0.35); cr.close_path()
    cr.set_source_rgb(*acc); cr.fill_preserve()
    cr.clip(); cr.set_source_rgba(0, 0, 0, 0.0); cr.rectangle(-1, -1, 2, 1.25); cr.set_source_rgba(0, 0, 0, 0.25); cr.fill(); cr.reset_clip()
    cr.move_to(-0.22, -0.9); cr.line_to(0.22, -0.9); cr.line_to(0.22, -0.35); cr.line_to(0.82, 0.75)
    cr.curve_to(0.9, 0.92, 0.8, 0.95, 0.65, 0.95); cr.line_to(-0.65, 0.95)
    cr.curve_to(-0.8, 0.95, -0.9, 0.92, -0.82, 0.75); cr.line_to(-0.22, -0.35); cr.close_path()
    cr.set_source_rgb(*ink); cr.set_line_width(0.11); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke()
    cr.set_source_rgb(*ink)
    for x, y, r in ((-0.15, 0.35, 0.09), (0.18, 0.55, 0.07), (0.0, 0.1, 0.06)):
        cr.arc(x, y, r, 0, 7); cr.fill()


def compass(cr, ink, acc):
    cr.set_source_rgb(*ink); cr.set_line_width(0.12); cr.arc(0, 0, 0.9, 0, 7); cr.stroke()
    cr.save(); cr.rotate(0.7)
    cr.set_source_rgb(*acc); cr.move_to(0, -0.7); cr.line_to(0.2, 0); cr.line_to(-0.2, 0); cr.close_path(); cr.fill()
    cr.set_source_rgb(*ink); cr.move_to(0, 0.7); cr.line_to(0.2, 0); cr.line_to(-0.2, 0); cr.close_path(); cr.fill()
    cr.restore()
    cr.set_source_rgb(*ink); cr.set_line_width(0.08)
    for a in range(4):
        t = a * math.pi / 2
        cr.move_to(0.72 * math.sin(t), -0.72 * math.cos(t)); cr.line_to(0.86 * math.sin(t), -0.86 * math.cos(t)); cr.stroke()


def comet(cr, ink, acc):
    cr.set_source_rgba(*acc, 0.55)
    cr.move_to(0.4, -0.7); cr.line_to(-0.95, 0.5); cr.line_to(-0.55, 0.85); cr.line_to(0.7, -0.35); cr.close_path(); cr.fill()
    cr.set_source_rgba(*ink, 0.5); cr.set_line_width(0.07); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for dx in (-0.1, 0.12):
        cr.move_to(0.4 + dx, -0.45); cr.line_to(-0.7 + dx, 0.6); cr.stroke()
    cr.set_source_rgb(*ink); cr.arc(0.5, -0.45, 0.36, 0, 7); cr.fill()


def galaxy(cr, ink, acc):
    for arm in (0, math.pi):
        for i in range(60):
            t = i / 59
            a = arm + t * 4.2
            r = 0.12 + 0.85 * t
            cr.set_source_rgba(*(ink if i % 3 else acc), 0.95 - 0.5 * t)
            cr.arc(r * math.cos(a), r * math.sin(a) * 0.8, 0.045 + 0.07 * (1 - t), 0, 7); cr.fill()
    cr.set_source_rgb(*ink); cr.arc(0, 0, 0.16, 0, 7); cr.fill()


def sun(cr, ink, acc):
    cr.set_source_rgb(*acc); cr.arc(0, 0, 0.45, 0, 7); cr.fill()
    cr.set_source_rgb(*ink); cr.set_line_width(0.11); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(12):
        a = k * math.pi / 6
        r0, r1 = 0.65, 0.88 if k % 2 else 1.0
        cr.move_to(r0 * math.cos(a), r0 * math.sin(a)); cr.line_to(r1 * math.cos(a), r1 * math.sin(a)); cr.stroke()


def leaf(cr, ink, acc):
    cr.move_to(-0.85, 0.85); cr.curve_to(-1.0, -0.4, 0.2, -1.0, 0.9, -0.9); cr.curve_to(1.0, -0.1, 0.3, 0.9, -0.85, 0.85)
    cr.set_source_rgb(*acc); cr.fill()
    cr.set_source_rgb(*ink); cr.set_line_width(0.1); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(-0.95, 0.95); cr.curve_to(-0.4, 0.3, 0.2, -0.3, 0.75, -0.75); cr.stroke()
    cr.set_line_width(0.06)
    for x, y, dx, dy in ((-0.45, 0.35, 0.3, 0.25), (-0.05, -0.05, 0.1, 0.4), (0.3, -0.4, 0.4, 0.05)):
        cr.move_to(x, y); cr.line_to(x + dx, y + dy); cr.stroke()


def prism(cr, ink, acc):
    cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.set_line_width(0.12)
    cr.move_to(-0.05, -0.8); cr.line_to(0.6, 0.6); cr.line_to(-0.7, 0.6); cr.close_path()
    cr.set_source_rgba(*acc, 0.55); cr.fill_preserve(); cr.set_source_rgb(*ink); cr.stroke()
    cr.set_line_width(0.09); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_source_rgb(*ink)
    cr.move_to(-1.0, 0.05); cr.line_to(-0.3, 0.2); cr.stroke()
    for i, h in enumerate((0.0, 0.1, 0.2, 0.3, 0.55, 0.75)):
        cr.set_source_rgb(*hsl(h, 0.9, 0.6)); y = 0.0 + i * 0.12
        cr.move_to(0.38, 0.12 + i * 0.03); cr.line_to(1.0, -0.15 + y); cr.stroke()


def mountain(cr, ink, acc):
    cr.set_source_rgb(*acc); cr.arc(0.5, -0.55, 0.28, 0, 7); cr.fill()
    cr.set_source_rgb(*ink)
    cr.move_to(-1, 0.8); cr.line_to(-0.3, -0.45); cr.line_to(0.2, 0.3); cr.line_to(0.5, -0.05); cr.line_to(1, 0.8); cr.close_path(); cr.fill()
    cr.set_source_rgba(0, 0, 0, 0.2); cr.move_to(-0.3, -0.45); cr.line_to(0.2, 0.3); cr.line_to(-0.2, 0.8); cr.line_to(-0.35, 0.1); cr.close_path(); cr.fill()
    cr.set_source_rgb(1, 1, 1); cr.move_to(-0.3, -0.45); cr.line_to(-0.52, -0.05); cr.line_to(-0.38, -0.12); cr.line_to(-0.28, 0.0); cr.line_to(-0.18, -0.15); cr.line_to(-0.08, -0.06); cr.close_path(); cr.fill()


GLYPHS = [atom, helix, planet, moon, eye, bulb, flask, compass, comet, galaxy, sun, leaf, prism, mountain]


SCHEMES = ("dark", "dark", "bright", "pastel", "neon", "sunset", "mono")


def palette(rng):
    """Random colour scheme -> (bg1, bg2, ink, accent, glow). Mixes dark/bright/pastel/neon/sunset looks,
    with the glyph ink chosen for contrast (light ink on dark, dark ink on pastel)."""
    h = rng.random()
    scheme = rng.choice(SCHEMES)
    harmony = rng.choice((0.5, 1 / 3, -1 / 3, 0.25, 0.08))                 # complementary/triadic/split/analogous
    if scheme == "dark":
        bg1 = hsl(h, rng.uniform(0.4, 0.85), rng.uniform(0.12, 0.26))
        bg2 = hsl(h + rng.choice((0.08, -0.08, 0.15, -0.15)), rng.uniform(0.5, 0.9), rng.uniform(0.32, 0.5))
        ink, acc = CREAM, hsl(h + harmony, rng.uniform(0.7, 1.0), rng.uniform(0.62, 0.8))
    elif scheme == "bright":
        bg1 = hsl(h, rng.uniform(0.7, 1.0), rng.uniform(0.42, 0.52))
        bg2 = hsl(h + rng.choice((0.1, -0.1, 0.2)), rng.uniform(0.75, 1.0), rng.uniform(0.55, 0.65))
        ink, acc = (1.0, 1.0, 1.0), hsl(h + harmony + 0.5, 0.95, 0.88)
    elif scheme == "pastel":
        bg1 = hsl(h, rng.uniform(0.5, 0.8), rng.uniform(0.78, 0.88))
        bg2 = hsl(h + rng.choice((0.08, -0.08, 0.14)), rng.uniform(0.5, 0.8), rng.uniform(0.68, 0.78))
        ink, acc = hsl(h + 0.5, rng.uniform(0.35, 0.6), 0.2), hsl(h + harmony, 0.8, 0.42)
    elif scheme == "neon":
        bg1 = hsl(h, rng.uniform(0.15, 0.4), rng.uniform(0.05, 0.1))
        bg2 = hsl(h + 0.5, rng.uniform(0.3, 0.6), rng.uniform(0.12, 0.2))
        ink, acc = hsl(h + 0.5, 1.0, 0.62), hsl(h + 0.5 + harmony, 1.0, 0.6)
    elif scheme == "sunset":
        warm = rng.uniform(0.0, 0.12)
        bg1 = hsl(warm, rng.uniform(0.75, 1.0), rng.uniform(0.42, 0.55))
        bg2 = hsl(rng.uniform(0.72, 0.9), rng.uniform(0.6, 0.9), rng.uniform(0.22, 0.34))
        ink, acc = (1.0, 0.96, 0.88), hsl(warm + 0.12, 1.0, 0.75)
    else:   # mono: near-grey tinted background, one punchy accent
        bg1 = hsl(h, rng.uniform(0.05, 0.2), rng.uniform(0.08, 0.14))
        bg2 = hsl(h, rng.uniform(0.1, 0.3), rng.uniform(0.2, 0.3))
        ink, acc = (0.96, 0.96, 0.96), hsl(h + harmony, 1.0, 0.58)
    return bg1, bg2, ink, acc, h, scheme


def _background(cr, rng, size, bg1, bg2, h, scheme):
    r = size * 0.19
    cr.new_sub_path()
    for cx, cy, a0 in ((size - r, r, -90), (size - r, size - r, 0), (r, size - r, 90), (r, r, 180)):
        cr.arc(cx, cy, r, math.radians(a0), math.radians(a0 + 90))
    cr.close_path(); cr.clip()
    if rng.random() < 0.3:                                                   # radial instead of linear
        g = cairo.RadialGradient(size * rng.uniform(0.2, 0.8), size * rng.uniform(0.2, 0.8), 0, size / 2, size / 2, size * 0.8)
        g.add_color_stop_rgb(0, *bg2); g.add_color_stop_rgb(1, *bg1)
    else:
        ang = rng.uniform(0, 2 * math.pi)
        g = cairo.LinearGradient(size / 2 - math.cos(ang) * size / 2, size / 2 - math.sin(ang) * size / 2,
                                 size / 2 + math.cos(ang) * size / 2, size / 2 + math.sin(ang) * size / 2)
        g.add_color_stop_rgb(0, *bg1); g.add_color_stop_rgb(1, *bg2)
    cr.set_source(g); cr.paint()
    dots = rng.randint(14, 34) if scheme not in ("pastel",) else rng.randint(6, 16)
    for _ in range(dots):                                                   # stars / speckles
        cr.set_source_rgba(*((1, 1, 1) if scheme != "pastel" else (1, 1, 1)), rng.uniform(0.25, 0.8))
        cr.arc(rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0.4, 1.4), 0, 7); cr.fill()
    glow = cairo.RadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size * 0.55)
    glow.add_color_stop_rgba(0, *hsl(h + 0.05, 0.8, 0.8 if scheme == "pastel" else 0.72, 0.38)); glow.add_color_stop_rgba(1, 0, 0, 0, 0)
    cr.set_source(glow); cr.paint()


def render_surface(seed=None, glyph=None, size=SIZE):
    rng = random.Random(seed)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr = cairo.Context(surf)
    bg1, bg2, ink, acc, h, scheme = palette(rng)
    _background(cr, rng, size, bg1, bg2, h, scheme)
    fn = glyph if glyph is not None else rng.choice(GLYPHS)
    cr.translate(size / 2, size / 2)
    s = size * 0.36
    cr.scale(s, s)
    cr.rotate(rng.uniform(-0.12, 0.12) if fn in (atom, helix, compass, eye, sun) else 0)
    fn(cr, ink, acc)
    return surf


def render(seed=None, glyph=None, directory=None):
    """Render one image to a PNG file in the cache directory and return its path."""
    d = Path(directory) if directory else CACHE
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"n{time.time_ns()}.png"
    render_surface(seed, glyph).write_to_png(str(path))
    for old in sorted(d.glob("n*.png"), key=lambda p: p.stat().st_mtime)[:-KEEP]:
        old.unlink(missing_ok=True)
    return str(path)


def contact_sheet(path, cols=7, rows=6, seed=1):
    """All glyphs across several palettes, drawn at full size plus a 48 px row, for visual review."""
    cell, pad = SIZE, 8
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * (cell + pad) + pad, rows * (cell + pad) + pad + 64)
    cr = cairo.Context(surf); cr.set_source_rgb(0.16, 0.16, 0.18); cr.paint()
    for i in range(cols * rows):
        s = render_surface(seed * 1000 + i, GLYPHS[i % len(GLYPHS)])
        x, y = pad + (i % cols) * (cell + pad), pad + (i // cols) * (cell + pad)
        cr.set_source_surface(s, x, y); cr.paint()
    y = rows * (cell + pad) + pad + 8                                     # 48 px preview strip (real banner size)
    for i in range(len(GLYPHS)):
        cr.save(); cr.translate(pad + i * 56, y); cr.scale(48 / cell, 48 / cell)
        cr.set_source_surface(render_surface(seed * 77 + i, GLYPHS[i]), 0, 0); cr.paint(); cr.restore()
    surf.write_to_png(str(path))
    return str(path)
