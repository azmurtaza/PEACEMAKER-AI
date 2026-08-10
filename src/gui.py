"""
Peacemaker AI - desktop interface.

Layout is a fixed left rail, a header strip that always shows live engine
state, and one page at a time in the content area. All colours, fonts and
artwork come from the ui package so this file stays about behaviour.
"""

import customtkinter as ctk
import os
import threading
import time
import json
from tkinter import filedialog
from PIL import Image
from datetime import datetime

from scanner_engine import MalwareScanner
from realtime_protection import RealTimeProtector
from quarantine import (quarantine_file, sync_quarantine_vault,
                        restore_file as unlock_file, delete_quarantined_file,
                        get_quarantined_files)
from notifications import get_notification_manager

from ui import theme as T
from ui import widgets as W
from ui.icons import icon

ctk.set_appearance_mode("Dark")

# Kept for anything that still imports the old palette dictionary.
COLORS = T.COLORS

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")

# section label, page title, page key, icon
NAV = [
    ("Protection", [
        ("Overview", "dashboard", "radar"),
        ("File Scan", "scan", "search"),
        ("Folder Scan", "quick", "folder"),
    ]),
    ("Defense", [
        ("Live Shield", "realtime", "shield"),
        ("Quarantine", "quarantine", "vault"),
    ]),
    ("Intelligence", [
        ("Cloud Reputation", "cloud_protection", "cloud"),
    ]),
    ("System", [
        ("Settings", "settings", "gear"),
    ]),
]

PAGE_TITLES = {
    "dashboard": ("Protection", "Overview"),
    "scan": ("Protection", "File Scan"),
    "quick": ("Protection", "Folder Scan"),
    "realtime": ("Defense", "Live Shield"),
    "quarantine": ("Defense", "Quarantine Vault"),
    "cloud_protection": ("Intelligence", "Cloud Reputation"),
    "settings": ("System", "Settings"),
}

WATCHED_EXTENSIONS = [".exe", ".dll", ".sys", ".scr", ".com",
                      ".bat", ".ps1", ".vbs", ".msi"]


def shorten(path, limit=54):
    """Middle-truncate a long path so the start and the file name survive."""
    if not path or len(path) <= limit:
        return path or "-"
    head = limit // 2 - 2
    return path[:head] + "..." + path[-(limit - head - 3):]


class AntivirusApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Peacemaker AI - Keeping the Peace is Worth Any Price")
        self.geometry("1300x860")
        self.minsize(1180, 780)
        self.configure(fg_color=T.C["base"])
        self._set_window_icon()

        # --- Logic -------------------------------------------------------
        self.scanner = MalwareScanner()
        self.scan_thread = None
        self.current_threat_path = None
        self.current_threat_type = "Generic"

        self.total_threats_found = 0
        self.total_files_scanned = 0
        self.last_scan_time = "Never"
        self.last_scan_date = "No scan yet"
        self.scan_history = [0] * 10          # feeds the mini bar chart

        self.protector = RealTimeProtector(self.on_realtime_threat_detected,
                                           self.scanner)
        self.notification_manager = get_notification_manager()

        # --- Shell -------------------------------------------------------
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.nav_items = {}
        self._build_rail()
        self._build_header()

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=1, column=1, sticky="nsew",
                          padx=(0, T.CONTENT_PAD), pady=(0, T.CONTENT_PAD))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.frames = {}
        for page in ("dashboard", "scan", "quarantine", "settings",
                     "realtime", "quick", "cloud_protection"):
            frame = ctk.CTkFrame(self.content, fg_color="transparent")
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_columnconfigure(0, weight=1)
            self.frames[page] = frame

        self.setup_dashboard()
        self.setup_scan()
        self.setup_quarantine()
        self.setup_settings()
        self.setup_realtime()
        self.setup_quick_scan()
        self.setup_cloud_protection()

        self.show_frame("dashboard")
        self.load_cloud_settings()
        self.update_dashboard_stats()
        self._tick_clock()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ----------------------------------------------------------------- shell

    def _set_window_icon(self):
        """Use the helmet as the window/taskbar icon. Windows prefers .ico,
        everything else falls back to the PNG."""
        try:
            from PIL import ImageTk
            png_path = os.path.join(ASSETS_DIR, "peacemaker_helmet.png")
            ico_path = os.path.join(ASSETS_DIR, "peacemaker_helmet.ico")

            if not os.path.exists(png_path):
                print(f"[!] Icon file not found at: {png_path}")
                return

            img = Image.open(png_path)
            if not os.path.exists(ico_path):
                try:
                    img.save(ico_path, format="ICO",
                             sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
                except Exception as e:
                    print(f"[!] Could not create ICO file: {e}")

            try:
                self.iconbitmap(ico_path)
                print("[+] Window icon set using ICO")
            except Exception:
                self._icon_photo = ImageTk.PhotoImage(img)
                self.wm_iconphoto(True, self._icon_photo)
                print("[+] Window icon set using PhotoImage fallback")
        except Exception as e:
            print(f"[!] Could not set window icon: {e}")

    def _build_rail(self):
        rail = ctk.CTkFrame(self, width=T.RAIL_W, corner_radius=0,
                            fg_color=T.C["surface"])
        rail.grid(row=0, column=0, rowspan=2, sticky="nsew")
        rail.grid_propagate(False)
        rail.grid_columnconfigure(0, weight=1)
        rail.grid_rowconfigure(2, weight=1)

        # Brand block: helmet mark, wordmark, build string
        brand = ctk.CTkFrame(rail, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=22, pady=(26, 18))
        brand.grid_columnconfigure(1, weight=1)

        try:
            helmet = Image.open(os.path.join(ASSETS_DIR,
                                             "peacemaker_helmet.png"))
            self.helmet_image = ctk.CTkImage(light_image=helmet,
                                             dark_image=helmet, size=(52, 52))
            ctk.CTkLabel(brand, text="", image=self.helmet_image).grid(
                row=0, column=0, rowspan=2, padx=(0, 12), sticky="w")
        except Exception as e:
            print(f"[!] Could not load image: {e}")

        self.logo_label = ctk.CTkLabel(brand, text="PEACEMAKER",
                                       font=T.font(17, "bold"),
                                       text_color=T.C["text"], anchor="w")
        self.logo_label.grid(row=0, column=1, sticky="sw")
        self.version_label = ctk.CTkLabel(brand, text=T.track("AI  ·  V1.0"),
                                          font=T.font(9, "bold"),
                                          text_color=T.C["mint"], anchor="w")
        self.version_label.grid(row=1, column=1, sticky="nw", pady=(2, 0))

        W.Divider(rail).grid(row=1, column=0, sticky="ew", padx=22)

        # Navigation
        nav = ctk.CTkFrame(rail, fg_color="transparent")
        nav.grid(row=2, column=0, sticky="new", padx=14, pady=(16, 0))
        nav.grid_columnconfigure(0, weight=1)

        row = 0
        for section, entries in NAV:
            W.eyebrow(nav, section).grid(row=row, column=0, sticky="w",
                                         padx=10, pady=(12 if row else 0, 6))
            row += 1
            for label, page, icon_name in entries:
                item = W.NavItem(nav, label, icon_name,
                                 command=lambda p=page: self.show_frame(p))
                item.grid(row=row, column=0, sticky="ew", pady=1)
                self.nav_items[page] = item
                row += 1

        # Engine status footer
        footer = W.Card(rail, tone="surface_2")
        footer.grid(row=3, column=0, sticky="ew", padx=16, pady=16)
        footer.grid_columnconfigure(0, weight=1)

        head = ctk.CTkFrame(footer, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        head.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(head, text="", image=icon("chip", 15, T.C["mint"])).grid(
            row=0, column=0, padx=(0, 8))
        W.eyebrow(head, "Detection engine", T.C["text_dim"]).grid(
            row=0, column=1, sticky="w")

        models = len(getattr(self.scanner, "ensemble_models", []) or [])
        if getattr(self.scanner, "use_ensemble", False) and models:
            engine_text = f"LightGBM ensemble x{models}"
        elif getattr(self.scanner, "model", None) is not None:
            engine_text = "LightGBM single model"
        else:
            engine_text = "No model loaded"
        ctk.CTkLabel(footer, text=engine_text, font=T.f_small(),
                     text_color=T.C["text"], anchor="w").grid(
            row=1, column=0, sticky="w", padx=14)
        ctk.CTkLabel(footer, text="2381 EMBER features", font=T.f_micro(),
                     text_color=T.C["text_faint"], anchor="w").grid(
            row=2, column=0, sticky="w", padx=14, pady=(1, 13))

    def _build_header(self):
        header = ctk.CTkFrame(self, height=T.TOPBAR_H, fg_color="transparent")
        header.grid(row=0, column=1, sticky="ew",
                    padx=(T.CONTENT_PAD, T.CONTENT_PAD), pady=(20, 14))
        header.grid_columnconfigure(1, weight=1)
        header.grid_propagate(False)

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.grid(row=0, column=0, sticky="w")
        self.lbl_eyebrow = W.eyebrow(titles, "Protection", T.C["mint"])
        self.lbl_eyebrow.pack(anchor="w")
        self.lbl_page_title = ctk.CTkLabel(titles, text="Overview",
                                           font=T.f_display(),
                                           text_color=T.C["text"], anchor="w")
        self.lbl_page_title.pack(anchor="w", pady=(2, 0))

        chips = ctk.CTkFrame(header, fg_color="transparent")
        chips.grid(row=0, column=2, sticky="e")

        self.chip_shield = W.Chip(chips, T.track("SHIELD OFF"), T.C["idle"])
        self.chip_shield.pack(side="left", padx=(0, 8))
        self.chip_cloud = W.Chip(chips, T.track("CLOUD OFF"), T.C["idle"])
        self.chip_cloud.pack(side="left", padx=(0, 8))
        self.chip_clock = W.Chip(chips, "--:--", T.C["text_dim"], dot=False,
                                 font=T.font(11, "bold", mono=True))
        self.chip_clock.pack(side="left")

    def _tick_clock(self):
        if not self.winfo_exists():
            return
        self.chip_clock.set(datetime.now().strftime("%H:%M:%S"))
        self.after(1000, self._tick_clock)

    def show_frame(self, name):
        """Switch pages, update the header and pause offscreen animation."""
        for frame in self.frames.values():
            frame.grid_remove()
        self.frames[name].grid()

        for page, item in self.nav_items.items():
            item.set_active(page == name)

        section, title = PAGE_TITLES.get(name, ("", name.title()))
        self.lbl_eyebrow.configure(text=T.track(section.upper()))
        self.lbl_page_title.configure(text=title)

        if hasattr(self, "dial"):
            self.dial.start() if name == "dashboard" else self.dial.stop()

    def _on_close(self):
        try:
            if hasattr(self, "dial"):
                self.dial.stop()
            if self.protector.is_running:
                self.protector.stop()
        except Exception:
            pass
        self.destroy()

    # ------------------------------------------------------------- dashboard

    def setup_dashboard(self):
        frame = self.frames["dashboard"]
        frame.grid_columnconfigure(0, weight=6, uniform="dash")
        frame.grid_columnconfigure(1, weight=4, uniform="dash")
        frame.grid_rowconfigure(1, weight=1)

        # --- Hero ---------------------------------------------------------
        hero = W.Card(frame)
        hero.grid(row=0, column=0, sticky="nsew", padx=(0, 14), pady=(0, 14))
        hero.grid_columnconfigure(1, weight=1)
        hero.grid_rowconfigure(0, weight=1)

        self.dial = W.StatusDial(hero, size=214)
        self.dial.grid(row=0, column=0, padx=(20, 10), pady=22)

        info = ctk.CTkFrame(hero, fg_color="transparent")
        info.grid(row=0, column=1, sticky="nsew", padx=(0, 22), pady=24)
        info.grid_columnconfigure(0, weight=1)
        info.grid_rowconfigure(2, weight=1)

        W.eyebrow(info, "System status").grid(row=0, column=0, sticky="w")
        self.lbl_status_text = ctk.CTkLabel(info, text="System Secure",
                                            font=T.font(25, "bold"),
                                            text_color=T.C["ok"], anchor="w")
        self.lbl_status_text.grid(row=1, column=0, sticky="w", pady=(6, 6))
        self.lbl_status_sub = ctk.CTkLabel(
            info,
            text="Nothing malicious has been found in this session. Run a "
                 "scan or switch on the live shield to stay covered.",
            font=T.f_small(), text_color=T.C["text_dim"], anchor="nw",
            justify="left", wraplength=300)
        self.lbl_status_sub.grid(row=2, column=0, sticky="nw")

        actions = ctk.CTkFrame(info, fg_color="transparent")
        actions.grid(row=3, column=0, sticky="ew", pady=(16, 0))
        W.primary_button(actions, "Scan a File", self.browse_file,
                         icon_name="search", width=146).pack(side="left")
        W.ghost_button(actions, "Folder", lambda: self.show_frame("quick"),
                       icon_name="folder", height=42, width=118).pack(
            side="left", padx=(8, 0))

        # --- Stat tiles ---------------------------------------------------
        stats = ctk.CTkFrame(frame, fg_color="transparent")
        stats.grid(row=0, column=1, sticky="nsew", pady=(0, 14))
        stats.grid_columnconfigure((0, 1), weight=1, uniform="stat")
        stats.grid_rowconfigure((0, 1), weight=1, uniform="stat")

        self.rt_stat_card = W.StatTile(stats, "Live shield", "OFF",
                                       "Not monitoring", T.C["idle"],
                                       icon_name="shield")
        self.rt_stat_card.grid(row=0, column=0, sticky="nsew", padx=(0, 7),
                               pady=(0, 7))

        self.threats_card = W.StatTile(stats, "Threats found", "0",
                                       "This session", T.C["ok"],
                                       icon_name="alert")
        self.threats_card.grid(row=0, column=1, sticky="nsew", padx=(7, 0),
                               pady=(0, 7))

        self.scanned_card = W.StatTile(stats, "Files inspected", "0",
                                       "Since launch", T.C["text"],
                                       icon_name="file")
        self.scanned_card.grid(row=1, column=0, sticky="nsew", padx=(0, 7),
                               pady=(7, 0))

        self.last_scan_card = W.StatTile(stats, "Last scan", "Never",
                                         "No scan yet", T.C["text_dim"],
                                         icon_name="clock")
        self.last_scan_card.grid(row=1, column=1, sticky="nsew", padx=(7, 0),
                                 pady=(7, 0))

        # --- Recent activity ---------------------------------------------
        activity = W.Card(frame)
        activity.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        activity.grid_columnconfigure(0, weight=1)
        activity.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(activity, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 6))
        head.grid_columnconfigure(0, weight=1)
        W.heading(head, "Recent activity", 15).grid(row=0, column=0, sticky="w")
        W.ghost_button(head, "Vault", lambda: self.show_frame("quarantine"),
                       icon_name="vault", height=30,
                       width=92).grid(row=0, column=1, sticky="e")

        self.activity_list = ctk.CTkScrollableFrame(
            activity, fg_color="transparent", scrollbar_button_color=T.C["raised"],
            scrollbar_button_hover_color=T.C["line_bright"])
        self.activity_list.grid(row=1, column=0, sticky="nsew", padx=12,
                                pady=(0, 14))
        self.activity_list.grid_columnconfigure(0, weight=1)

        # --- Engine card --------------------------------------------------
        engine = W.Card(frame)
        engine.grid(row=1, column=1, sticky="nsew")
        engine.grid_columnconfigure(0, weight=1)

        ehead = ctk.CTkFrame(engine, fg_color="transparent")
        ehead.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 10))
        ehead.grid_columnconfigure(0, weight=1)
        W.heading(ehead, "Model performance", 15).grid(row=0, column=0,
                                                       sticky="w")

        meta = self._load_model_metadata()
        rows = [
            ("Accuracy", meta.get("accuracy")),
            ("Precision", meta.get("precision")),
            ("Recall", meta.get("recall")),
            ("F1 score", meta.get("f1_score")),
        ]
        body = ctk.CTkFrame(engine, fg_color="transparent")
        body.grid(row=1, column=0, sticky="ew", padx=20)
        body.grid_columnconfigure(0, weight=1)
        for i, (label, value) in enumerate(rows):
            line = ctk.CTkFrame(body, fg_color="transparent")
            line.grid(row=i, column=0, sticky="ew", pady=(0, 12))
            line.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(line, text=label, font=T.f_small(),
                         text_color=T.C["text_dim"], anchor="w").grid(
                row=0, column=0, sticky="w")
            pct = f"{value * 100:.2f}%" if isinstance(value, (int, float)) else "n/a"
            ctk.CTkLabel(line, text=pct, font=T.f_number_sm(),
                         text_color=T.C["mint"], anchor="e").grid(
                row=0, column=1, sticky="e")
            bar = W.MeterBar(line, height=5)
            bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
            bar.set(value if isinstance(value, (int, float)) else 0)

        samples = meta.get("training_samples")
        ctk.CTkLabel(
            engine,
            text=(f"Trained on {samples:,} labelled samples"
                  if isinstance(samples, int) else
                  "Training metadata unavailable"),
            font=T.f_micro(), text_color=T.C["text_faint"], anchor="w").grid(
            row=2, column=0, sticky="w", padx=20, pady=(2, 14))

        W.Divider(engine).grid(row=3, column=0, sticky="ew", padx=20)
        W.eyebrow(engine, "Confidence bands").grid(row=4, column=0, sticky="w",
                                                   padx=20, pady=(14, 8))
        bands = ctk.CTkFrame(engine, fg_color="transparent")
        bands.grid(row=5, column=0, sticky="ew", padx=20, pady=(0, 18))
        bands.grid_columnconfigure(1, weight=1)
        for i, (label, rng, color) in enumerate(
                (("Clean", "90 - 99%", T.C["ok"]),
                 ("Needs review", "70 - 94%", T.C["warn"]),
                 ("Malicious", "95 - 100%", T.C["danger"]))):
            dot = ctk.CTkFrame(bands, width=8, height=8, corner_radius=4,
                               fg_color=color)
            dot.grid(row=i, column=0, padx=(0, 10), pady=5)
            dot.grid_propagate(False)
            ctk.CTkLabel(bands, text=label, font=T.f_small(),
                         text_color=T.C["text_dim"], anchor="w").grid(
                row=i, column=1, sticky="w")
            ctk.CTkLabel(bands, text=rng, font=T.f_code(),
                         text_color=color, anchor="e").grid(
                row=i, column=2, sticky="e")

        self.load_activity_feed()

    def _load_model_metadata(self):
        path = os.path.join(PROJECT_ROOT, "models", "model_metadata.json")
        try:
            with open(path) as f:
                return json.load(f)
        except Exception:
            return {}

    def load_activity_feed(self):
        """Fill the dashboard feed from the quarantine log."""
        if not hasattr(self, "activity_list"):
            return
        W.clear(self.activity_list)

        try:
            entries = get_quarantined_files()
        except Exception:
            entries = []

        if not entries:
            W.EmptyState(self.activity_list, "check", "No activity recorded",
                         "Quarantine actions will show up here."
                         ).grid(row=0, column=0, sticky="ew")
            return

        palette = {
            "Quarantined": (T.C["danger"], T.C["danger_dark"], "vault"),
            "Restored": (T.C["ok"], T.C["ok_dark"], "restore"),
            "Deleted": (T.C["text_dim"], T.C["surface_2"], "trash"),
            "Missing": (T.C["warn"], T.C["warn_dark"], "alert"),
        }

        for i, entry in enumerate(reversed(entries[-14:])):
            status = entry.get("status", "Quarantined")
            color, wash, glyph = palette.get(status, palette["Quarantined"])

            row = ctk.CTkFrame(self.activity_list, fg_color="transparent")
            row.grid(row=i, column=0, sticky="ew", pady=2)
            row.grid_columnconfigure(1, weight=1)

            mark = ctk.CTkFrame(row, width=30, height=30, corner_radius=8,
                                fg_color=wash)
            mark.grid(row=0, column=0, rowspan=2, padx=(6, 12), pady=6)
            mark.grid_propagate(False)
            ctk.CTkLabel(mark, text="", image=icon(glyph, 15, color)).place(
                relx=0.5, rely=0.5, anchor="center")

            name = os.path.basename(entry.get("original_path", "unknown"))
            ctk.CTkLabel(row, text=name, font=T.f_body_bold(),
                         text_color=T.C["text"], anchor="w").grid(
                row=0, column=1, sticky="w")
            stamp = entry.get("timestamp", "").replace("T", " ")[:16]
            ctk.CTkLabel(row,
                         text=f"{entry.get('threat_type', 'Unknown')}  ·  {stamp}",
                         font=T.f_micro(), text_color=T.C["text_faint"],
                         anchor="w").grid(row=1, column=1, sticky="w")
            W.Badge(row, status, color, wash).grid(row=0, column=2, rowspan=2,
                                                   padx=(10, 8))

    def _set_system_state(self, state, headline, subtext, color):
        """Drive the dial, the headline and the shield chip together."""
        self.dial.set_state(state)
        self.lbl_status_text.configure(text=headline, text_color=color)
        self.lbl_status_sub.configure(text=subtext)

    def update_dashboard_stats(self):
        """Refresh the tiles and the header chips."""
        running = bool(self.sw_realtime.get() == 1)
        self.rt_stat_card.set(
            "ON" if running else "OFF",
            f"Watching {os.path.basename(self.realtime_folder_path)}"
            if running else "Not monitoring",
            T.C["ok"] if running else T.C["idle"])
        self.chip_shield.set(T.track("SHIELD ON" if running else "SHIELD OFF"),
                             T.C["ok"] if running else T.C["idle"])

        self.last_scan_card.set(self.last_scan_time,
                                self.last_scan_date)
        self.threats_card.set(
            str(self.total_threats_found), "This session",
            T.C["danger"] if self.total_threats_found else T.C["ok"])
        self.scanned_card.set(f"{self.total_files_scanned:,}", "Since launch")

        cloud_on = False
        try:
            cloud_on = self.scanner.cloud_checker.is_enabled()
        except Exception:
            pass
        self.chip_cloud.set(T.track("CLOUD ON" if cloud_on else "CLOUD OFF"),
                            T.C["steel"] if cloud_on else T.C["idle"])

    # ------------------------------------------------------------ file scan

    def setup_scan(self):
        frame = self.frames["scan"]
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(2, weight=1)

        self.drop_zone = W.DropZone(
            frame,
            title="Drop a file here or click to browse",
            subtitle="Windows executables: .exe  .dll  .sys  .scr  .com",
            command=self.browse_file, icon_name="file", height=136)
        self.drop_zone.grid(row=0, column=0, sticky="ew")

        # Progress strip, only visible while a scan runs
        self.scan_progress_box = W.Card(frame, tone="surface")
        self.scan_progress_box.grid_columnconfigure(0, weight=1)
        self.lbl_scan_stage = ctk.CTkLabel(
            self.scan_progress_box, text="Extracting EMBER features...",
            font=T.f_small(), text_color=T.C["text_dim"], anchor="w")
        self.lbl_scan_stage.grid(row=0, column=0, sticky="w", padx=18,
                                 pady=(14, 8))
        self.progress_bar = W.MeterBar(self.scan_progress_box, height=6,
                                       color=T.C["steel"])
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=18,
                               pady=(0, 16))
        self.scan_progress_box.grid(row=1, column=0, sticky="ew", pady=(14, 0))
        self.scan_progress_box.grid_remove()

        # Result card
        self.result_card = W.Card(frame)
        self.result_card.grid(row=2, column=0, sticky="new", pady=(14, 0))
        self.result_card.grid_columnconfigure(1, weight=1)

        strip = ctk.CTkFrame(self.result_card, fg_color="transparent")
        strip.grid(row=0, column=0, columnspan=3, sticky="ew", padx=22,
                   pady=(18, 0))
        strip.grid_columnconfigure(1, weight=1)
        self.verdict_chip = W.Chip(strip, T.track("CLEAN"), T.C["ok"])
        self.verdict_chip.grid(row=0, column=0, sticky="w")
        self.lbl_res_file = ctk.CTkLabel(strip, text="-", font=T.f_code(),
                                         text_color=T.C["text_dim"],
                                         anchor="w")
        self.lbl_res_file.grid(row=0, column=1, sticky="w", padx=12)
        self.lbl_res_title = ctk.CTkLabel(strip, text="Scan Result",
                                          font=T.font(15, "bold"),
                                          text_color=T.C["text"], anchor="e")
        self.lbl_res_title.grid(row=0, column=2, sticky="e")

        W.Divider(self.result_card).grid(row=1, column=0, columnspan=3,
                                         sticky="ew", padx=22, pady=(16, 0))

        gauge_col = ctk.CTkFrame(self.result_card, fg_color="transparent")
        gauge_col.grid(row=2, column=0, sticky="n", padx=(22, 10), pady=(24, 0))
        self.confidence_gauge = W.ConfidenceGauge(gauge_col, size=158)
        self.confidence_gauge.pack()
        self.lbl_res_type = ctk.CTkLabel(gauge_col, text="-",
                                         font=T.font(12, "bold"),
                                         text_color=T.C["text"],
                                         wraplength=180, justify="center")
        self.lbl_res_type.pack(pady=(4, 0))

        details = ctk.CTkFrame(self.result_card, fg_color="transparent")
        details.grid(row=2, column=1, sticky="new", padx=(10, 24), pady=(26, 0))
        details.grid_columnconfigure(0, weight=1)

        self.kv_detection = W.KeyValue(details, "Detection", "-")
        self.kv_severity = W.KeyValue(details, "Severity", "-")
        self.kv_protocol = W.KeyValue(details, "Protocol", "-")
        self.kv_path = W.KeyValue(details, "Location", "-", mono=True)
        self.kv_cloud = W.KeyValue(details, "Cloud", "Not queried")
        for i, kv in enumerate((self.kv_detection, self.kv_severity,
                                self.kv_protocol, self.kv_path,
                                self.kv_cloud)):
            kv.grid(row=i, column=0, sticky="ew", pady=(0, 11))

        self.lbl_res_protocol = self.kv_protocol._value   # legacy alias
        self.lbl_res_action = ctk.CTkLabel(details, text="", font=T.f_small(),
                                           text_color=T.C["text_dim"],
                                           anchor="w", justify="left",
                                           wraplength=560)
        self.lbl_res_action.grid(row=5, column=0, sticky="w", pady=(2, 0))

        side = W.Card(self.result_card, tone="surface_2")
        side.grid(row=2, column=2, sticky="new", padx=(0, 22), pady=(26, 0))
        side.grid_columnconfigure(0, weight=1)
        W.eyebrow(side, "Analysis path").grid(row=0, column=0, sticky="w",
                                              padx=16, pady=(14, 10))
        self.pipeline = W.Pipeline(side, [
            ("hash", "Signature check"),
            ("features", "Feature extraction"),
            ("model", "Ensemble vote"),
            ("cloud", "Cloud reputation"),
        ])
        self.pipeline.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 16))

        buttons = ctk.CTkFrame(self.result_card, fg_color="transparent")
        buttons.grid(row=3, column=0, columnspan=3, sticky="ew", padx=22,
                     pady=(20, 18))
        self.btn_action_quarantine = W.danger_button(
            buttons, "Move to Quarantine", self.action_quarantine,
            icon_name="vault", width=210)
        self.btn_action_quarantine.grid(row=0, column=0, padx=(0, 10))
        W.ghost_button(buttons, "Dismiss", self.clear_scan_result,
                       icon_name="cross", height=42, width=132).grid(
            row=0, column=1)
        self.result_card.grid_remove()

        # Idle placeholder shown before the first scan
        self.scan_placeholder = W.Card(frame, tone="surface")
        self.scan_placeholder.grid(row=2, column=0, sticky="nsew", pady=(14, 0))
        W.EmptyState(self.scan_placeholder, "search", "No file analysed yet",
                     "Pick an executable and the engine will report a verdict, "
                     "a confidence score and a recommended action."
                     ).place(relx=0.5, rely=0.5, anchor="center")

    def browse_file(self):
        """Open file browser for scan"""
        self.show_frame("scan")
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Executable Files", "*.exe *.dll *.sys *.scr *.com"),
                ("All Files", "*.*")
            ]
        )
        if file_path:
            self.start_scan(file_path)

    def start_scan(self, file_path):
        """Start file scan process"""
        self.result_card.grid_remove()
        self.scan_placeholder.grid_remove()
        self.scan_progress_box.grid()
        self.progress_bar.set(0.04)
        self.lbl_scan_stage.configure(
            text=f"Reading {os.path.basename(file_path)} ...")
        self.drop_zone.configure(cursor="watch")
        self._set_system_state("scanning", "Scanning",
                               f"Analysing {os.path.basename(file_path)} "
                               f"against the ensemble model.", T.C["steel"])

        self.scan_thread = threading.Thread(target=self.run_scan_logic,
                                            args=(file_path,), daemon=True)
        self.scan_thread.start()
        self.animate_progress()

    def animate_progress(self):
        """Creep the bar forward while the worker thread does the real work."""
        stages = ["Reading file bytes...", "Parsing PE headers...",
                  "Extracting EMBER features...", "Running ensemble models...",
                  "Calibrating confidence..."]
        if self.scan_thread and self.scan_thread.is_alive():
            current = self.progress_bar._fill.place_info()
            value = float(current.get("relwidth", 0) or 0)
            if value < 0.92:
                value = min(0.92, value + 0.045)
                self.progress_bar.set(value)
                self.lbl_scan_stage.configure(
                    text=stages[min(int(value * len(stages)), len(stages) - 1)])
            self.after(90, self.animate_progress)
        else:
            self.progress_bar.set(1.0)
            self.lbl_scan_stage.configure(text="Analysis complete")
            self.drop_zone.configure(cursor="")
            self.after(450, self.scan_progress_box.grid_remove)

    def run_scan_logic(self, file_path):
        """Execute scan in background thread"""
        time.sleep(1.0)  # keeps the progress animation readable
        result = self.scanner.scan_file(file_path)
        self.after(0, lambda: self.display_result(result))

    def display_result(self, result):
        """Render a scanner verdict on the result card."""
        self.last_scan_time = datetime.now().strftime("%H:%M")
        self.last_scan_date = datetime.now().strftime("%d %b %Y")

        if not isinstance(result, dict):
            self.scan_progress_box.grid_remove()
            self.scan_placeholder.grid_remove()
            self.result_card.grid()
            self.verdict_chip.set(T.track("ERROR"), T.C["warn"])
            self.lbl_res_title.configure(text="Scan failed",
                                         text_color=T.C["warn"])
            self.lbl_res_file.configure(text="-")
            self.confidence_gauge.set(0, T.C["warn"])
            self.kv_detection.set(str(result), T.C["warn"])
            for kv in (self.kv_severity, self.kv_protocol, self.kv_path,
                       self.kv_cloud):
                kv.set("-", T.C["text_dim"])
            self.btn_action_quarantine.grid_remove()
            return

        status = result.get("status", "benign")
        confidence = result.get("confidence", 0)
        threat_type = result.get("Type", "Malware")
        severity = result.get("Severity", "-")
        protocol = result.get("Protocol", "None")
        fname = result.get("file_name", "Unknown")
        fpath = result.get("file_path", "")

        self.current_threat_path = fpath
        self.current_threat_type = threat_type
        self.total_files_scanned += 1

        color, wash, label = T.VERDICT.get(status, T.VERDICT["idle"])
        is_threat = status in ("malware", "suspicious")
        if is_threat:
            self.total_threats_found += 1
            self.scan_history = self.scan_history[1:] + [self.total_threats_found]

        self.scan_progress_box.grid_remove()
        self.scan_placeholder.grid_remove()
        self.result_card.grid()
        self.result_card.configure(border_color=color)

        self.verdict_chip.set(T.track(label), color)
        self.lbl_res_file.configure(text=fname, text_color=T.C["text"])
        self.confidence_gauge.set(confidence, color)
        self.kv_detection.set(threat_type, color if is_threat else T.C["text"])
        self.kv_severity.set(severity,
                             color if severity in ("Critical", "High") else
                             T.C["text"])
        self.kv_protocol.set(protocol)
        self.kv_path.set(shorten(fpath, 58), T.C["text_dim"])

        self._update_pipeline(result)

        if status == "malware":
            self.lbl_res_title.configure(text="Threat detected",
                                         text_color=color)
            self.lbl_res_type.configure(
                text=threat_type.upper().replace("/", " / "),
                text_color=color)
            self.lbl_res_action.configure(
                text="Recommended: isolate this file now. Quarantine renames "
                     "and moves it into the vault where it cannot execute.",
                text_color=T.C["text_dim"])
            self.btn_action_quarantine.grid()
            self._set_system_state("threat", "Threat Detected",
                                   f"{fname} was flagged as {threat_type}. "
                                   f"Quarantine it to neutralise the file.",
                                   color)
            self.notification_manager.notify_malware_detected(fname)
            self.notification_manager.notify_scan_complete("malware", fname)
            if self.sw_auto_q.get() == 1:
                print(f"[*] Auto-Quarantining high threat: {fname}")
                self.after(500, self.action_quarantine)

        elif status == "suspicious":
            self.lbl_res_title.configure(text="Needs review",
                                         text_color=color)
            self.lbl_res_type.configure(text="MANUAL REVIEW", text_color=color)
            self.lbl_res_action.configure(
                text="The model is not confident either way. Inspect the file "
                     "yourself, or quarantine it if you did not expect it.",
                text_color=T.C["text_dim"])
            self.btn_action_quarantine.grid()
            self._set_system_state("caution", "Review Needed",
                                   f"{fname} scored in the uncertain band. "
                                   f"Decide whether to keep or isolate it.",
                                   color)
        else:
            self.lbl_res_title.configure(text="File is clean",
                                         text_color=color)
            self.lbl_res_type.configure(text="NO THREAT FOUND",
                                        text_color=color)
            self.lbl_res_action.configure(
                text="Nothing in this file matched the model or the signature "
                     "list. No action needed.",
                text_color=T.C["text_dim"])
            self.btn_action_quarantine.grid_remove()
            if self.total_threats_found == 0:
                self._set_system_state(
                    "secure", "System Secure",
                    f"{fname} came back clean. Nothing malicious found in "
                    f"this session.", T.C["ok"])
            self.notification_manager.notify_scan_complete("clean", fname)

        self.display_cloud_analysis(result)
        self.update_dashboard_stats()

    def _update_pipeline(self, result):
        """Mark which stages of the engine actually ran for this file."""
        threat_type = result.get("Type", "")
        status = result.get("status", "benign")
        confidence = result.get("confidence", 0)
        signature_hit = ("Blacklist" in threat_type or "EICAR" in threat_type)

        if signature_hit:
            self.pipeline.set("hash", "hit", "known bad")
            self.pipeline.set("features", "skip", "not needed")
            self.pipeline.set("model", "skip", "not needed")
        else:
            self.pipeline.set("hash", "done", "no match")
            if "Failed Parse" in threat_type:
                self.pipeline.set("features", "warn", "parse failed")
            else:
                self.pipeline.set("features", "done", "2381 features")
            state = {"malware": "hit", "suspicious": "warn"}.get(status, "done")
            self.pipeline.set("model", state, f"{confidence:.1f}%")

        verdict = result.get("cloud_verdict")
        if verdict:
            state = {"Malicious": "hit", "Suspicious": "warn",
                     "Clean": "done"}.get(verdict, "warn")
            self.pipeline.set("cloud", state, verdict.lower())
        else:
            self.pipeline.set("cloud", "skip", "not queried")

    def display_cloud_analysis(self, result):
        """Show the VirusTotal reputation line when the cloud was consulted."""
        analysis = result.get("cloud_analysis")
        verdict = result.get("cloud_verdict")
        if not (analysis and verdict):
            self.kv_cloud.set("Not queried", T.C["text_faint"])
            return
        colors = {
            "Malicious": T.C["danger"],
            "Suspicious": T.C["warn"],
            "Clean": T.C["ok"],
            "Unknown": T.C["text_dim"],
        }
        self.kv_cloud.set(f"{verdict}  ·  {analysis}",
                          colors.get(verdict, T.C["text_dim"]))

    def action_quarantine(self):
        """Quarantine the currently scanned threat"""
        if not self.current_threat_path:
            return
        res = quarantine_file(self.current_threat_path, self.current_threat_type)
        name = os.path.basename(self.current_threat_path)

        self.lbl_res_action.configure(text=str(res), text_color=T.C["ok"])
        self.btn_action_quarantine.grid_remove()
        self.notification_manager.notify_quarantined(name)
        self._set_system_state(
            "caution", "Threat Quarantined",
            f"{name} was moved into the vault and renamed so it cannot run. "
            f"You can restore or delete it from the Quarantine page.",
            T.C["warn"])

        self.current_threat_path = None
        self.after(400, self.result_card.grid_remove)
        self.after(420, lambda: self.scan_placeholder.grid())
        self.load_quarantine_list()
        self.load_activity_feed()

    def clear_scan_result(self):
        """Reset scan page UI"""
        self.result_card.grid_remove()
        self.scan_placeholder.grid()
        self.current_threat_path = None
        if self.total_threats_found == 0:
            self._set_system_state(
                "secure", "System Secure",
                "Nothing malicious has been found in this session.\n"
                "Run a scan or switch on the live shield to stay covered.",
                T.C["ok"])

    # ------------------------------------------------------------ quarantine

    def setup_quarantine(self):
        frame = self.frames["quarantine"]
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(frame, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        bar.grid_columnconfigure(1, weight=1)

        self.quarantine_tabs = W.SegmentedTabs(
            bar, ["Active Threats", "History"],
            command=self._switch_quarantine_tab)
        self.quarantine_tabs.grid(row=0, column=0, sticky="w")

        self.chip_vault_count = W.Chip(bar, "0 isolated", T.C["text_dim"])
        self.chip_vault_count.grid(row=0, column=1, sticky="w", padx=14)

        W.ghost_button(bar, "Refresh", self.load_quarantine_list,
                       icon_name="refresh", height=36, width=118).grid(
            row=0, column=2, sticky="e")

        holder = W.Card(frame)
        holder.grid(row=1, column=0, sticky="nsew")
        holder.grid_columnconfigure(0, weight=1)
        holder.grid_rowconfigure(0, weight=1)

        scroll_kw = dict(fg_color="transparent",
                         scrollbar_button_color=T.C["raised"],
                         scrollbar_button_hover_color=T.C["line_bright"])
        self.quarantine_list = ctk.CTkScrollableFrame(holder, **scroll_kw)
        self.quarantine_list.grid(row=0, column=0, sticky="nsew", padx=10,
                                  pady=10)
        self.quarantine_list.grid_columnconfigure(0, weight=1)

        self.history_list = ctk.CTkScrollableFrame(holder, **scroll_kw)
        self.history_list.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.history_list.grid_columnconfigure(0, weight=1)
        self.history_list.grid_remove()

        self.load_quarantine_list()

    def _switch_quarantine_tab(self, value):
        if value == "History":
            self.quarantine_list.grid_remove()
            self.history_list.grid()
        else:
            self.history_list.grid_remove()
            self.quarantine_list.grid()

    def load_quarantine_list(self):
        """Load both active and history quarantine data"""
        sync_quarantine_vault()

        W.clear(self.quarantine_list)
        W.clear(self.history_list)

        log_path = os.path.join(PROJECT_ROOT, "logs", "quarantine.json")
        if not os.path.exists(log_path):
            W.EmptyState(self.quarantine_list, "check", "Vault is empty",
                         "Nothing has been isolated yet."
                         ).grid(row=0, column=0, sticky="ew")
            W.EmptyState(self.history_list, "clock", "No history yet"
                         ).grid(row=0, column=0, sticky="ew")
            self.chip_vault_count.set("0 isolated", T.C["text_dim"])
            return

        try:
            with open(log_path, 'r') as f:
                logs = json.load(f)
        except Exception as e:
            W.EmptyState(self.quarantine_list, "alert", "Could not read vault",
                         str(e), T.C["danger"]).grid(row=0, column=0,
                                                     sticky="ew")
            return

        active = [e for e in logs if e.get('status') == "Quarantined"]

        self.chip_vault_count.set(
            f"{len(active)} isolated  ·  {len(logs)} events",
            T.C["danger"] if active else T.C["text_dim"])

        if not active:
            W.EmptyState(self.quarantine_list, "shield_check",
                         "Vault is empty",
                         "No active threats are being held.", T.C["ok"]
                         ).grid(row=0, column=0, sticky="ew")
        else:
            for i, entry in enumerate(reversed(active)):
                self.create_quarantine_item(entry, self.quarantine_list,
                                            show_actions=True, row=i)

        if not logs:
            W.EmptyState(self.history_list, "clock", "No history yet"
                         ).grid(row=0, column=0, sticky="ew")
        else:
            for i, entry in enumerate(reversed(logs)):
                self.create_quarantine_item(entry, self.history_list,
                                            show_actions=False, row=i)

    def create_quarantine_item(self, entry, parent, show_actions=True, row=0):
        """One vault entry: hazard mark, file, metadata, status, actions."""
        status = entry.get("status", "Quarantined")
        orig_path = entry.get("original_path", "Unknown")
        fname = os.path.basename(orig_path)
        timestamp = entry.get("timestamp", "").replace("T", " ")[:19]
        threat = entry.get("threat_type", "Unknown Threat")

        palette = {
            "Quarantined": (T.C["danger"], T.C["danger_dark"]),
            "Restored": (T.C["ok"], T.C["ok_dark"]),
            "Deleted": (T.C["text_dim"], T.C["surface_2"]),
            "Missing": (T.C["warn"], T.C["warn_dark"]),
        }
        color, wash = palette.get(status, palette["Quarantined"])

        item = W.Card(parent, tone="surface_2")
        item.grid(row=row, column=0, sticky="ew", pady=4, padx=2)
        item.grid_columnconfigure(1, weight=1)

        mark = ctk.CTkFrame(item, width=42, height=42, corner_radius=10,
                            fg_color=wash)
        mark.grid(row=0, column=0, rowspan=3, padx=(14, 14), pady=14)
        mark.grid_propagate(False)
        ctk.CTkLabel(mark, text="",
                     image=icon("biohazard", 20, color)).place(
            relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(item, text=fname, font=T.font(14, "bold"),
                     text_color=T.C["text"], anchor="w").grid(
            row=0, column=1, sticky="w", pady=(14, 0))
        ctk.CTkLabel(item, text=f"{threat}  ·  {timestamp}", font=T.f_small(),
                     text_color=T.C["text_dim"], anchor="w").grid(
            row=1, column=1, sticky="w")
        ctk.CTkLabel(item, text=shorten(orig_path, 66), font=T.f_micro(),
                     text_color=T.C["text_faint"], anchor="w").grid(
            row=2, column=1, sticky="w", pady=(1, 14))

        W.Badge(item, status, color, wash).grid(row=0, column=2, rowspan=3,
                                                padx=(12, 0))

        if show_actions and status == "Quarantined":
            actions = ctk.CTkFrame(item, fg_color="transparent")
            actions.grid(row=0, column=3, rowspan=3, padx=(12, 14))
            W.ghost_button(actions, "Restore",
                           lambda e=entry: self.on_restore(e),
                           icon_name="restore", height=34, width=112,
                           color=T.C["ok"]).pack(side="left", padx=(0, 8))
            W.ghost_button(actions, "Delete",
                           lambda e=entry: self.on_delete(e),
                           icon_name="trash", height=34, width=104,
                           color=T.C["danger"]).pack(side="left")

    def on_restore(self, entry):
        """Restore a quarantined file"""
        path = entry.get("original_path")
        if path:
            msg = unlock_file(path)
            print(msg)
            self.after(200, self.load_quarantine_list)
            self.after(220, self.load_activity_feed)
            if self.current_threat_path and \
                    os.path.normpath(path) == os.path.normpath(self.current_threat_path):
                self.clear_scan_result()

    def on_delete(self, entry):
        """Permanently delete a quarantined file"""
        path = entry.get("original_path")
        if path:
            msg = delete_quarantined_file(path)
            print(msg)
            self.after(200, self.load_quarantine_list)
            self.after(220, self.load_activity_feed)
            if self.current_threat_path and \
                    os.path.normpath(path) == os.path.normpath(self.current_threat_path):
                self.clear_scan_result()

    # ----------------------------------------------------------- live shield

    def setup_realtime(self):
        frame = self.frames["realtime"]
        frame.grid_columnconfigure(0, weight=3, uniform="rt")
        frame.grid_columnconfigure(1, weight=2, uniform="rt")
        frame.grid_rowconfigure(1, weight=1)

        self.realtime_folder_path = os.path.join(os.path.expanduser("~"),
                                                 "Downloads")

        # --- Control card -------------------------------------------------
        control = W.Card(frame)
        control.grid(row=0, column=0, sticky="new", padx=(0, 14), pady=(0, 14))
        control.grid_columnconfigure(1, weight=1)

        self.rt_mark = ctk.CTkFrame(control, width=72, height=72,
                                    corner_radius=20, fg_color=T.C["surface_2"])
        self.rt_mark.grid(row=0, column=0, rowspan=2, padx=22, pady=22)
        self.rt_mark.grid_propagate(False)
        self.rt_mark_icon = ctk.CTkLabel(self.rt_mark, text="",
                                         image=icon("shield", 32, T.C["idle"],
                                                    stroke=1.5))
        self.rt_mark_icon.place(relx=0.5, rely=0.5, anchor="center")

        self.lbl_rt_status = ctk.CTkLabel(control, text="Protection Off",
                                          font=T.font(21, "bold"),
                                          text_color=T.C["text_dim"],
                                          anchor="w")
        self.lbl_rt_status.grid(row=0, column=1, sticky="sw", pady=(24, 0))
        self.lbl_rt_hint = ctk.CTkLabel(
            control,
            text="New and modified files in the watched folder are not "
                 "being checked.",
            font=T.f_small(), text_color=T.C["text_faint"], anchor="w",
            justify="left", wraplength=340)
        self.lbl_rt_hint.grid(row=1, column=1, sticky="nw", pady=(4, 24))

        self.sw_realtime = ctk.CTkSwitch(
            control, text="", command=self.toggle_realtime, width=52,
            progress_color=T.C["ok"], button_color=T.C["text"],
            button_hover_color="#FFFFFF", fg_color=T.C["raised"])
        self.sw_realtime.grid(row=0, column=2, rowspan=2, padx=(10, 26))

        # --- Watched folder card ------------------------------------------
        folder = W.Card(frame)
        folder.grid(row=0, column=1, sticky="new", pady=(0, 14))
        folder.grid_columnconfigure(0, weight=1)

        W.eyebrow(folder, "Watched folder").grid(row=0, column=0, sticky="w",
                                                 padx=20, pady=(18, 6))
        self.lbl_rt_folder = ctk.CTkLabel(folder,
                                          text=shorten(self.realtime_folder_path, 40),
                                          font=T.f_code(),
                                          text_color=T.C["text"], anchor="w",
                                          justify="left", wraplength=300)
        self.lbl_rt_folder.grid(row=1, column=0, sticky="w", padx=20)
        self.btn_select_rt_folder = W.ghost_button(
            folder, "Choose Folder", self.select_realtime_folder,
            icon_name="folder", height=36)
        self.btn_select_rt_folder.grid(row=2, column=0, sticky="w", padx=20,
                                       pady=(14, 18))
        ctk.CTkLabel(folder, text="Subfolders are included.",
                     font=T.f_micro(), text_color=T.C["text_faint"],
                     anchor="w").grid(row=3, column=0, sticky="w", padx=20,
                                      pady=(0, 16))

        # --- Event log ----------------------------------------------------
        log_card = W.Card(frame)
        log_card.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(1, weight=1)
        W.heading(log_card, "Shield log", 15).grid(row=0, column=0, sticky="w",
                                                   padx=20, pady=(16, 8))
        self.rt_log = ctk.CTkScrollableFrame(
            log_card, fg_color="transparent",
            scrollbar_button_color=T.C["raised"],
            scrollbar_button_hover_color=T.C["line_bright"])
        self.rt_log.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 14))
        self.rt_log.grid_columnconfigure(0, weight=1)
        self._rt_log_rows = 0
        self.log_shield_event("Shield ready. Switch it on to start watching.",
                              T.C["text_faint"], "clock")

        # --- Covered file types -------------------------------------------
        types_card = W.Card(frame)
        types_card.grid(row=1, column=1, sticky="nsew")
        types_card.grid_columnconfigure(0, weight=1)
        W.heading(types_card, "File types covered", 15).grid(
            row=0, column=0, sticky="w", padx=20, pady=(16, 4))
        ctk.CTkLabel(types_card,
                     text="Everything else is skipped so the shield stays "
                          "light on resources.",
                     font=T.f_small(), text_color=T.C["text_faint"],
                     anchor="w", justify="left", wraplength=280).grid(
            row=1, column=0, sticky="w", padx=20, pady=(0, 12))

        chips = ctk.CTkFrame(types_card, fg_color="transparent")
        chips.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 16))
        for i, ext in enumerate(WATCHED_EXTENSIONS):
            W.Chip(chips, ext, T.C["text_dim"], dot=False,
                   font=T.font(11, "bold", mono=True)).grid(
                row=i // 3, column=i % 3, padx=4, pady=4, sticky="w")

        W.Divider(types_card).grid(row=3, column=0, sticky="ew", padx=20)
        W.eyebrow(types_card, "Watcher behaviour").grid(
            row=4, column=0, sticky="w", padx=20, pady=(14, 10))
        for i, (k, v) in enumerate((("Triggers", "Create and modify"),
                                    ("Settle time", "1 second per file"),
                                    ("Recursion", "All subfolders"),
                                    ("On detection", "Alert and open result"))):
            W.KeyValue(types_card, k, v).grid(row=5 + i, column=0, sticky="ew",
                                              padx=20, pady=(0, 10))

    def log_shield_event(self, text, color=None, glyph="shield"):
        """Append a line to the live shield log."""
        row = ctk.CTkFrame(self.rt_log, fg_color="transparent")
        row.grid(row=self._rt_log_rows, column=0, sticky="ew", pady=3)
        row.grid_columnconfigure(2, weight=1)
        self._rt_log_rows += 1

        ctk.CTkLabel(row, text=datetime.now().strftime("%H:%M:%S"),
                     font=T.f_code(), text_color=T.C["text_faint"],
                     width=70, anchor="w").grid(row=0, column=0, padx=(6, 10))
        ctk.CTkLabel(row, text="",
                     image=icon(glyph, 14, color or T.C["text_dim"])).grid(
            row=0, column=1, padx=(0, 8))
        ctk.CTkLabel(row, text=text, font=T.f_small(),
                     text_color=color or T.C["text_dim"], anchor="w",
                     justify="left", wraplength=430).grid(
            row=0, column=2, sticky="w")

    def select_realtime_folder(self):
        """Select folder for realtime protection monitoring"""
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.realtime_folder_path = folder_selected
            self.lbl_rt_folder.configure(text=shorten(folder_selected, 40))
            success = self.protector.set_watch_path(self.realtime_folder_path)
            if success:
                self.log_shield_event(
                    f"Watch folder set to {shorten(folder_selected, 44)}",
                                      T.C["steel"], "folder")
                print(f"[+] Realtime protection folder updated to: {self.realtime_folder_path}")
            else:
                self.log_shield_event("Could not use that folder",
                                      T.C["danger"], "alert")
                print("[!] Failed to update realtime protection folder")
            self.update_dashboard_stats()

    def _set_realtime_visuals(self, on, error=None):
        if error:
            self.lbl_rt_status.configure(text=error, text_color=T.C["danger"])
            self.lbl_rt_hint.configure(
                text="Pick a folder that exists and try again.")
            self.rt_mark.configure(fg_color=T.C["danger_dark"])
            self.rt_mark_icon.configure(image=icon("alert", 32, T.C["danger"],
                                                   stroke=1.5))
            return
        if on:
            self.lbl_rt_status.configure(text="Protection Active",
                                         text_color=T.C["ok"])
            self.lbl_rt_hint.configure(
                text=f"Watching {shorten(self.realtime_folder_path, 40)} and "
                     f"every subfolder for new or modified executables.")
            self.rt_mark.configure(fg_color=T.C["ok_dark"])
            self.rt_mark_icon.configure(image=icon("shield_check", 32,
                                                   T.C["ok"], stroke=1.5))
        else:
            self.lbl_rt_status.configure(text="Protection Off",
                                         text_color=T.C["text_dim"])
            self.lbl_rt_hint.configure(
                text="New and modified files in the watched folder are not "
                     "being checked.")
            self.rt_mark.configure(fg_color=T.C["surface_2"])
            self.rt_mark_icon.configure(image=icon("shield", 32, T.C["idle"],
                                                   stroke=1.5))

    def toggle_realtime(self):
        """Toggle real-time protection on/off"""
        if self.sw_realtime.get() == 1:
            if not os.path.exists(self.realtime_folder_path):
                self._set_realtime_visuals(False, error="Invalid folder")
                self.sw_realtime.deselect()
                self.log_shield_event(
                    f"Folder not found: {shorten(self.realtime_folder_path, 40)}",
                    T.C["danger"], "alert")
                print(f"[!] Cannot start protection: folder does not exist: {self.realtime_folder_path}")
                self.update_dashboard_stats()
                return

            self.protector.set_watch_path(self.realtime_folder_path)
            if self.protector.start():
                self._set_realtime_visuals(True)
                self.log_shield_event(
                    f"Shield on. Watching {shorten(self.realtime_folder_path, 44)}",
                    T.C["ok"], "shield_check")
                print(f"[+] Realtime protection started for: {self.realtime_folder_path}")
            else:
                self._set_realtime_visuals(False, error="Failed to start")
                self.sw_realtime.deselect()
                self.log_shield_event("Shield failed to start", T.C["danger"],
                                      "alert")
                print("[!] Failed to start realtime protection")
        else:
            self.protector.stop()
            self._set_realtime_visuals(False)
            self.log_shield_event("Shield switched off", T.C["text_faint"],
                                  "shield")

        self.update_dashboard_stats()

    def on_realtime_threat_detected(self, result):
        """Callback from real-time protection"""
        self.after(0, lambda: self._handle_realtime_alert(result))

    def _handle_realtime_alert(self, result):
        """Handle real-time threat alert"""
        fname = result.get("file_name", "Unknown")
        threat_type = result.get("Type", "Unknown")

        self.log_shield_event(f"Threat blocked: {fname} ({threat_type})",
                              T.C["danger"], "alert")
        self.notification_manager.notify_realtime_threat(fname)
        self.display_result(result)
        self.show_frame("scan")

    # ----------------------------------------------------------- folder scan

    def setup_quick_scan(self):
        frame = self.frames["quick"]
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(2, weight=1)

        self.selected_folder_path = None

        picker = W.Card(frame)
        picker.grid(row=0, column=0, sticky="ew")
        picker.grid_columnconfigure(1, weight=1)

        mark = ctk.CTkFrame(picker, width=46, height=46, corner_radius=12,
                            fg_color=T.C["surface_2"])
        mark.grid(row=0, column=0, rowspan=2, padx=(18, 16), pady=18)
        mark.grid_propagate(False)
        ctk.CTkLabel(mark, text="", image=icon("folder", 20, T.C["mint"])
                     ).place(relx=0.5, rely=0.5, anchor="center")

        W.eyebrow(picker, "Target folder").grid(row=0, column=1, sticky="sw",
                                                pady=(18, 0))
        self.lbl_selected_folder = ctk.CTkLabel(
            picker, text="No folder selected", font=T.f_code(),
            text_color=T.C["text_dim"], anchor="w")
        self.lbl_selected_folder.grid(row=1, column=1, sticky="nw",
                                      pady=(3, 18))

        self.btn_select_folder = W.ghost_button(
            picker, "Choose", self.select_scan_folder, icon_name="folder",
            height=40, width=124)
        self.btn_select_folder.grid(row=0, column=2, rowspan=2, padx=(12, 10))
        self.btn_start_quick = W.primary_button(
            picker, "Start Scan", self.start_quick_scan, icon_name="play",
            height=40, width=142)
        self.btn_start_quick.grid(row=0, column=3, rowspan=2, padx=(0, 18))

        status = W.Card(frame, tone="surface")
        status.grid(row=1, column=0, sticky="ew", pady=(14, 0))
        status.grid_columnconfigure(0, weight=1)
        self.lbl_quick_status = ctk.CTkLabel(
            status, text="Ready to scan.", font=T.f_small(),
            text_color=T.C["text_dim"], anchor="w")
        self.lbl_quick_status.grid(row=0, column=0, sticky="w", padx=18,
                                   pady=(14, 8))
        self.lbl_quick_counter = ctk.CTkLabel(
            status, text="", font=T.f_code(), text_color=T.C["text_faint"],
            anchor="e")
        self.lbl_quick_counter.grid(row=0, column=1, sticky="e", padx=18,
                                    pady=(14, 8))
        self.quick_progress = W.MeterBar(status, height=6, color=T.C["steel"])
        self.quick_progress.grid(row=1, column=0, columnspan=2, sticky="ew",
                                 padx=18, pady=(0, 16))

        results = W.Card(frame)
        results.grid(row=2, column=0, sticky="nsew", pady=(14, 0))
        results.grid_columnconfigure(0, weight=1)
        results.grid_rowconfigure(1, weight=1)
        W.heading(results, "Findings", 15).grid(row=0, column=0, sticky="w",
                                                padx=20, pady=(16, 8))
        self.quick_results_frame = ctk.CTkScrollableFrame(
            results, fg_color="transparent",
            scrollbar_button_color=T.C["raised"],
            scrollbar_button_hover_color=T.C["line_bright"])
        self.quick_results_frame.grid(row=1, column=0, sticky="nsew", padx=12,
                                      pady=(0, 14))
        self.quick_results_frame.grid_columnconfigure(0, weight=1)
        self._quick_rows = 0
        W.EmptyState(self.quick_results_frame, "folder",
                     "No folder scanned yet",
                     "Findings from the last folder scan appear here."
                     ).grid(row=0, column=0, sticky="ew")

    def select_scan_folder(self):
        """Select folder for quick scan"""
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.selected_folder_path = folder_selected
            self.lbl_selected_folder.configure(
                text=shorten(folder_selected, 62), text_color=T.C["text"])
            self.lbl_quick_status.configure(text="Ready to scan.",
                                            text_color=T.C["text_dim"])

    def start_quick_scan(self):
        """Start quick scan process"""
        if not self.selected_folder_path:
            self.lbl_quick_status.configure(
                text="Choose a folder first.", text_color=T.C["warn"])
            return

        self.btn_start_quick.configure(state="disabled")
        self.btn_select_folder.configure(state="disabled")
        self.quick_progress.set(0.05, T.C["steel"])
        self._quick_scanned = 0
        self.lbl_quick_counter.configure(text="0 files")
        self.lbl_quick_status.configure(
            text=f"Scanning {self.selected_folder_path}",
            text_color=T.C["text"])

        W.clear(self.quick_results_frame)
        self._quick_rows = 0
        self._quick_running = True
        self._quick_pulse(0.05)

        threading.Thread(target=self.run_quick_scan_logic, daemon=True).start()

    def _quick_pulse(self, value):
        """Indeterminate-ish bar: creeps forward while the walk runs."""
        if not getattr(self, "_quick_running", False):
            return
        value = 0.08 if value >= 0.95 else value + 0.02
        self.quick_progress.set(value)
        self.after(120, lambda: self._quick_pulse(value))

    def _on_quick_file(self, file_path):
        """Called from the scan thread for every file inspected."""
        self._quick_scanned += 1
        count = self._quick_scanned
        name = os.path.basename(file_path)
        self.after(0, lambda: self._update_quick_counter(count, name))

    def _update_quick_counter(self, count, name):
        self.lbl_quick_counter.configure(text=f"{count:,} files")
        self.lbl_quick_status.configure(text=f"Inspecting {shorten(name, 48)}")

    def run_quick_scan_logic(self):
        """Execute quick scan in background thread"""
        target = self.selected_folder_path
        threats = []

        try:
            for result in self.scanner.scan_directory(target,
                                                      callback=self._on_quick_file):
                threats.append(result)
        except Exception as e:
            print(f"Error checking directory: {e}")

        self._quick_running = False
        self.after(0, lambda: self.finish_quick_scan(threats))

    def finish_quick_scan(self, threats):
        """Display quick scan results"""
        self._quick_running = False
        self.quick_progress.set(1.0, T.C["danger"] if threats else T.C["ok"])
        self.btn_start_quick.configure(state="normal")
        self.btn_select_folder.configure(state="normal")

        scanned = getattr(self, "_quick_scanned", 0)
        self.total_files_scanned += scanned
        self.last_scan_time = datetime.now().strftime("%H:%M")
        self.last_scan_date = datetime.now().strftime("%d %b %Y")

        W.clear(self.quick_results_frame)
        self._quick_rows = 0

        if not threats:
            self.lbl_quick_status.configure(
                text=f"Scan complete. {scanned:,} files inspected, nothing "
                     f"malicious found.", text_color=T.C["ok"])
            W.EmptyState(self.quick_results_frame, "shield_check",
                         "Folder is clean",
                         f"{scanned:,} executables checked against the model.",
                         T.C["ok"]).grid(row=0, column=0, sticky="ew")
        else:
            self.total_threats_found += len(threats)
            self.scan_history = self.scan_history[1:] + [self.total_threats_found]
            self.lbl_quick_status.configure(
                text=f"Scan complete. {len(threats)} threat"
                     f"{'s' if len(threats) != 1 else ''} found in "
                     f"{scanned:,} files.", text_color=T.C["danger"])
            for threat in threats:
                self.add_quick_result_item(threat)
            self._set_system_state(
                "threat", "Threats Found",
                f"The folder scan flagged {len(threats)} file"
                f"{'s' if len(threats) != 1 else ''}. Review them on the "
                f"Folder Scan page.", T.C["danger"])

        self.update_dashboard_stats()

    def add_quick_result_item(self, threat):
        """Add a threat item to quick scan results"""
        item = W.Card(self.quick_results_frame, tone="surface_2")
        item.grid(row=self._quick_rows, column=0, sticky="ew", pady=4, padx=2)
        item.grid_columnconfigure(1, weight=1)
        self._quick_rows += 1

        mark = ctk.CTkFrame(item, width=36, height=36, corner_radius=9,
                            fg_color=T.C["danger_dark"])
        mark.grid(row=0, column=0, rowspan=2, padx=(14, 14), pady=12)
        mark.grid_propagate(False)
        ctk.CTkLabel(mark, text="", image=icon("alert", 17, T.C["danger"])
                     ).place(relx=0.5, rely=0.5, anchor="center")

        path = threat['file_path']
        ctk.CTkLabel(item, text=os.path.basename(path), font=T.f_body_bold(),
                     text_color=T.C["text"], anchor="w").grid(
            row=0, column=1, sticky="w", pady=(12, 0))
        ctk.CTkLabel(item,
                     text=f"{threat.get('Type', 'Unknown')}  ·  "
                          f"{threat.get('confidence', 0):.1f}% confidence",
                     font=T.f_micro(), text_color=T.C["text_faint"],
                     anchor="w").grid(row=1, column=1, sticky="w",
                                      pady=(1, 12))

        W.danger_button(
            item, "Quarantine",
            lambda p=path, t=threat.get('Type', 'Generic'):
                self.quick_quarantine(p, t, item),
            icon_name="vault", height=34, width=136).grid(
            row=0, column=2, rowspan=2, padx=(12, 14))

    def quick_quarantine(self, path, threat_type, widget):
        """Quarantine a threat from quick scan results"""
        res = quarantine_file(path, threat_type)
        print(res)
        widget.destroy()
        self.load_quarantine_list()
        self.load_activity_feed()

    # ------------------------------------------------------ cloud reputation

    def setup_cloud_protection(self):
        frame = self.frames["cloud_protection"]
        frame.grid_columnconfigure(0, weight=3, uniform="cloud")
        frame.grid_columnconfigure(1, weight=2, uniform="cloud")
        frame.grid_rowconfigure(2, weight=1)

        main = W.Card(frame)
        main.grid(row=0, column=0, sticky="new", padx=(0, 14), pady=(0, 14))
        main.grid_columnconfigure(1, weight=1)

        mark = ctk.CTkFrame(main, width=56, height=56, corner_radius=15,
                            fg_color=T.C["steel_dark"])
        mark.grid(row=0, column=0, rowspan=2, padx=20, pady=20)
        mark.grid_propagate(False)
        ctk.CTkLabel(mark, text="", image=icon("cloud", 26, T.C["steel"],
                                               stroke=1.5)).place(
            relx=0.5, rely=0.5, anchor="center")

        self.lbl_cloud_status = ctk.CTkLabel(main, text="Cloud lookup off",
                                             font=T.font(19, "bold"),
                                             text_color=T.C["text_dim"],
                                             anchor="w")
        self.lbl_cloud_status.grid(row=0, column=1, sticky="sw", pady=(22, 0))
        ctk.CTkLabel(main,
                     text="Second opinion from VirusTotal for files the local "
                          "model is unsure about.",
                     font=T.f_small(), text_color=T.C["text_faint"],
                     anchor="w", justify="left", wraplength=380).grid(
            row=1, column=1, sticky="nw", pady=(3, 22))

        self.sw_cloud_scan = ctk.CTkSwitch(
            main, text="", command=self.toggle_cloud_scan, width=52,
            progress_color=T.C["steel"], button_color=T.C["text"],
            button_hover_color="#FFFFFF", fg_color=T.C["raised"])
        self.sw_cloud_scan.grid(row=0, column=2, rowspan=2, padx=(10, 24))

        # Privacy note
        privacy = W.Card(frame, tone="surface")
        privacy.grid(row=0, column=1, sticky="new", pady=(0, 14))
        privacy.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(privacy, text="", image=icon("vault", 18, T.C["ok"])).grid(
            row=0, column=0, padx=(20, 12), pady=(20, 0), sticky="n")
        ctk.CTkLabel(privacy, text="Hash only", font=T.f_body_bold(),
                     text_color=T.C["ok"], anchor="w").grid(
            row=0, column=1, sticky="w", pady=(18, 0))
        ctk.CTkLabel(privacy,
                     text="Only the SHA-256 of a file leaves this machine. "
                          "File contents are never uploaded.",
                     font=T.f_small(), text_color=T.C["text_dim"], anchor="w",
                     justify="left", wraplength=270).grid(
            row=1, column=1, sticky="w", padx=(0, 20), pady=(4, 20))

        # API key
        keycard = W.Card(frame)
        keycard.grid(row=1, column=0, sticky="new", padx=(0, 14))
        keycard.grid_columnconfigure(0, weight=1)
        W.heading(keycard, "API credentials", 15).grid(row=0, column=0,
                                                       sticky="w", padx=20,
                                                       pady=(18, 4))
        ctk.CTkLabel(keycard,
                     text="Paste a VirusTotal API key. It is stored in "
                          "config/cloud_config.json on this machine.",
                     font=T.f_small(), text_color=T.C["text_faint"],
                     anchor="w", justify="left", wraplength=480).grid(
            row=1, column=0, sticky="w", padx=20)

        entry_row = ctk.CTkFrame(keycard, fg_color="transparent")
        entry_row.grid(row=2, column=0, sticky="ew", padx=20, pady=(14, 8))
        entry_row.grid_columnconfigure(0, weight=1)
        self.entry_api_key = ctk.CTkEntry(
            entry_row, placeholder_text="VirusTotal API key", height=40,
            font=T.f_code(), show="*", fg_color=T.C["surface_2"],
            border_color=T.C["line"], corner_radius=T.RAD["md"],
            text_color=T.C["text"])
        self.entry_api_key.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        W.primary_button(entry_row, "Save Key", self.save_api_key,
                         icon_name="key", height=40, width=132).grid(row=0,
                                                                     column=1)
        self.lbl_api_feedback = ctk.CTkLabel(keycard, text="",
                                             font=T.f_micro(),
                                             text_color=T.C["ok"], anchor="w")
        self.lbl_api_feedback.grid(row=3, column=0, sticky="w", padx=20,
                                   pady=(0, 18))

        # Limits
        limits = W.Card(frame)
        limits.grid(row=1, column=1, sticky="new")
        limits.grid_columnconfigure(0, weight=1)
        W.heading(limits, "How it is used", 15).grid(row=0, column=0,
                                                     sticky="w", padx=20,
                                                     pady=(18, 12))
        facts = [
            ("Triggered on", "Uncertain verdicts only"),
            ("Free tier", "4 lookups per minute"),
            ("Cache", "Results kept 24 hours"),
            ("Timeout", "10 seconds"),
        ]
        for i, (k, v) in enumerate(facts):
            kv = W.KeyValue(limits, k, v)
            kv.grid(row=1 + i, column=0, sticky="ew", padx=20,
                    pady=(0, 18 if i == len(facts) - 1 else 10))

        # What a cloud answer actually changes
        rules = W.Card(frame)
        rules.grid(row=2, column=0, columnspan=2, sticky="new", pady=(14, 0))
        rules.grid_columnconfigure(0, weight=1)
        W.heading(rules, "What a cloud answer changes", 15).grid(
            row=0, column=0, sticky="w", padx=20, pady=(18, 4))
        ctk.CTkLabel(rules,
                     text="The local model always decides first. Cloud "
                          "results only move verdicts that were already "
                          "uncertain, and they never override a signature "
                          "match.",
                     font=T.f_small(), text_color=T.C["text_faint"],
                     anchor="w", justify="left", wraplength=820).grid(
            row=1, column=0, sticky="w", padx=20)

        grid = ctk.CTkFrame(rules, fg_color="transparent")
        grid.grid(row=2, column=0, sticky="ew", padx=20, pady=(14, 20))
        grid.grid_columnconfigure((0, 1, 2), weight=1, uniform="rules")
        adjustments = [
            (T.C["danger"], "5 or more engines flag it",
             "Verdict is raised to malicious and confidence goes up."),
            (T.C["warn"], "A handful of engines flag it",
             "Stays under review, confidence nudged up by five points."),
            (T.C["ok"], "Nothing flags it",
             "A weak local score below 75% is dropped back to clean."),
        ]
        for i, (color, title, desc) in enumerate(adjustments):
            col = W.Card(grid, tone="surface_2")
            col.grid(row=0, column=i, sticky="nsew",
                     padx=(0 if i == 0 else 7, 0 if i == 2 else 7))
            col.grid_columnconfigure(1, weight=1)
            dot = ctk.CTkFrame(col, width=8, height=8, corner_radius=4,
                               fg_color=color)
            dot.grid(row=0, column=0, padx=(16, 10), pady=(17, 0), sticky="n")
            dot.grid_propagate(False)
            ctk.CTkLabel(col, text=title, font=T.f_body_bold(),
                         text_color=T.C["text"], anchor="w").grid(
                row=0, column=1, sticky="w", padx=(0, 16), pady=(14, 0))
            ctk.CTkLabel(col, text=desc, font=T.f_micro(),
                         text_color=T.C["text_faint"], anchor="w",
                         justify="left", wraplength=210).grid(
                row=1, column=1, sticky="w", padx=(0, 16), pady=(3, 16))

    def toggle_cloud_scan(self):
        """Toggle cloud scanning on/off"""
        enabled = self.sw_cloud_scan.get() == 1
        self.scanner.cloud_checker.set_enabled(enabled)
        self.lbl_cloud_status.configure(
            text="Cloud lookup active" if enabled else "Cloud lookup off",
            text_color=T.C["steel"] if enabled else T.C["text_dim"])
        self.update_dashboard_stats()
        print(f"[*] Cloud scanning {'ENABLED' if enabled else 'DISABLED'}")

    def save_api_key(self):
        """Save VirusTotal API key"""
        api_key = self.entry_api_key.get().strip()
        if api_key:
            self.scanner.cloud_checker.set_api_key(api_key)
            self.lbl_api_feedback.configure(text="Key saved.",
                                            text_color=T.C["ok"])
            self.after(2600, lambda: self.lbl_api_feedback.configure(text=""))
            print("[+] API key saved successfully")
        else:
            self.lbl_api_feedback.configure(text="Enter a key first.",
                                            text_color=T.C["warn"])
            print("[!] No API key entered")

    def load_cloud_settings(self):
        """Load cloud scanning settings on startup"""
        if self.scanner.cloud_checker.is_enabled():
            self.sw_cloud_scan.select()
            self.lbl_cloud_status.configure(text="Cloud lookup active",
                                            text_color=T.C["steel"])
        else:
            self.sw_cloud_scan.deselect()
            self.lbl_cloud_status.configure(text="Cloud lookup off",
                                            text_color=T.C["text_dim"])

        api_key = self.scanner.cloud_checker.get_api_key()
        if api_key:
            self.entry_api_key.insert(0, api_key)

    # -------------------------------------------------------------- settings

    def setup_settings(self):
        frame = self.frames["settings"]
        frame.grid_columnconfigure(0, weight=3, uniform="set")
        frame.grid_columnconfigure(1, weight=2, uniform="set")
        frame.grid_rowconfigure(2, weight=1)

        general = W.Card(frame)
        general.grid(row=0, column=0, sticky="new", padx=(0, 14))
        general.grid_columnconfigure(0, weight=1)
        W.heading(general, "General", 15).grid(row=0, column=0, sticky="w",
                                               padx=20, pady=(18, 14))

        notify_row = W.SettingRow(
            general, "Desktop notifications",
            "Toast alerts when a scan finishes or a threat is blocked.",
            command=self.toggle_notifications, icon_name="bell")
        notify_row.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 8))
        self.sw_notify = notify_row.switch
        self.sw_notify.select()

        W.Divider(general).grid(row=2, column=0, sticky="ew", padx=20, pady=8)

        auto_row = W.SettingRow(
            general, "Auto-quarantine high threats",
            "Move anything the model scores as malware straight into the "
            "vault without asking.", icon_name="vault")
        auto_row.grid(row=3, column=0, sticky="ew", padx=20, pady=(8, 20))
        self.sw_auto_q = auto_row.switch

        about = W.Card(frame)
        about.grid(row=0, column=1, sticky="new")
        about.grid_columnconfigure(0, weight=1)

        brand = ctk.CTkFrame(about, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        try:
            helmet = Image.open(os.path.join(ASSETS_DIR,
                                             "peacemaker_helmet.png"))
            self._about_helmet = ctk.CTkImage(light_image=helmet,
                                              dark_image=helmet, size=(44, 44))
            ctk.CTkLabel(brand, text="", image=self._about_helmet).pack(
                side="left", padx=(0, 12))
        except Exception:
            pass
        text_col = ctk.CTkFrame(brand, fg_color="transparent")
        text_col.pack(side="left", anchor="w")
        ctk.CTkLabel(text_col, text="Peacemaker AI", font=T.font(16, "bold"),
                     text_color=T.C["text"], anchor="w").pack(anchor="w")
        ctk.CTkLabel(text_col, text="Version 1.0", font=T.f_small(),
                     text_color=T.C["text_faint"], anchor="w").pack(anchor="w")

        ctk.CTkLabel(about,
                     text="Keeping the peace is worth any price.",
                     font=T.font(12, slant="italic"),
                     text_color=T.C["mint"], anchor="w").grid(
            row=1, column=0, sticky="w", padx=20, pady=(2, 14))

        for i, (k, v) in enumerate((("Vault", "quarantine_vault/"),
                                    ("Logs", "logs/quarantine.json"),
                                    ("Models", "models/"))):
            W.KeyValue(about, k, v, mono=True).grid(
                row=2 + i, column=0, sticky="ew", padx=20,
                pady=(0, 16 if i == 2 else 10))

        paths = W.Card(frame)
        paths.grid(row=1, column=0, columnspan=2, sticky="new", pady=(14, 0))
        paths.grid_columnconfigure(0, weight=1)
        W.heading(paths, "How detection works", 15).grid(row=0, column=0,
                                                         sticky="w", padx=20,
                                                         pady=(18, 12))
        steps = [
            ("chip", "Signature check",
             "SHA-256 against the blacklist and a raw EICAR string match. "
             "Instant verdict, no model needed."),
            ("file", "Feature extraction",
             "2381 EMBER features per file: byte histograms, entropy, imports, "
             "section layout, header fields."),
            ("radar", "Ensemble prediction",
             "Three LightGBM models vote, probabilities are averaged, then "
             "calibrated into confidence bands."),
            ("cloud", "Cloud fallback",
             "Only for uncertain scores, and only the file hash is sent."),
        ]
        grid = ctk.CTkFrame(paths, fg_color="transparent")
        grid.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))
        grid.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="steps")
        for i, (glyph, title, desc) in enumerate(steps):
            col = W.Card(grid, tone="surface_2")
            col.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6,
                                                           0 if i == 3 else 6))
            col.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(col, text="", image=icon(glyph, 18, T.C["mint"])).grid(
                row=0, column=0, sticky="w", padx=16, pady=(16, 8))
            ctk.CTkLabel(col, text=f"{i + 1}. {title}", font=T.f_body_bold(),
                         text_color=T.C["text"], anchor="w").grid(
                row=1, column=0, sticky="w", padx=16)
            ctk.CTkLabel(col, text=desc, font=T.f_micro(),
                         text_color=T.C["text_faint"], anchor="w",
                         justify="left", wraplength=190).grid(
                row=2, column=0, sticky="w", padx=16, pady=(4, 16))

    def toggle_notifications(self):
        """Toggle notifications on/off"""
        is_enabled = self.sw_notify.get() == 1
        self.notification_manager.set_enabled(is_enabled)
        print(f"[*] Notifications set to: {is_enabled}")


if __name__ == "__main__":
    app = AntivirusApp()
    app.mainloop()
