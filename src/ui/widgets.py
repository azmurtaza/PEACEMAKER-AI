"""
Reusable interface pieces built on customtkinter.

These are the building blocks the pages are assembled from: cards, stat
tiles, the animated status dial, the confidence gauge, nav items, chips and
so on. Keeping them here means a page file reads like a layout, not like a
pile of widget configuration.
"""

import customtkinter as ctk
from PIL import Image

from . import theme as T
from . import graphics as G
from .icons import icon


# --------------------------------------------------------------------------
# Utilities
# --------------------------------------------------------------------------

def bind_tree(widget, sequence, handler):
    """Bind an event on a widget and everything inside it. Tk delivers mouse
    events to the deepest child, so a card needs its children bound too."""
    widget.bind(sequence, handler)
    for child in widget.winfo_children():
        bind_tree(child, sequence, handler)


def clear(container):
    for child in container.winfo_children():
        child.destroy()


# --------------------------------------------------------------------------
# Containers
# --------------------------------------------------------------------------

class Card(ctk.CTkFrame):
    """Standard raised panel: one surface colour, one hairline, one radius."""

    def __init__(self, master, tone="surface", border=True, radius=None, **kw):
        super().__init__(
            master,
            fg_color=T.C[tone],
            corner_radius=radius if radius is not None else T.RAD["lg"],
            border_width=1 if border else 0,
            border_color=T.C["line"],
            **kw,
        )


class Divider(ctk.CTkFrame):
    def __init__(self, master, vertical=False, tone="line", **kw):
        super().__init__(
            master,
            width=1 if vertical else 0,
            height=0 if vertical else 1,
            fg_color=T.C[tone],
            corner_radius=0,
            **kw,
        )


def eyebrow(master, text, color=None):
    """Small tracked upper-case label used above headings."""
    return ctk.CTkLabel(
        master,
        text=T.track(text.upper()),
        font=T.f_eyebrow(),
        text_color=color or T.C["text_faint"],
        anchor="w",
    )


def heading(master, text, size=None):
    return ctk.CTkLabel(
        master, text=text,
        font=T.font(size, "bold") if size else T.f_title(),
        text_color=T.C["text"], anchor="w",
    )


def body(master, text, dim=True, wrap=0, **kw):
    return ctk.CTkLabel(
        master, text=text, font=T.f_body(),
        text_color=T.C["text_dim"] if dim else T.C["text"],
        anchor="w", justify="left", wraplength=wrap, **kw,
    )


# --------------------------------------------------------------------------
# Buttons
# --------------------------------------------------------------------------

def primary_button(master, text, command=None, icon_name=None, height=42,
                   color=None, **kw):
    color = color or T.C["mint"]
    btn = ctk.CTkButton(
        master, text="  " + text if icon_name else text, command=command,
        height=height, corner_radius=T.RAD["md"],
        fg_color=color, hover_color=T.mix(color, "#000000", 0.18),
        text_color=T.C["void"], font=T.font(13, "bold"),
        image=icon(icon_name, 18, T.C["void"]) if icon_name else None,
        compound="left", **kw,
    )
    return btn


def ghost_button(master, text, command=None, icon_name=None, height=38,
                 color=None, **kw):
    color = color or T.C["text_dim"]
    btn = ctk.CTkButton(
        master, text="  " + text if icon_name else text, command=command,
        height=height, corner_radius=T.RAD["md"],
        fg_color=T.C["raised"], hover_color=T.C["hover_solid"],
        text_color=color, font=T.font(13, "bold"),
        border_width=1, border_color=T.C["line"],
        image=icon(icon_name, 17, color) if icon_name else None,
        compound="left", **kw,
    )
    return btn


def danger_button(master, text, command=None, icon_name=None, height=42, **kw):
    return ctk.CTkButton(
        master, text="  " + text if icon_name else text, command=command,
        height=height, corner_radius=T.RAD["md"],
        fg_color=T.C["danger"], hover_color=T.mix(T.C["danger"], "#000000", 0.22),
        text_color="#FFFFFF", font=T.font(13, "bold"),
        image=icon(icon_name, 18, "#FFFFFF") if icon_name else None,
        compound="left", **kw,
    )


# --------------------------------------------------------------------------
# Chips and badges
# --------------------------------------------------------------------------

class Chip(ctk.CTkFrame):
    """Rounded label with a status dot. Used for live state in the header and
    for verdicts on result cards."""

    def __init__(self, master, text, color=None, dot=True, tone="raised",
                 font=None, **kw):
        super().__init__(master, fg_color=T.C[tone], corner_radius=T.RAD["pill"],
                         border_width=1, border_color=T.C["line"], **kw)
        self._color = color or T.C["text_dim"]
        self._dot = None
        if dot:
            self._dot = ctk.CTkFrame(self, width=8, height=8, corner_radius=4,
                                     fg_color=self._color)
            self._dot.grid(row=0, column=0, padx=(11, 0), pady=7)
            self._dot.grid_propagate(False)
        self._label = ctk.CTkLabel(self, text=text,
                                   font=font or T.font(11, "bold"),
                                   text_color=self._color)
        self._label.grid(row=0, column=1, padx=(7 if dot else 12, 12), pady=4)

    def set(self, text=None, color=None):
        if text is not None:
            self._label.configure(text=text)
        if color is not None:
            self._color = color
            self._label.configure(text_color=color)
            if self._dot is not None:
                self._dot.configure(fg_color=color)


class Badge(ctk.CTkLabel):
    """Filled status tag, e.g. QUARANTINED / RESTORED / DELETED."""

    def __init__(self, master, text, color, wash=None, **kw):
        super().__init__(
            master, text=T.track(text.upper()), font=T.font(9, "bold"),
            text_color=color, fg_color=wash or T.C["surface_2"],
            corner_radius=T.RAD["sm"], padx=9, pady=4, **kw,
        )


# --------------------------------------------------------------------------
# Navigation
# --------------------------------------------------------------------------

class NavItem(ctk.CTkFrame):
    """One row in the left rail: active bar, icon, label."""

    def __init__(self, master, text, icon_name, command, **kw):
        super().__init__(master, fg_color="transparent",
                         corner_radius=T.RAD["md"], height=40, **kw)
        self.grid_propagate(False)
        self.grid_columnconfigure(2, weight=1)
        self._command = command
        self._icon_name = icon_name
        self._active = False

        self._bar = ctk.CTkFrame(self, width=3, height=18, corner_radius=2,
                                 fg_color="transparent")
        self._bar.grid(row=0, column=0, padx=(0, 11), pady=11)
        self._bar.grid_propagate(False)

        self._icon = ctk.CTkLabel(self, text="",
                                  image=icon(icon_name, 18, T.C["text_faint"]))
        self._icon.grid(row=0, column=1, padx=(0, 11))

        self._label = ctk.CTkLabel(self, text=text, font=T.font(13, "bold"),
                                   text_color=T.C["text_dim"], anchor="w")
        self._label.grid(row=0, column=2, sticky="w")

        bind_tree(self, "<Button-1>", lambda e: self._command())
        bind_tree(self, "<Enter>", self._on_enter)
        bind_tree(self, "<Leave>", self._on_leave)

    def _on_enter(self, _=None):
        self.configure(cursor="hand2")
        if not self._active:
            self.configure(fg_color=T.C["surface_2"])
            self._label.configure(text_color=T.C["text"])
            self._icon.configure(image=icon(self._icon_name, 18, T.C["text"]))

    def _on_leave(self, _=None):
        if not self._active:
            self.configure(fg_color="transparent")
            self._label.configure(text_color=T.C["text_dim"])
            self._icon.configure(image=icon(self._icon_name, 18, T.C["text_faint"]))

    def set_active(self, active):
        self._active = active
        if active:
            self.configure(fg_color=T.C["surface_2"])
            self._bar.configure(fg_color=T.C["mint"])
            self._label.configure(text_color=T.C["text"])
            self._icon.configure(image=icon(self._icon_name, 18, T.C["mint"]))
        else:
            self.configure(fg_color="transparent")
            self._bar.configure(fg_color="transparent")
            self._label.configure(text_color=T.C["text_dim"])
            self._icon.configure(image=icon(self._icon_name, 18, T.C["text_faint"]))


# --------------------------------------------------------------------------
# Data display
# --------------------------------------------------------------------------

class StatTile(Card):
    """Label, big monospaced value, optional caption and mini bar chart."""

    def __init__(self, master, label, value="-", caption="", color=None,
                 icon_name=None, spark=None, **kw):
        super().__init__(master, tone="surface", **kw)
        self.grid_columnconfigure(0, weight=1)
        self._color = color or T.C["text"]

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 0))
        top.grid_columnconfigure(0, weight=1)
        eyebrow(top, label).grid(row=0, column=0, sticky="w")
        if icon_name:
            self._icon = ctk.CTkLabel(top, text="",
                                      image=icon(icon_name, 16, T.C["text_faint"]))
            self._icon.grid(row=0, column=1, sticky="e")

        self._value = ctk.CTkLabel(self, text=value, font=T.f_number(),
                                   text_color=self._color, anchor="w")
        self._value.grid(row=1, column=0, sticky="w", padx=16, pady=(6, 0))

        self._caption = ctk.CTkLabel(self, text=caption, font=T.f_micro(),
                                     text_color=T.C["text_faint"], anchor="w")
        self._caption.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 14))

        self._spark = None
        if spark:
            img = G.sparkbars(96, 26, spark, self._color)
            self._spark = ctk.CTkLabel(self, text="",
                                       image=G.to_ctk(img, (96, 26)))
            self._spark.grid(row=1, column=1, rowspan=2, sticky="se",
                             padx=(0, 16), pady=(0, 16))

    def set(self, value=None, caption=None, color=None):
        if color:
            self._color = color
            self._value.configure(text_color=color)
        if value is not None:
            self._value.configure(text=str(value))
        if caption is not None:
            self._caption.configure(text=caption)


class KeyValue(ctk.CTkFrame):
    """One line of a detail table: dim key on the left, value on the right."""

    def __init__(self, master, key, value="-", value_color=None, mono=False,
                 **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text=key, font=T.f_small(),
                     text_color=T.C["text_faint"], anchor="w",
                     width=104).grid(row=0, column=0, sticky="w")
        self._value = ctk.CTkLabel(
            self, text=value,
            font=T.f_code() if mono else T.f_body_bold(),
            text_color=value_color or T.C["text"], anchor="w", justify="left",
        )
        self._value.grid(row=0, column=1, sticky="w")

    def set(self, value, color=None):
        self._value.configure(text=value)
        if color:
            self._value.configure(text_color=color)


class MeterBar(ctk.CTkFrame):
    """Thin segmented progress bar with a caption row above it."""

    def __init__(self, master, height=6, color=None, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.grid_columnconfigure(0, weight=1)
        self._color = color or T.C["mint"]
        self._track = ctk.CTkFrame(self, height=height, corner_radius=height // 2,
                                   fg_color=T.C["raised"])
        self._track.grid(row=0, column=0, sticky="ew")
        self._track.grid_propagate(False)
        self._fill = ctk.CTkFrame(self._track, height=height,
                                  corner_radius=height // 2,
                                  fg_color=self._color)
        self._fill.place(relx=0, rely=0, relwidth=0.0, relheight=1.0)

    def set(self, fraction, color=None):
        if color:
            self._color = color
            self._fill.configure(fg_color=color)
        self._fill.place_configure(relwidth=max(0.0, min(1.0, fraction)))


# --------------------------------------------------------------------------
# Hero graphics
# --------------------------------------------------------------------------

class StatusDial(ctk.CTkFrame):
    """The animated dial on the dashboard.

    Frames are rendered once per verdict and then cycled, so the animation
    costs almost nothing at runtime. It stops itself when the page is hidden.
    """

    FRAMES = 16
    INTERVAL = 70   # ms between frames

    def __init__(self, master, size=250, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self._size = size
        self._cache = {}
        self._state = None
        self._frame = 0
        self._running = False
        self._job = None
        self._label = ctk.CTkLabel(self, text="")
        self._label.pack()
        self.set_state("secure")

    # -- frame construction ------------------------------------------------
    def _build(self, state):
        colors = {
            "secure": (T.C["ok"], "check"),
            "threat": (T.C["danger"], "alert"),
            "caution": (T.C["warn"], "alert"),
            "scanning": (T.C["steel"], "scan"),
            "idle": (T.C["idle"], "idle"),
        }
        color, glyph = colors.get(state, colors["idle"])
        base = G.status_dial(self._size, color, glyph)
        sweep = G.radar_sweep(self._size, color)
        frames = []
        for i in range(self.FRAMES):
            composed = base.copy()
            rotated = sweep.rotate(-i * (360 / self.FRAMES),
                                   resample=Image.BICUBIC)
            composed.alpha_composite(rotated)
            frames.append(G.to_ctk(composed, (self._size, self._size)))
        return frames

    # -- public ------------------------------------------------------------
    def set_state(self, state):
        if state == self._state:
            return
        self._state = state
        if state not in self._cache:
            self._cache[state] = self._build(state)
        self._label.configure(image=self._cache[state][self._frame % self.FRAMES])

    def start(self):
        if self._running:
            return
        self._running = True
        self._tick()

    def stop(self):
        self._running = False
        if self._job is not None:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def _tick(self):
        if not self._running or not self.winfo_exists():
            return
        self._frame = (self._frame + 1) % self.FRAMES
        frames = self._cache.get(self._state)
        if frames:
            self._label.configure(image=frames[self._frame])
        self._job = self.after(self.INTERVAL, self._tick)


class ConfidenceGauge(ctk.CTkFrame):
    """Arc gauge with the percentage in the middle."""

    def __init__(self, master, size=150, **kw):
        super().__init__(master, fg_color="transparent", width=size,
                         height=size, **kw)
        self.grid_propagate(False)
        self._size = size
        self._img = ctk.CTkLabel(self, text="")
        self._img.place(relx=0.5, rely=0.5, anchor="center")
        self._value = ctk.CTkLabel(self, text="--",
                                   font=T.font(int(size * 0.20), "bold",
                                               mono=True),
                                   text_color=T.C["text"])
        self._value.place(relx=0.5, rely=0.46, anchor="center")
        self._unit = ctk.CTkLabel(self, text=T.track("CONFIDENCE"),
                                  font=T.font(8, "bold"),
                                  text_color=T.C["text_faint"])
        self._unit.place(relx=0.5, rely=0.66, anchor="center")
        self._cache = {}
        self.set(0, T.C["idle"])

    def set(self, value, color):
        key = (round(value), color)
        if key not in self._cache:
            img = G.confidence_dial(self._size, value, color)
            self._cache[key] = G.to_ctk(img, (self._size, self._size))
            if len(self._cache) > 60:          # keep the cache small
                self._cache.pop(next(iter(self._cache)))
        self._img.configure(image=self._cache[key])
        self._value.configure(text=f"{value:.0f}", text_color=color)


class DropZone(ctk.CTkFrame):
    """Dashed panel that reacts to hover and runs a command when clicked."""

    def __init__(self, master, title, subtitle, command, icon_name="file",
                 height=150, **kw):
        super().__init__(master, fg_color="transparent", height=height, **kw)
        self.grid_propagate(False)
        self._command = command
        self._icon_name = icon_name
        self._hover = False
        self._cache = {}
        self._size = (0, 0)

        self._bg = ctk.CTkLabel(self, text="")
        self._bg.place(x=0, y=0, relwidth=1, relheight=1)

        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.place(relx=0.5, rely=0.5, anchor="center")

        self._icon = ctk.CTkLabel(self._content, text="",
                                  image=icon(icon_name, 30, T.C["text_faint"],
                                             stroke=1.5))
        self._icon.pack()
        self._title = ctk.CTkLabel(self._content, text=title,
                                   font=T.font(15, "bold"),
                                   text_color=T.C["text"])
        self._title.pack(pady=(10, 2))
        self._sub = ctk.CTkLabel(self._content, text=subtitle,
                                 font=T.f_small(), text_color=T.C["text_faint"])
        self._sub.pack()

        self.bind("<Configure>", self._on_resize)
        bind_tree(self, "<Button-1>", lambda e: self._command())
        bind_tree(self, "<Enter>", self._on_enter)
        bind_tree(self, "<Leave>", self._on_leave)

    def _render(self):
        w, h = self._size
        if w < 20 or h < 20:
            return
        color = T.C["mint"] if self._hover else T.C["line_bright"]
        key = (w, h, color)
        if key not in self._cache:
            img = G.dashed_frame(w, h, color, radius=T.RAD["lg"])
            self._cache[key] = G.to_ctk(img, (w, h))
        self._bg.configure(image=self._cache[key])

    def _on_resize(self, event):
        if (event.width, event.height) != self._size:
            self._size = (event.width, event.height)
            self._render()

    def _on_enter(self, _=None):
        self._hover = True
        self.configure(cursor="hand2")
        self._icon.configure(image=icon(self._icon_name, 30, T.C["mint"],
                                        stroke=1.5))
        self._render()

    def _on_leave(self, _=None):
        self._hover = False
        self._icon.configure(image=icon(self._icon_name, 30, T.C["text_faint"],
                                        stroke=1.5))
        self._render()


class SettingRow(ctk.CTkFrame):
    """Title, description and a switch on the right."""

    def __init__(self, master, title, description, command=None,
                 icon_name=None, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.grid_columnconfigure(1, weight=1)

        col = 0
        if icon_name:
            ctk.CTkLabel(self, text="",
                         image=icon(icon_name, 18, T.C["text_faint"])
                         ).grid(row=0, column=0, rowspan=2, padx=(0, 13),
                                sticky="n", pady=(2, 0))
            col = 1
        self.grid_columnconfigure(col, weight=1)

        ctk.CTkLabel(self, text=title, font=T.f_body_bold(),
                     text_color=T.C["text"], anchor="w"
                     ).grid(row=0, column=col, sticky="w")
        ctk.CTkLabel(self, text=description, font=T.f_small(),
                     text_color=T.C["text_faint"], anchor="w", justify="left",
                     wraplength=430
                     ).grid(row=1, column=col, sticky="w", pady=(2, 0))

        self.switch = ctk.CTkSwitch(
            self, text="", command=command, width=44,
            progress_color=T.C["mint"], button_color=T.C["text"],
            button_hover_color="#FFFFFF", fg_color=T.C["raised"],
        )
        self.switch.grid(row=0, column=col + 1, rowspan=2, padx=(20, 0),
                         sticky="e")


class SegmentedTabs(ctk.CTkFrame):
    """Two or more mutually exclusive tabs. Built by hand rather than with
    CTkSegmentedButton so the active tab can carry the accent colour."""

    def __init__(self, master, values, command=None, **kw):
        super().__init__(master, fg_color=T.C["surface"],
                         corner_radius=T.RAD["md"], border_width=1,
                         border_color=T.C["line"], **kw)
        self._command = command
        self._buttons = {}
        self._value = values[0]
        for i, value in enumerate(values):
            btn = ctk.CTkButton(
                self, text=value, width=132, height=30,
                corner_radius=T.RAD["sm"], font=T.font(12, "bold"),
                fg_color="transparent", hover_color=T.C["surface_2"],
                text_color=T.C["text_faint"],
                command=lambda v=value: self.set(v),
            )
            btn.grid(row=0, column=i, padx=(4 if i == 0 else 0, 4), pady=4)
            self._buttons[value] = btn
        self._paint()

    def _paint(self):
        for value, btn in self._buttons.items():
            active = value == self._value
            btn.configure(
                fg_color=T.C["raised"] if active else "transparent",
                text_color=T.C["text"] if active else T.C["text_faint"],
            )

    def get(self):
        return self._value

    def set(self, value, fire=True):
        if value not in self._buttons:
            return
        self._value = value
        self._paint()
        if fire and self._command:
            self._command(value)


class Pipeline(ctk.CTkFrame):
    """Vertical list of analysis stages with a per-stage outcome.

    Used on the scan result card to show which parts of the engine actually
    ran for the file in front of you.
    """

    STATES = {
        "done": (T.C["ok"], "check"),
        "hit": (T.C["danger"], "alert"),
        "warn": (T.C["warn"], "alert"),
        "skip": (T.C["text_faint"], "cross"),
        "pending": (T.C["text_faint"], "clock"),
    }

    def __init__(self, master, stages, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        self.grid_columnconfigure(1, weight=1)
        self._rows = {}
        for i, (key, label) in enumerate(stages):
            mark = ctk.CTkLabel(self, text="",
                                image=icon("clock", 14, T.C["text_faint"]))
            mark.grid(row=i, column=0, padx=(0, 10), pady=3)
            name = ctk.CTkLabel(self, text=label, font=T.f_small(),
                                text_color=T.C["text_dim"], anchor="w")
            name.grid(row=i, column=1, sticky="w")
            note = ctk.CTkLabel(self, text="-", font=T.f_micro(),
                                text_color=T.C["text_faint"], anchor="e")
            note.grid(row=i, column=2, sticky="e", padx=(12, 0))
            self._rows[key] = (mark, name, note)

    def set(self, key, state, note=""):
        if key not in self._rows:
            return
        color, glyph = self.STATES.get(state, self.STATES["pending"])
        mark, name, note_label = self._rows[key]
        mark.configure(image=icon(glyph, 14, color))
        name.configure(text_color=T.C["text"] if state != "skip"
                       else T.C["text_faint"])
        note_label.configure(text=note, text_color=color)


class EmptyState(ctk.CTkFrame):
    """Centred icon + message for empty lists."""

    def __init__(self, master, icon_name, title, subtitle="", color=None, **kw):
        super().__init__(master, fg_color="transparent", **kw)
        color = color or T.C["text_faint"]
        ctk.CTkLabel(self, text="", image=icon(icon_name, 34, color,
                                               stroke=1.5)).pack(pady=(34, 12))
        ctk.CTkLabel(self, text=title, font=T.font(14, "bold"),
                     text_color=T.C["text_dim"]).pack()
        if subtitle:
            ctk.CTkLabel(self, text=subtitle, font=T.f_small(),
                         text_color=T.C["text_faint"]).pack(pady=(5, 0))
