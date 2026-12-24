from pathlib import Path

import customtkinter as ctk
from PIL import Image

from .. import library
from . import theme as T
from .studio import open_path
from .widgets import Card, ghost_button, heading, muted


class LibraryPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        heading(top, "Library", 20).pack(side="left")
        ghost_button(top, "Open output folder", lambda: open_path(self.app.cfg["output_dir"]), width=150).pack(side="right")
        ghost_button(top, "Refresh", self.refresh, width=80).pack(side="right", padx=6)
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew")
        self.body.grid_columnconfigure((0, 1), weight=1, uniform="c")
        self._imgs = []

    def refresh(self):
        for w in self.body.winfo_children():
            w.destroy()
        self._imgs = []
        entries = library.list_entries(self.app.cfg["output_dir"])
        if not entries:
            muted(self.body, "Nothing here yet - generated models are saved automatically and show up in this list.",
                  13).grid(row=0, column=0, columnspan=2, pady=40)
            return
        for i, m in enumerate(entries):
            self._card(m).grid(row=i // 2, column=i % 2, sticky="ew", padx=6, pady=6)

    def _card(self, m):
        card = Card(self.body)
        card.grid_columnconfigure(1, weight=1)
        d = Path(m["_dir"])
        thumb = None
        frames = m.get("frames") or []
        if frames and (d / frames[0]).exists():
            try:
                im = Image.open(d / frames[0]).convert("RGBA")
                bg = Image.new("RGBA", im.size, "#0e0c17")
                bg.alpha_composite(im)
                thumb = ctk.CTkImage(bg.convert("RGB"), size=(96, 96))
                self._imgs.append(thumb)
            except Exception:
                pass
        ctk.CTkLabel(card, image=thumb, text="" if thumb else "no\npreview", width=96, height=96,
                     text_color=T.MUTED, fg_color=("#e7e1d2", "#0e0c17"), corner_radius=10).grid(
            row=0, column=0, rowspan=3, padx=12, pady=12)
        ctk.CTkLabel(card, text=(m.get("title") or "model")[:60], font=T.font(13, "bold"), anchor="w",
                     text_color=T.TEXT, wraplength=260, justify="left").grid(row=0, column=1, sticky="w", pady=(12, 0))
        dims = m.get("dims") or [0, 0, 0]
        muted(card, "%s · Dust %s · %s · from %s\n%.0f×%.0f×%.0f mm" % (
            m.get("created", ""), m.get("size", "?"), m.get("form", ""),
            "images" if m.get("mode") == "image" else "text", *dims), 11).grid(row=1, column=1, sticky="w")
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.grid(row=2, column=1, sticky="w", pady=(2, 12))
        ghost_button(row, "Open", lambda mm=m: self.app.open_in_studio(mm), width=60).pack(side="left", padx=(0, 4))
        ghost_button(row, "Folder", lambda p=d: open_path(p), width=64).pack(side="left", padx=4)
        ghost_button(row, "Delete", lambda mm=m: self._delete(mm), width=64).pack(side="left", padx=4)
        return card

    def _delete(self, m):
        library.delete_entry(m["_dir"])
        self.refresh()
