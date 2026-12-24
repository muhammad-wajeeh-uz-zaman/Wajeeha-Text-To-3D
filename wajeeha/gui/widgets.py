import math
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image, ImageOps, ImageTk

from . import theme as T


class Card(ctk.CTkFrame):
    def __init__(self, master, **kw):
        kw.setdefault("fg_color", T.PANEL)
        kw.setdefault("corner_radius", 16)
        kw.setdefault("border_width", 1)
        kw.setdefault("border_color", T.BORDER)
        super().__init__(master, **kw)


def heading(master, text, size=15):
    return ctk.CTkLabel(master, text=text, font=T.font(size, "bold"), text_color=T.TEXT, anchor="w")


def muted(master, text, size=12, **kw):
    return ctk.CTkLabel(master, text=text, font=T.font(size), text_color=T.MUTED, anchor="w", justify="left", **kw)


def primary_button(master, text, command, **kw):
    kw.setdefault("height", 44)
    return ctk.CTkButton(master, text=text, command=command, fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER,
                         text_color=T.ON_ACCENT, font=T.font(14, "bold"), corner_radius=12, **kw)


def ghost_button(master, text, command, **kw):
    kw.setdefault("height", 32)
    return ctk.CTkButton(master, text=text, command=command, fg_color=T.PANEL2, hover_color=T.BORDER,
                         text_color=T.TEXT, font=T.font(12), corner_radius=10, **kw)


class StatusPill(ctk.CTkFrame):
    """'● LM Studio  connected' - clickable."""

    def __init__(self, master, title, command=None):
        super().__init__(master, fg_color="transparent", cursor="hand2" if command else "")
        self.dot = ctk.CTkLabel(self, text="●", width=14, font=T.font(12), text_color=T.MUTED)
        self.dot.grid(row=0, column=0, rowspan=2, padx=(0, 6))
        self.title = ctk.CTkLabel(self, text=title, font=T.font(12, "bold"), text_color=T.TEXT, anchor="w")
        self.title.grid(row=0, column=1, sticky="w")
        self.sub = ctk.CTkLabel(self, text="checking…", font=T.font(11), text_color=T.MUTED, anchor="w")
        self.sub.grid(row=1, column=1, sticky="w")
        if command:
            for w in (self, self.dot, self.title, self.sub):
                w.bind("<Button-1>", lambda e: command())

    def set(self, state, text):
        col = {"ok": T.OK, "warn": T.WARN, "bad": T.BAD}.get(state, T.MUTED)
        self.dot.configure(text_color=col)
        self.sub.configure(text=text[:34])


class Viewer(tk.Canvas):
    """Software 'turntable' viewer: drag left/right to rotate the pre-rendered frames."""

    def __init__(self, master, **kw):
        super().__init__(master, highlightthickness=0, bd=0, **kw)
        self.raw, self.tkimgs = [], []
        self.idx, self.auto, self._drag, self._size = 0, True, None, (0, 0)
        self.busy_msg, self.phase, self.hint = None, 0.0, "Your 3D model will appear here"
        self.bind("<Configure>", lambda e: self._on_resize())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Double-Button-1>", lambda e: self.toggle_auto())
        self.bind("<MouseWheel>", lambda e: self._step(-1 if e.delta > 0 else 1))
        self._resize_job = None
        self.after(100, self._tick)

    # -- colours
    def bg(self):
        return "#0e0c17" if T.is_dark() else "#e7e1d2"

    def fg(self):
        return "#3a3556" if T.is_dark() else "#b8ae96"

    # -- public API
    def load(self, paths):
        self.raw = []
        for p in paths:
            try:
                self.raw.append(Image.open(p).convert("RGBA"))
            except Exception:
                pass
        self.busy_msg = None
        self.idx = 0
        self._rescale()
        self._draw()

    def clear(self, hint=None):
        self.raw, self.tkimgs, self.busy_msg = [], [], None
        if hint:
            self.hint = hint
        self._draw()

    def set_busy(self, msg):
        self.busy_msg = msg
        self._draw()

    def toggle_auto(self):
        self.auto = not self.auto

    # -- internals
    def _on_resize(self):
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(80, lambda: (self._rescale(), self._draw()))

    def _rescale(self):
        w, h = max(self.winfo_width(), 50), max(self.winfo_height(), 50)
        self._size = (w, h)
        self.tkimgs = []
        side = min(w, h)
        bgc = Image.new("RGBA", (w, h), self.bg())
        for im in self.raw:
            r = im.resize((side, side), Image.LANCZOS)
            canvas = bgc.copy()
            canvas.alpha_composite(r, ((w - side) // 2, (h - side) // 2))
            self.tkimgs.append(ImageTk.PhotoImage(canvas.convert("RGB")))

    def refresh_theme(self):
        self._rescale()
        self._draw()

    def _draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        self.configure(bg=self.bg())
        if self.tkimgs and not self.busy_msg:
            self.create_image(w // 2, h // 2, image=self.tkimgs[self.idx % len(self.tkimgs)])
            self.create_text(w // 2, h - 14, text="drag to rotate  ·  double-click to pause", fill=self.fg(),
                             font=(T.FONT, 9))
            return
        # placeholder: wireframe cube + message
        cx, cy, r = w / 2, h / 2 - 16, min(w, h) * 0.17
        a = self.phase
        pts = [(cx + r * math.cos(a + math.radians(k)), cy + r * 0.55 * math.sin(a + math.radians(k)))
               for k in (0, 90, 180, 270)]
        top = [(x, y - r * 0.9) for x, y in pts]
        for i in range(4):
            j = (i + 1) % 4
            self.create_line(*pts[i], *pts[j], fill=self.fg(), width=2)
            self.create_line(*top[i], *top[j], fill=self.fg(), width=2)
            self.create_line(*pts[i], *top[i], fill=self.fg(), width=2)
        msg = self.busy_msg or self.hint
        self.create_text(cx, cy + r * 1.7, text=msg, fill="#f0a84a" if self.busy_msg else self.fg(),
                         font=(T.FONT, 12, "bold" if self.busy_msg else "normal"), width=w - 40, justify="center")

    def _tick(self):
        try:
            if self.tkimgs and self.auto and self._drag is None and not self.busy_msg:
                self.idx = (self.idx + 1) % len(self.tkimgs)
                self._draw()
            elif not self.tkimgs or self.busy_msg:
                self.phase += 0.12 if self.busy_msg else 0.02
                self._draw()
        except tk.TclError:
            return
        self.after(110 if self.tkimgs else 60, self._tick)

    def _step(self, d):
        if self.tkimgs:
            self.idx = (self.idx + d) % len(self.tkimgs)
            self._draw()

    def _press(self, e):
        self._drag = (e.x, self.idx)

    def _motion(self, e):
        if self._drag and self.tkimgs:
            x0, i0 = self._drag
            per = max(10, self._size[0] // max(len(self.tkimgs), 1) // 2)
            self.idx = (i0 + int((e.x - x0) / per)) % len(self.tkimgs)
            self._draw()

    def _release(self, e):
        self._drag = None


class Toast(ctk.CTkLabel):
    def __init__(self, master):
        super().__init__(master, text="", font=T.font(12, "bold"), corner_radius=10, height=34, padx=16,
                         fg_color=T.PANEL2, text_color=T.TEXT)
        self._job = None

    def show(self, text, kind="info", ms=3800):
        col = {"ok": T.OK, "bad": T.BAD, "warn": T.WARN}.get(kind)
        self.configure(text="  " + text + "  ", text_color=col or T.TEXT)
        self.place(relx=1.0, rely=0.0, x=-24, y=18, anchor="ne")
        self.lift()
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(ms, self.place_forget)


class ImageSlots(ctk.CTkFrame):
    """Four thumbnail slots (order matters). Click '+' to add images, a thumbnail to replace it, ✕ to remove."""

    EXTS = [("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.gif *.tif *.tiff"), ("All files", "*.*")]

    def __init__(self, master, on_change=None, slots=4, size=70):
        super().__init__(master, fg_color="transparent")
        self.paths, self.captions = [], ["1", "2", "3", "4"]
        self.slots, self.size, self.on_change = slots, size, on_change
        self._imgs = []
        self.refresh()

    # ---- API
    def set_paths(self, paths):
        self.paths = [str(p) for p in paths][: self.slots]
        self.refresh()

    def set_captions(self, caps):
        self.captions = caps
        self.refresh()

    def clear(self):
        self.paths = []
        self.refresh()
        self._changed()

    def remove(self, i):
        if i < len(self.paths):
            del self.paths[i]
            self.refresh()
            self._changed()

    def add_dialog(self):
        files = filedialog.askopenfilenames(title="Choose image(s)", filetypes=self.EXTS)
        self._add(list(files))

    # ---- internals
    def _changed(self):
        if self.on_change:
            self.on_change()

    def _add(self, files):
        room = self.slots - len(self.paths)
        if files and room <= 0:
            return
        self.paths += [str(f) for f in files][:room]
        self.refresh()
        self._changed()

    def _pick(self, i):
        if i < len(self.paths):
            f = filedialog.askopenfilename(title="Replace image", filetypes=self.EXTS)
            if f:
                self.paths[i] = f
                self.refresh()
                self._changed()
        else:
            self.add_dialog()

    def _thumb(self, path):
        try:
            im = Image.open(path)
            im = ImageOps.exif_transpose(im).convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.getchannel("A"))
            bg.thumbnail((self.size * 2, self.size * 2))
            sq = Image.new("RGB", (bg.width if bg.width > bg.height else bg.height,) * 2, "white")
            sq.paste(bg, ((sq.width - bg.width) // 2, (sq.height - bg.height) // 2))
            return ctk.CTkImage(sq, size=(self.size, self.size))
        except Exception:
            return None

    def refresh(self):
        for w in self.winfo_children():
            w.destroy()
        self._imgs = []
        for i in range(self.slots):
            cell = ctk.CTkFrame(self, fg_color="transparent")
            cell.grid(row=0, column=i, padx=3)
            thumb = self._thumb(self.paths[i]) if i < len(self.paths) else None
            if thumb:
                self._imgs.append(thumb)
                btn = ctk.CTkButton(cell, text="", image=thumb, width=self.size, height=self.size, corner_radius=12,
                                    fg_color="white", hover_color="#dddddd", command=lambda i=i: self._pick(i))
            else:
                btn = ctk.CTkButton(cell, text="+", width=self.size, height=self.size, corner_radius=12,
                                    font=T.font(28), fg_color=T.PANEL2, hover_color=T.BORDER, text_color=T.MUTED,
                                    border_width=1, border_color=T.BORDER, command=lambda i=i: self._pick(i))
            btn.grid(row=0, column=0)
            if thumb:
                ctk.CTkButton(cell, text="✕", width=22, height=22, corner_radius=11, font=T.font(10, "bold"),
                              fg_color=T.BAD, hover_color="#ff8a96", text_color="white",
                              command=lambda i=i: self.remove(i)).place(in_=btn, relx=1.0, rely=0.0, x=-3, y=3,
                                                                         anchor="ne")
            ctk.CTkLabel(cell, text=self.captions[i] if i < len(self.captions) else "", font=T.font(10),
                         text_color=T.MUTED).grid(row=1, column=0, pady=(2, 0))
