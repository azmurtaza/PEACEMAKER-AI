"""
Design tokens for the Peacemaker AI interface.

Everything visual in the app pulls from this file: colours, spacing, radii,
type scale. Change a value here and the whole interface follows.

The palette is built around the Peacemaker helmet: brushed graphite with a
mint-chrome highlight. Status colours (green / amber / red) are reserved for
verdicts only, so a red on screen always means the same thing.
"""

import customtkinter as ctk
import tkinter.font as tkfont


# --------------------------------------------------------------------------
# Colour
# --------------------------------------------------------------------------

C = {
    # Backgrounds, darkest to lightest
    "void":       "#07090B",   # window behind everything
    "base":       "#0C0F12",   # page background
    "surface":    "#12171B",   # cards
    "surface_2":  "#171D22",   # nested panels
    "raised":     "#1E262D",   # inputs, chips
    "hover":      "#26303880",  # hover wash (with alpha-ish blend baked in)
    "hover_solid": "#263038",

    # Hairlines
    "line":       "#222B32",
    "line_soft":  "#192026",
    "line_bright": "#31404A",

    # Type
    "text":       "#E9EEF3",
    "text_dim":   "#94A3B0",
    "text_faint": "#5E6C78",

    # Brand accent, taken from the helmet's mint chrome
    "mint":       "#57E0C8",
    "mint_deep":  "#1E9C87",
    "mint_dark":  "#0E3B36",

    # Secondary accent
    "steel":      "#6FA5D8",
    "steel_dark": "#16283A",

    # Verdicts
    "ok":         "#3ED9A4",
    "ok_dark":    "#0E3A2C",
    "warn":       "#F5B33C",
    "warn_dark":  "#3B2C0D",
    "danger":     "#FF4E63",
    "danger_dark": "#3C1119",
    "danger_hi":  "#FF6E80",
    "idle":       "#54636E",
}

# Aliases kept so older call sites keep working.
COLORS = {
    "bg_primary": C["base"],
    "bg_secondary": C["surface"],
    "accent": C["mint"],
    "success": C["ok"],
    "danger": C["danger"],
    "warning": C["warn"],
    "text_primary": C["text"],
    "text_secondary": C["text_dim"],
    "border": C["line"],
}


# --------------------------------------------------------------------------
# Spacing / geometry
# --------------------------------------------------------------------------

SP = {"xs": 4, "sm": 8, "md": 14, "lg": 22, "xl": 32, "xxl": 46}
RAD = {"sm": 6, "md": 10, "lg": 16, "xl": 22, "pill": 999}

RAIL_W = 246          # left navigation rail
TOPBAR_H = 74         # in-app header strip
CONTENT_PAD = 28


# --------------------------------------------------------------------------
# Type
# --------------------------------------------------------------------------

_UI_STACK = ["Segoe UI Variable Text", "Segoe UI", "Inter", "Roboto",
             "Helvetica Neue", "DejaVu Sans", "TkDefaultFont"]
_MONO_STACK = ["Cascadia Mono", "JetBrains Mono", "Consolas", "SF Mono",
               "Roboto Mono", "DejaVu Sans Mono", "TkFixedFont"]

_resolved = {}


def _pick(stack):
    """Return the first font family the machine actually has installed."""
    try:
        have = {f.lower() for f in tkfont.families()}
    except Exception:
        return stack[-1]
    for name in stack:
        if name.lower() in have:
            return name
    return stack[-1]


def ui_family():
    if "ui" not in _resolved:
        _resolved["ui"] = _pick(_UI_STACK)
    return _resolved["ui"]


def mono_family():
    if "mono" not in _resolved:
        _resolved["mono"] = _pick(_MONO_STACK)
    return _resolved["mono"]


def font(size=13, weight="normal", mono=False, slant="roman"):
    return ctk.CTkFont(
        family=mono_family() if mono else ui_family(),
        size=size,
        weight=weight,
        slant=slant,
    )


# Named roles, so sizes stay consistent between pages.
def f_display():  return font(30, "bold")
def f_title():    return font(21, "bold")
def f_heading():  return font(15, "bold")
def f_body():     return font(13)
def f_body_bold(): return font(13, "bold")
def f_small():    return font(12)
def f_micro():    return font(11)
def f_eyebrow():  return font(10, "bold")
def f_number():   return font(26, "bold", mono=True)
def f_number_sm(): return font(16, "bold", mono=True)
def f_code():     return font(12, mono=True)


def track(text, space=" "):
    """Fake letter-spacing for small caps labels. Tk has no tracking control,
    so we wedge a thin space between characters."""
    return space.join(text)


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def mix(hex_a, hex_b, t):
    """Blend two hex colours. t=0 returns a, t=1 returns b."""
    a = tuple(int(hex_a[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(hex_b[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rgb(hex_color, alpha=255):
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5)) + (alpha,)


# Verdict -> (accent colour, wash colour, label)
VERDICT = {
    "benign":     (C["ok"], C["ok_dark"], "CLEAN"),
    "suspicious": (C["warn"], C["warn_dark"], "SUSPICIOUS"),
    "malware":    (C["danger"], C["danger_dark"], "MALICIOUS"),
    "idle":       (C["idle"], C["line_soft"], "IDLE"),
    "scanning":   (C["steel"], C["steel_dark"], "SCANNING"),
}
