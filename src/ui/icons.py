"""
Vector icon set, drawn with Pillow and cached as CTkImages.

Tk has no SVG support and emoji glyphs render differently on every machine
(and look like clip art), so every icon in the app is drawn here on a 24x24
grid at 4x supersampling and scaled down. That gives clean anti-aliased
strokes that match the rest of the interface and can be tinted to any colour.
"""

from PIL import Image, ImageDraw
import customtkinter as ctk

GRID = 24.0
SS = 4          # supersampling factor
_cache = {}


def _new(px):
    img = Image.new("RGBA", (px * SS, px * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _u(px):
    """Pixels per grid unit at the supersampled size."""
    return px * SS / GRID


# --------------------------------------------------------------------------
# Individual glyphs. Each receives the draw context, a unit scale and colour.
# --------------------------------------------------------------------------

SHIELD_PATH = [(12, 2.2), (20.4, 5.4), (20.4, 11.2), (19.1, 15.0),
               (16.3, 18.2), (12, 21.4), (7.7, 18.2), (4.9, 15.0),
               (3.6, 11.2), (3.6, 5.4), (12, 2.2)]


def _shield(d, u, c, w):
    d.line([(x * u, y * u) for x, y in SHIELD_PATH],
           fill=c, width=w, joint="curve")


def _shield_check(d, u, c, w):
    _shield(d, u, c, w)
    d.line([(8 * u, 11.5 * u), (11 * u, 14.5 * u), (16.5 * u, 8.5 * u)],
           fill=c, width=w, joint="curve")


def _radar(d, u, c, w):
    d.ellipse([3 * u, 3 * u, 21 * u, 21 * u], outline=c, width=w)
    d.ellipse([8 * u, 8 * u, 16 * u, 16 * u], outline=c, width=w)
    d.line([(12 * u, 12 * u), (19 * u, 6 * u)], fill=c, width=w)
    d.ellipse([10.6 * u, 10.6 * u, 13.4 * u, 13.4 * u], fill=c)


def _search(d, u, c, w):
    d.ellipse([3.5 * u, 3.5 * u, 16.5 * u, 16.5 * u], outline=c, width=w)
    d.line([(15.5 * u, 15.5 * u), (20.5 * u, 20.5 * u)], fill=c, width=w)


def _vault(d, u, c, w):
    d.rounded_rectangle([3.5 * u, 10 * u, 20.5 * u, 21 * u],
                        radius=2 * u, outline=c, width=w)
    d.arc([7 * u, 3 * u, 17 * u, 14 * u], 180, 360, fill=c, width=w)
    d.ellipse([10.8 * u, 14.3 * u, 13.2 * u, 16.7 * u], fill=c)
    d.line([(12 * u, 16 * u), (12 * u, 18.4 * u)], fill=c, width=w)


def _folder(d, u, c, w):
    d.line([(3 * u, 19.5 * u), (3 * u, 5.5 * u), (9.5 * u, 5.5 * u),
            (11.5 * u, 8 * u), (21 * u, 8 * u), (21 * u, 19.5 * u),
            (3 * u, 19.5 * u)], fill=c, width=w, joint="curve")
    d.line([(6 * u, 12 * u), (13 * u, 12 * u)], fill=c, width=w)
    d.line([(6 * u, 15.5 * u), (10 * u, 15.5 * u)], fill=c, width=w)


def _cloud(d, u, c, w):
    d.arc([4 * u, 9.5 * u, 12 * u, 17.5 * u], 95, 265, fill=c, width=w)
    d.arc([7 * u, 6 * u, 17 * u, 16 * u], 195, 345, fill=c, width=w)
    d.arc([12 * u, 9.5 * u, 20 * u, 17.5 * u], 275, 85, fill=c, width=w)
    d.line([(8 * u, 17.5 * u), (16 * u, 17.5 * u)], fill=c, width=w)


def _gear(d, u, c, w):
    import math
    cx = cy = 12 * u
    for i in range(8):
        a = math.radians(i * 45)
        d.line([(cx + math.cos(a) * 6.9 * u, cy + math.sin(a) * 6.9 * u),
                (cx + math.cos(a) * 9.4 * u, cy + math.sin(a) * 9.4 * u)],
               fill=c, width=int(w * 1.35))
    d.ellipse([cx - 6.4 * u, cy - 6.4 * u, cx + 6.4 * u, cy + 6.4 * u],
              outline=c, width=w)
    d.ellipse([cx - 2.6 * u, cy - 2.6 * u, cx + 2.6 * u, cy + 2.6 * u],
              outline=c, width=w)


def _alert(d, u, c, w):
    d.line([(12 * u, 3 * u), (22 * u, 20 * u), (2 * u, 20 * u), (12 * u, 3 * u)],
           fill=c, width=w, joint="curve")
    d.line([(12 * u, 9.5 * u), (12 * u, 14.5 * u)], fill=c, width=w)
    d.ellipse([11 * u, 16.2 * u, 13 * u, 18.2 * u], fill=c)


def _check(d, u, c, w):
    d.line([(4 * u, 12.5 * u), (9.5 * u, 18 * u), (20 * u, 6.5 * u)],
           fill=c, width=w, joint="curve")


def _cross(d, u, c, w):
    d.line([(6 * u, 6 * u), (18 * u, 18 * u)], fill=c, width=w)
    d.line([(18 * u, 6 * u), (6 * u, 18 * u)], fill=c, width=w)


def _trash(d, u, c, w):
    d.line([(4 * u, 6.5 * u), (20 * u, 6.5 * u)], fill=c, width=w)
    d.line([(9 * u, 6.5 * u), (9 * u, 3.5 * u), (15 * u, 3.5 * u),
            (15 * u, 6.5 * u)], fill=c, width=w, joint="curve")
    d.line([(6 * u, 6.5 * u), (7.3 * u, 20.5 * u), (16.7 * u, 20.5 * u),
            (18 * u, 6.5 * u)], fill=c, width=w, joint="curve")
    d.line([(10.3 * u, 10 * u), (10.6 * u, 17 * u)], fill=c, width=w)
    d.line([(13.7 * u, 10 * u), (13.4 * u, 17 * u)], fill=c, width=w)


def _arc_arrow(d, u, c, w, cx, cy, r, start, end, head="end", size=3.4):
    """Circular arc with a solid triangular tip on one end, following the
    tangent of the sweep so the arrow points the way the arc travels."""
    import math
    d.arc([(cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u],
          start, end, fill=c, width=w)
    theta = math.radians(end if head == "end" else start)
    px, py = cx + r * math.cos(theta), cy + r * math.sin(theta)
    dx, dy = (-math.sin(theta), math.cos(theta))
    if head == "start":
        dx, dy = -dx, -dy
    ang = math.atan2(dy, dx)
    pts = [(px * u, py * u)]
    for off in (150, -150):
        a = ang + math.radians(off)
        pts.append(((px + math.cos(a) * size) * u,
                    (py + math.sin(a) * size) * u))
    d.polygon(pts, fill=c)


def _restore(d, u, c, w):
    _arc_arrow(d, u, c, w, 12, 12.5, 8, 200, 140, head="start")


def _refresh(d, u, c, w):
    _arc_arrow(d, u, c, w, 12, 12, 7.6, 25, 155, head="end", size=3.0)
    _arc_arrow(d, u, c, w, 12, 12, 7.6, 205, 335, head="end", size=3.0)


def _file(d, u, c, w):
    d.line([(6 * u, 2.5 * u), (14 * u, 2.5 * u), (19 * u, 7.5 * u),
            (19 * u, 21.5 * u), (6 * u, 21.5 * u), (6 * u, 2.5 * u)],
           fill=c, width=w, joint="curve")
    d.line([(14 * u, 2.5 * u), (14 * u, 7.5 * u), (19 * u, 7.5 * u)],
           fill=c, width=w, joint="curve")


def _bolt(d, u, c, w):
    d.line([(13.5 * u, 2 * u), (5 * u, 13.5 * u), (11 * u, 13.5 * u),
            (10 * u, 22 * u), (19 * u, 10 * u), (13 * u, 10 * u),
            (13.5 * u, 2 * u)], fill=c, width=w, joint="curve")


def _chip(d, u, c, w):
    d.rounded_rectangle([6 * u, 6 * u, 18 * u, 18 * u], radius=1.5 * u,
                        outline=c, width=w)
    d.rounded_rectangle([9.5 * u, 9.5 * u, 14.5 * u, 14.5 * u],
                        radius=1 * u, outline=c, width=w)
    for p in (9, 12, 15):
        d.line([(p * u, 2.5 * u), (p * u, 6 * u)], fill=c, width=w)
        d.line([(p * u, 18 * u), (p * u, 21.5 * u)], fill=c, width=w)
        d.line([(2.5 * u, p * u), (6 * u, p * u)], fill=c, width=w)
        d.line([(18 * u, p * u), (21.5 * u, p * u)], fill=c, width=w)


def _clock(d, u, c, w):
    d.ellipse([3 * u, 3 * u, 21 * u, 21 * u], outline=c, width=w)
    d.line([(12 * u, 7 * u), (12 * u, 12 * u), (16 * u, 14 * u)],
           fill=c, width=w, joint="curve")


def _biohazard(d, u, c, w):
    import math
    cx = cy = 12 * u
    for i in range(3):
        a = math.radians(90 + i * 120)
        ox, oy = cx + math.cos(a) * 6.2 * u, cy - math.sin(a) * 6.2 * u
        d.ellipse([ox - 4.1 * u, oy - 4.1 * u, ox + 4.1 * u, oy + 4.1 * u],
                  outline=c, width=w)
    d.ellipse([cx - 2.4 * u, cy - 2.4 * u, cx + 2.4 * u, cy + 2.4 * u],
              outline=c, width=w)


def _eye(d, u, c, w):
    d.ellipse([2.5 * u, 6.5 * u, 21.5 * u, 17.5 * u], outline=c, width=w)
    d.ellipse([8.5 * u, 8.5 * u, 15.5 * u, 15.5 * u], outline=c, width=w)
    d.ellipse([10.6 * u, 10.6 * u, 13.4 * u, 13.4 * u], fill=c)


def _play(d, u, c, w):
    d.polygon([(8 * u, 4.5 * u), (19.5 * u, 12 * u), (8 * u, 19.5 * u)], fill=c)


def _plus(d, u, c, w):
    d.line([(12 * u, 5 * u), (12 * u, 19 * u)], fill=c, width=w)
    d.line([(5 * u, 12 * u), (19 * u, 12 * u)], fill=c, width=w)


def _key(d, u, c, w):
    d.ellipse([3.5 * u, 10 * u, 12.5 * u, 19 * u], outline=c, width=w)
    d.line([(10.8 * u, 12.2 * u), (20.5 * u, 4.5 * u)], fill=c, width=w)
    d.line([(18.4 * u, 6.2 * u), (20.3 * u, 8.4 * u)], fill=c, width=w)
    d.line([(15.7 * u, 8.4 * u), (17.6 * u, 10.6 * u)], fill=c, width=w)


def _bell(d, u, c, w):
    d.line([(6 * u, 17 * u), (6 * u, 10.5 * u)], fill=c, width=w)
    d.arc([6 * u, 3.5 * u, 18 * u, 17.5 * u], 180, 360, fill=c, width=w)
    d.line([(18 * u, 10.5 * u), (18 * u, 17 * u)], fill=c, width=w)
    d.line([(3.5 * u, 17 * u), (20.5 * u, 17 * u)], fill=c, width=w)
    d.arc([10 * u, 17.5 * u, 14 * u, 21.5 * u], 0, 180, fill=c, width=w)


GLYPHS = {
    "shield": _shield, "shield_check": _shield_check, "radar": _radar,
    "search": _search, "vault": _vault, "folder": _folder, "cloud": _cloud,
    "gear": _gear, "alert": _alert, "check": _check, "cross": _cross,
    "trash": _trash, "restore": _restore, "refresh": _refresh, "file": _file,
    "bolt": _bolt, "chip": _chip, "clock": _clock, "biohazard": _biohazard,
    "eye": _eye, "play": _play, "plus": _plus, "key": _key, "bell": _bell,
}


def render(name, size=20, color="#E9EEF3", stroke=1.7):
    """Return a PIL image of the named glyph."""
    img, d = _new(size)
    u = _u(size)
    w = max(1, int(round(stroke * u)))
    GLYPHS[name](d, u, color, w)
    return img.resize((size, size), Image.LANCZOS)


def icon(name, size=20, color="#E9EEF3", stroke=1.7):
    """Return a cached CTkImage of the named glyph."""
    key = (name, size, color, stroke)
    if key not in _cache:
        img = render(name, size, color, stroke)
        _cache[key] = ctk.CTkImage(light_image=img, dark_image=img,
                                   size=(size, size))
    return _cache[key]
