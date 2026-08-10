"""
Pillow-rendered artwork for the interface.

Tk's own canvas draws circles and arcs without anti-aliasing, which looks
rough next to text. Everything curved in this app is therefore painted with
Pillow at 2-3x size, filtered down, and handed to Tk as an image. Same idea
as drawing to a retina buffer.
"""

import math
from PIL import Image, ImageDraw, ImageFilter
import customtkinter as ctk

from . import theme as T
from .icons import SHIELD_PATH


def _rgba(hex_color, alpha):
    return T.rgb(hex_color, alpha)


def _blank(px, ss):
    img = Image.new("RGBA", (px * ss, px * ss), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


# --------------------------------------------------------------------------
# Status dial: tick ring, sweep, shield
# --------------------------------------------------------------------------

def status_dial(size, color, glyph="check", progress=1.0, ss=3):
    """The dashboard hero graphic. Returns a PIL RGBA image.

    color    accent colour for the current verdict
    glyph    'check' | 'alert' | 'scan' | 'idle'
    progress fraction of the outer arc that is filled
    """
    S = size * ss
    img, d = _blank(size, ss)
    c = size * ss / 2.0

    # Soft bloom behind everything
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([c - S * 0.30, c - S * 0.30, c + S * 0.30, c + S * 0.30],
               fill=_rgba(color, 46))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.075))
    img.alpha_composite(glow)

    # Tick ring
    r_out, r_in = S * 0.470, S * 0.436
    for i in range(120):
        a = math.radians(i * 3 - 90)
        major = i % 10 == 0
        ro = r_out if not major else r_out + S * 0.012
        ri = r_in if not major else r_in - S * 0.008
        col = _rgba(T.C["line_bright"], 210 if major else 120)
        d.line([(c + math.cos(a) * ri, c + math.sin(a) * ri),
                (c + math.cos(a) * ro, c + math.sin(a) * ro)],
               fill=col, width=max(1, int(ss * 0.9)))

    # Base ring + progress arc
    rr = S * 0.395
    d.ellipse([c - rr, c - rr, c + rr, c + rr],
              outline=_rgba(T.C["line"], 255), width=max(1, int(ss)))
    if progress > 0:
        d.arc([c - rr, c - rr, c + rr, c + rr], -90, -90 + 360 * progress,
              fill=_rgba(color, 235), width=max(2, int(ss * 2.2)))

    # Inner plate
    ri2 = S * 0.335
    d.ellipse([c - ri2, c - ri2, c + ri2, c + ri2],
              fill=_rgba(T.C["surface_2"], 235),
              outline=_rgba(T.C["line"], 255), width=max(1, int(ss)))

    # Shield, scaled from the 24-unit icon grid
    span = S * 0.40
    u = span / 24.0
    ox, oy = c - span / 2, c - span / 2 - S * 0.005
    pts = [(ox + x * u, oy + y * u) for x, y in SHIELD_PATH]
    d.polygon(pts, fill=_rgba(color, 34))
    d.line(pts, fill=_rgba(color, 240), width=max(2, int(ss * 1.6)),
           joint="curve")

    # Glyph inside the shield
    gw = max(2, int(ss * 2.0))
    if glyph == "check":
        d.line([(ox + 8.2 * u, oy + 11.8 * u), (ox + 10.9 * u, oy + 14.6 * u),
                (ox + 16.2 * u, oy + 8.6 * u)],
               fill=_rgba(color, 255), width=gw, joint="curve")
    elif glyph == "alert":
        d.line([(ox + 12 * u, oy + 7.4 * u), (ox + 12 * u, oy + 13.6 * u)],
               fill=_rgba(color, 255), width=gw)
        d.ellipse([ox + 10.8 * u, oy + 15.4 * u, ox + 13.2 * u, oy + 17.8 * u],
                  fill=_rgba(color, 255))
    elif glyph == "scan":
        for k, rad in enumerate((2.2, 4.2, 6.2)):
            d.arc([ox + (12 - rad) * u, oy + (12 - rad) * u,
                   ox + (12 + rad) * u, oy + (12 + rad) * u],
                  -55, 55, fill=_rgba(color, 255 - k * 55), width=gw)
        d.ellipse([ox + 9.0 * u, oy + 10.6 * u, ox + 10.8 * u, oy + 12.4 * u],
                  fill=_rgba(color, 255))
    else:  # idle
        for k in (-1, 0, 1):
            d.ellipse([ox + (11.1 + k * 2.6) * u, oy + 11.1 * u,
                       ox + (12.9 + k * 2.6) * u, oy + 12.9 * u],
                      fill=_rgba(color, 190))

    return img.resize((size, size), Image.LANCZOS)


def radar_sweep(size, color, width_deg=110, ss=2):
    """A single wedge of light, rotated at runtime to animate the dial."""
    S = size * ss
    img, d = _blank(size, ss)
    c = S / 2.0
    r = S * 0.385
    steps = 46
    for i in range(steps):
        a0 = -width_deg + (width_deg / steps) * i
        a1 = a0 + (width_deg / steps) + 0.7
        alpha = int(105 * (i / steps) ** 2.1)
        if alpha <= 0:
            continue
        d.pieslice([c - r, c - r, c + r, c + r], a0, a1,
                   fill=_rgba(color, alpha))
    d.line([(c, c), (c + r, c)], fill=_rgba(color, 150),
           width=max(1, int(ss * 1.2)))
    img = img.filter(ImageFilter.GaussianBlur(ss * 0.9))
    return img.resize((size, size), Image.LANCZOS)


# --------------------------------------------------------------------------
# Confidence dial used on the scan result card
# --------------------------------------------------------------------------

def confidence_dial(size, value, color, ss=3):
    """270 degree gauge. value is 0-100."""
    S = size * ss
    img, d = _blank(size, ss)
    c = S / 2.0
    r = S * 0.40
    start, sweep = 135, 270
    w = max(3, int(S * 0.055))

    d.arc([c - r, c - r, c + r, c + r], start, start + sweep,
          fill=_rgba(T.C["line"], 255), width=w)

    frac = max(0.0, min(1.0, value / 100.0))
    if frac > 0:
        d.arc([c - r, c - r, c + r, c + r], start, start + sweep * frac,
              fill=_rgba(color, 255), width=w)
        # bright cap on the leading edge
        a = math.radians(start + sweep * frac)
        d.ellipse([c + math.cos(a) * r - w * 0.55, c + math.sin(a) * r - w * 0.55,
                   c + math.cos(a) * r + w * 0.55, c + math.sin(a) * r + w * 0.55],
                  fill=_rgba(color, 255))

    # threshold ticks at 70 and 95
    for mark in (70, 95):
        a = math.radians(start + sweep * (mark / 100.0))
        r1, r2 = r + w * 0.62, r + w * 1.25
        d.line([(c + math.cos(a) * r1, c + math.sin(a) * r1),
                (c + math.cos(a) * r2, c + math.sin(a) * r2)],
               fill=_rgba(T.C["text_faint"], 220), width=max(1, int(ss)))

    return img.resize((size, size), Image.LANCZOS)


# --------------------------------------------------------------------------
# Small charts and panels
# --------------------------------------------------------------------------

def sparkbars(w, h, values, color, dim=None, ss=3):
    """Tiny bar chart for stat tiles."""
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if not values:
        return img.resize((w, h), Image.LANCZOS)
    peak = max(values) or 1
    n = len(values)
    gap = w * ss * 0.30 / n
    bw = (w * ss - gap * (n - 1)) / n
    for i, v in enumerate(values):
        bh = max(ss * 1.5, (v / peak) * h * ss)
        x0 = i * (bw + gap)
        col = color if i >= n - 3 else (dim or T.C["line_bright"])
        d.rounded_rectangle([x0, h * ss - bh, x0 + bw, h * ss],
                            radius=bw * 0.35, fill=_rgba(col, 255))
    return img.resize((w, h), Image.LANCZOS)


def dashed_frame(w, h, color, radius=16, dash=9, gap=7, width=2, ss=2):
    """Rounded rectangle with a dashed outline, for the drop zone."""
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    W, H, R = w * ss, h * ss, radius * ss
    lw = max(1, int(width * ss))
    inset = lw / 2 + 1

    # Walk the rounded outline and stamp dashes along it.
    path = []
    steps_arc = 14
    corners = [(W - inset - R, H - inset - R, 0, 90),
               (inset + R, H - inset - R, 90, 180),
               (inset + R, inset + R, 180, 270),
               (W - inset - R, inset + R, 270, 360)]
    edges = [((W - inset, inset + R), (W - inset, H - inset - R)),
             ((W - inset - R, H - inset), (inset + R, H - inset)),
             ((inset, H - inset - R), (inset, inset + R)),
             ((inset + R, inset), (W - inset - R, inset))]
    order = [edges[0], corners[0], edges[1], corners[1],
             edges[2], corners[2], edges[3], corners[3]]
    for seg in order:
        if len(seg) == 2:
            (x0, y0), (x1, y1) = seg
            length = math.hypot(x1 - x0, y1 - y0)
            n = max(2, int(length / (ss * 2)))
            for i in range(n + 1):
                t = i / n
                path.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
        else:
            cx, cy, a0, a1 = seg
            for i in range(steps_arc + 1):
                a = math.radians(a0 + (a1 - a0) * i / steps_arc)
                path.append((cx + math.cos(a) * R, cy + math.sin(a) * R))

    on = dash * ss
    off = gap * ss
    travelled = 0.0
    for i in range(1, len(path)):
        x0, y0 = path[i - 1]
        x1, y1 = path[i]
        seg_len = math.hypot(x1 - x0, y1 - y0)
        if seg_len == 0:
            continue
        if (travelled % (on + off)) < on:
            d.line([x0, y0, x1, y1], fill=_rgba(color, 255), width=lw)
        travelled += seg_len
    return img.resize((w, h), Image.LANCZOS)


def hairline_grid(w, h, color, step=26, ss=1):
    """Very faint blueprint grid used behind hero panels."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x in range(0, w, step):
        d.line([(x, 0), (x, h)], fill=_rgba(color, 26), width=1)
    for y in range(0, h, step):
        d.line([(0, y), (w, y)], fill=_rgba(color, 26), width=1)
    return img


def to_ctk(img, size=None):
    size = size or img.size
    return ctk.CTkImage(light_image=img, dark_image=img, size=size)
