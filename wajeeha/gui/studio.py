import ast
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from .. import imageprep, library, lmstudio, prompts, runtime
from . import theme as T
from .widgets import Card, ImageSlots, Viewer, ghost_button, heading, muted, primary_button

EXAMPLES = [
    ("Treasure chest", "A wooden treasure chest.",
     "A rectangular chest with a rounded arched lid, iron corner brackets, two horizontal iron bands and a brass lock plate on the front.", "parts"),
    ("Desk lamp", "A desk lamp for lighting a workspace.",
     "A round weighted base, a thin two-segment arm and a cone-shaped shade at the end.", "parts"),
    ("Potted plant", "A potted houseplant.",
     "A terracotta pot on a saucer with soil and five broad, oval green leaves on thin stems.", "parts"),
    ("Spur gear", "A spur gear for transmitting rotation between shafts.",
     "A flat round gear with 24 teeth, a central bore with a keyway and four round lightening holes.", "flat"),
    ("Fire hydrant", "A red street fire hydrant.",
     "A short cylindrical barrel on a wide base, a domed cap with a bolt on top and two side outlet nozzles with caps.", "parts"),
    ("Mushroom", "A toadstool mushroom.",
     "A thick pale stem with a wide dome cap covered in small round white spots and a ring around the stem.", "parts"),
    ("Stone tower", "A medieval stone watchtower.",
     "A tall round tower with a crenellated top, a pointed wooden door, narrow arrow-slit windows and a conical roof.", "parts"),
    ("Park bench", "A park bench for sitting outdoors.",
     "Wooden slats for the seat and backrest supported by two cast-iron side frames with curved armrests.", "parts"),
]

# label -> (key, min images, max images, tip)
IMAGE_TYPES = {
    "One photo": ("photo", 1, 1,
                  "One object, whole in frame, on a clean background."),
    "Photos around the object (1-4)": ("photos", 1, 4,
                  "Shots from different sides, like on a turntable. Any lighting; you don't need to say the angles."),
    "Reference sheet / concept art": ("sheet", 1, 1,
                  "A turnaround or orthographic sheet with several views on ONE image (longest side about 768 px). "
                  "Labels and dimension lines are fine."),
    "Four views of a mesh (A-D)": ("views", 1, 4,
                  "Turns a mesh, scan or render into an editable asset. Square 512×512 views, whole object, plain "
                  "light background, added IN ORDER A to D (angles below). Four views give the best result."),
    "CAD part - four views": ("cad", 4, 4,
                  "Exactly four views in order A to D (same angles as the mesh views). Output style switches to "
                  "Flat: one solid built like a CAD feature tree."),
}
VIEW_CAPTIONS = ["A  45° / +35°", "B  225° / +35°", "C  135° / −35°", "D  315° / −35°"]

KEYWORDS = r"\b(def|return|for|in|if|else|elif|import|from|as|with|lambda|True|False|None|range|and|or|not)\b"


class StudioPage(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.busy = False
        self.cancel = threading.Event()
        self.current_dir: Path | None = None
        self.current_meta: dict | None = None
        self._buf, self._buf_lock = [], threading.Lock()
        self._tok_count, self._t_start = 0, 0.0
        self._streaming = False

        self.grid_columnconfigure(0, weight=0, minsize=420)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_left()
        self._build_right()
        self.refresh_model_label()

    # ------------------------------------------------------------------ layout
    def _build_left(self):
        card = Card(self)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 12), pady=0)
        card.grid_columnconfigure(0, weight=1)
        body = ctk.CTkScrollableFrame(card, fg_color="transparent", corner_radius=0)
        body.grid(row=0, column=0, sticky="nsew", padx=6, pady=(10, 0))
        body.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)

        r = 0
        heading(body, "Create a 3D model", 17).grid(row=r, column=0, sticky="w", padx=10); r += 1
        muted(body, "Describe it in words - or show Dust a picture. Dust writes Sand3D code, Wajeeha builds it.",
              12, wraplength=360).grid(row=r, column=0, sticky="w", padx=10, pady=(0, 10)); r += 1

        muted(body, "INPUT", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.input_mode = "text"
        self.mode_btn = ctk.CTkSegmentedButton(
            body, values=["Text", "Image"], command=self._input_mode_changed, height=34, font=T.font(13, "bold"),
            selected_color=T.VIOLET, selected_hover_color="#9d83ff", text_color=T.TEXT,
            unselected_color=T.PANEL2, unselected_hover_color=T.BORDER, fg_color=T.PANEL2)
        self.mode_btn.set("Text")
        self.mode_btn.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 10)); r += 1

        self.text_frame = ctk.CTkFrame(body, fg_color="transparent")
        self.image_frame = ctk.CTkFrame(body, fg_color="transparent")
        for f in (self.text_frame, self.image_frame):
            f.grid(row=r, column=0, sticky="ew")
            f.grid_columnconfigure(0, weight=1)
        self.image_frame.grid_remove()
        r += 1
        self._build_text_inputs(self.text_frame)
        self._build_image_inputs(self.image_frame)

        # ---- shared options
        muted(body, "DUST MODEL", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.size_btn = ctk.CTkSegmentedButton(
            body, values=["2B", "4B", "9B"], command=self._size_changed, height=34, font=T.font(13, "bold"),
            selected_color=T.VIOLET, selected_hover_color="#9d83ff", unselected_color=T.PANEL2,
            unselected_hover_color=T.BORDER, fg_color=T.PANEL2, text_color=T.TEXT)
        self.size_btn.set(self.app.cfg["active_size"])
        self.size_btn.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 2)); r += 1
        self.model_lbl = muted(body, "", 11)
        self.model_lbl.grid(row=r, column=0, sticky="w", padx=10, pady=(0, 10)); r += 1

        muted(body, "OUTPUT STYLE", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.form = ctk.CTkSegmentedButton(
            body, values=["Parts (objects)", "Flat (CAD solid)"], height=32, font=T.font(12),
            selected_color=T.VIOLET, selected_hover_color="#9d83ff", text_color=T.TEXT,
            unselected_color=T.PANEL2, unselected_hover_color=T.BORDER, fg_color=T.PANEL2)
        self.form.set("Flat (CAD solid)" if self.app.cfg.get("last_form") == "flat" else "Parts (objects)")
        self.form.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 6)); r += 1
        self.joints = ctk.CTkSwitch(body, text="Declare moving joints (hinges, sliders)", font=T.font(12),
                                    progress_color=T.VIOLET)
        self.joints.grid(row=r, column=0, sticky="w", padx=12, pady=(2, 10)); r += 1

        muted(body, "TARGET SIZE", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        row = ctk.CTkFrame(body, fg_color="transparent")
        row.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 10)); r += 1
        self.size_mode = ctk.CTkOptionMenu(row, values=["Let the model decide", "Largest side (mm)", "Bounding box W×D×H (mm)"],
                                           command=self._mode_changed, width=210, height=30, font=T.font(12),
                                           fg_color=T.PANEL2, button_color=T.BORDER, text_color=T.TEXT)
        self.size_mode.pack(side="left")
        self.dims = [ctk.CTkEntry(row, width=52, height=30, placeholder_text=p, font=T.font(12)) for p in ("W", "D", "H")]

        # ---- action area (outside the scroll area so it is always visible)
        foot = ctk.CTkFrame(card, fg_color="transparent")
        foot.grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 14))
        foot.grid_columnconfigure(0, weight=1)
        self.go_btn = primary_button(foot, "✦  Generate 3D model", self.on_go)
        self.go_btn.grid(row=0, column=0, sticky="ew")
        self.progress = ctk.CTkProgressBar(foot, height=6, progress_color=T.ACCENT, fg_color=T.PANEL2)
        self.progress.set(0)
        self.progress.grid(row=1, column=0, sticky="ew", pady=(10, 4))
        self.status = ctk.CTkLabel(foot, text="Ready.", font=T.font(12), text_color=T.MUTED, anchor="w",
                                   justify="left", wraplength=370)
        self.status.grid(row=2, column=0, sticky="w")

    def _build_text_inputs(self, f):
        r = 0
        muted(f, "WHAT IS IT?", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.what = ctk.CTkEntry(f, height=38, font=T.font(13), corner_radius=10, fg_color=T.PANEL2,
                                 border_color=T.BORDER,
                                 placeholder_text="An electric guitar for playing amplified music.")
        self.what.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 10)); r += 1
        muted(f, "WHAT DOES IT LOOK LIKE?", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.look = ctk.CTkTextbox(f, height=112, font=T.font(13), corner_radius=10, fg_color=T.PANEL2,
                                   border_width=1, border_color=T.BORDER, wrap="word")
        self.look.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 4)); r += 1
        muted(f, "Shapes, parts, proportions, materials. Dust builds objects, plants, rocks, terrain and CAD "
                 "parts - not creatures or people.", 11, wraplength=360).grid(
            row=r, column=0, sticky="w", padx=10, pady=(0, 10)); r += 1
        muted(f, "TRY AN EXAMPLE", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        chips = ctk.CTkFrame(f, fg_color="transparent")
        chips.grid(row=r, column=0, sticky="ew", padx=6, pady=(2, 8)); r += 1
        x = y = 0
        for ex in EXAMPLES:
            b = ctk.CTkButton(chips, text=ex[0], height=26, corner_radius=13, font=T.font(11), width=10,
                              fg_color=T.PANEL2, hover_color=T.BORDER, text_color=T.TEXT,
                              command=lambda e=ex: self.fill_example(e))
            b.grid(row=y, column=x, padx=3, pady=3, sticky="w")
            x += 1
            if x == 3:
                x, y = 0, y + 1
        ctk.CTkButton(chips, text="🎲 Surprise me", height=26, corner_radius=13, font=T.font(11, "bold"), width=10,
                      fg_color=T.VIOLET, hover_color="#9d83ff", text_color="white",
                      command=lambda: self.fill_example(random.choice(EXAMPLES))).grid(
            row=y + 1, column=0, padx=3, pady=3, sticky="w")

    def _build_image_inputs(self, f):
        r = 0
        muted(f, "WHAT KIND OF IMAGE(S)?", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.img_type = ctk.CTkOptionMenu(f, values=list(IMAGE_TYPES), command=self._img_type_changed, height=32,
                                          font=T.font(12), fg_color=T.PANEL2, button_color=T.BORDER,
                                          text_color=T.TEXT, dynamic_resizing=False, width=360)
        self.img_type.grid(row=r, column=0, sticky="w", padx=10, pady=(2, 6)); r += 1
        self.img_hint = muted(f, "", 11, wraplength=360)
        self.img_hint.grid(row=r, column=0, sticky="w", padx=10, pady=(0, 10)); r += 1
        muted(f, "IMAGES  (up to 4 - order matters for views)", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.slots = ImageSlots(f, on_change=self._slots_changed)
        self.slots.grid(row=r, column=0, sticky="w", padx=6, pady=(4, 4)); r += 1
        row = ctk.CTkFrame(f, fg_color="transparent")
        row.grid(row=r, column=0, sticky="w", padx=10, pady=(2, 10)); r += 1
        ghost_button(row, "Add images…", self.slots.add_dialog, width=110).pack(side="left")
        ghost_button(row, "Clear", self.slots.clear, width=64).pack(side="left", padx=6)
        muted(f, "NAME  (optional, used for the saved folder)", 11).grid(row=r, column=0, sticky="w", padx=10); r += 1
        self.img_name = ctk.CTkEntry(f, height=34, font=T.font(13), corner_radius=10, fg_color=T.PANEL2,
                                     border_color=T.BORDER, placeholder_text="e.g. red guitar")
        self.img_name.grid(row=r, column=0, sticky="ew", padx=10, pady=(2, 10)); r += 1
        muted(f, "Needs a vision-enabled model in LM Studio (the GGUF plus its mmproj file) - see README.", 11,
              wraplength=360).grid(row=r, column=0, sticky="w", padx=10, pady=(0, 10)); r += 1
        self._prev_img_key = None
        self._img_type_changed(self.img_type.get())

    def _build_right(self):
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=3)
        right.grid_rowconfigure(2, weight=2)

        self.banner = ctk.CTkFrame(right, fg_color=("#fbe9c8", "#3a2c12"), corner_radius=12)
        self.banner_lbl = ctk.CTkLabel(self.banner, text="", font=T.font(12), text_color=T.TEXT, anchor="w",
                                       justify="left", wraplength=560)
        self.banner_lbl.pack(side="left", padx=14, pady=10)
        ghost_button(self.banner, "Open Settings", lambda: self.app.go("settings")).pack(side="right", padx=10)

        vcard = Card(right)
        vcard.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        vcard.grid_columnconfigure(0, weight=1)
        vcard.grid_rowconfigure(0, weight=1)
        self.viewer = Viewer(vcard)
        self.viewer.grid(row=0, column=0, sticky="nsew", padx=3, pady=3)
        bar = ctk.CTkFrame(vcard, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=12, pady=(2, 10))
        self.info = ctk.CTkLabel(bar, text="No model yet", font=T.font(12), text_color=T.MUTED, anchor="w")
        self.info.pack(side="left")
        self.exp_btns = {}
        for fmt in ("ply", "stl", "obj", "glb"):
            b = ghost_button(bar, "⬇ " + fmt.upper(), lambda f=fmt: self.export(f), width=64, state="disabled")
            b.pack(side="right", padx=3)
            self.exp_btns[fmt] = b
        self.folder_btn = ghost_button(bar, "📂", self.open_folder, width=36, state="disabled")
        self.folder_btn.pack(side="right", padx=(3, 10))

        tabs = ctk.CTkTabview(right, fg_color=T.PANEL, corner_radius=16, border_width=1, border_color=T.BORDER,
                              segmented_button_selected_color=T.VIOLET,
                              segmented_button_unselected_color=T.PANEL2)
        tabs.grid(row=2, column=0, sticky="nsew")
        self.tabs = tabs
        tp = tabs.add("Sand3D program")
        tl = tabs.add("Log")
        tp.grid_columnconfigure(0, weight=1)
        tp.grid_rowconfigure(0, weight=1)
        self.code = ctk.CTkTextbox(tp, font=T.mono(12), wrap="none", fg_color=("#f6f2e8", "#110f1a"), corner_radius=10)
        self.code.grid(row=0, column=0, sticky="nsew")
        cbar = ctk.CTkFrame(tp, fg_color="transparent")
        cbar.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        muted(cbar, "Edit any number, then rebuild - that's how you make variants.", 11).pack(side="left")
        ghost_button(cbar, "Copy", self.copy_code, width=60).pack(side="right", padx=3)
        ghost_button(cbar, "▶ Build this program", self.on_run_edited, width=140).pack(side="right", padx=3)
        tl.grid_columnconfigure(0, weight=1)
        tl.grid_rowconfigure(0, weight=1)
        self.log = ctk.CTkTextbox(tl, font=T.mono(11), wrap="word", fg_color=("#f6f2e8", "#110f1a"), corner_radius=10)
        self.log.grid(row=0, column=0, sticky="nsew")
        for tag, col in (("kw", "#c792ea"), ("str", "#a5e075"), ("cm", "#6b6788"), ("num", "#f0a84a"), ("fn", "#82aaff")):
            self.code.tag_config(tag, foreground=col)

    # ------------------------------------------------------------------ small helpers
    def refresh_model_label(self):
        self.size_btn.set(self.app.cfg["active_size"])
        self.model_lbl.configure(text="LM Studio model:  " + (self.app.cfg.active_model or "(not set - see Settings)"))

    def update_env(self):
        env = self.app.env
        msg = None
        if env.runtime_ok is False:
            msg = ("The 3D runtime isn't ready (%s). Code can still be generated, but building models needs "
                   "Python 3.13 + Blender's bpy." % (env.runtime_msg or "not installed"))
        if msg:
            self.banner_lbl.configure(text=msg)
            self.banner.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        else:
            self.banner.grid_forget()

    def say(self, text, kind=None):
        col = {"ok": T.OK, "bad": T.BAD, "warn": T.WARN}.get(kind, T.MUTED)
        self.status.configure(text=text, text_color=col)

    def log_line(self, text):
        self.log.insert("end", text.rstrip() + "\n")
        self.log.see("end")

    def _size_changed(self, v):
        self.app.cfg["active_size"] = v
        self.app.cfg.save()
        self.refresh_model_label()
        self.app.refresh_header_model()

    def _mode_changed(self, v):
        for e in self.dims:
            e.pack_forget()
        if v.startswith("Largest"):
            self.dims[0].configure(placeholder_text="mm")
            self.dims[0].pack(side="left", padx=(8, 0))
        elif v.startswith("Bounding"):
            for e in self.dims:
                e.pack(side="left", padx=(6, 0))

    def _input_mode_changed(self, v):
        self.input_mode = "image" if v == "Image" else "text"
        if self.input_mode == "image":
            self.text_frame.grid_remove()
            self.image_frame.grid()
        else:
            self.image_frame.grid_remove()
            self.text_frame.grid()

    def _img_type_changed(self, label):
        key, mn, mx, tip = IMAGE_TYPES[label]
        self.img_hint.configure(text=tip)
        self.slots.set_captions(VIEW_CAPTIONS if key in ("views", "cad") else ["1", "2", "3", "4"])
        if key == "cad":
            self.form.set("Flat (CAD solid)")
        elif self._prev_img_key == "cad":
            self.form.set("Parts (objects)")
        self._prev_img_key = key

    def _slots_changed(self):
        pass

    def fill_example(self, ex):
        self.mode_btn.set("Text")
        self._input_mode_changed("Text")
        self.what.delete(0, "end")
        self.what.insert(0, ex[1])
        self.look.delete("1.0", "end")
        self.look.insert("1.0", ex[2])
        self.form.set("Flat (CAD solid)" if ex[3] == "flat" else "Parts (objects)")

    def set_busy(self, busy):
        self.busy = busy
        if busy:
            self.go_btn.configure(text="■  Stop", fg_color=T.BAD, hover_color="#ff8a96", text_color="white")
        else:
            self.go_btn.configure(text="✦  Generate 3D model", fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER,
                                  text_color=T.ON_ACCENT)
            self.progress.stop()
            self.progress.configure(mode="determinate")

    # ------------------------------------------------------------------ request
    def _request(self):
        image_mode = self.input_mode == "image"
        what = look = title = ""
        img_paths, img_label = [], ""
        if image_mode:
            img_label = self.img_type.get()
            key, mn, mx, _ = IMAGE_TYPES[img_label]
            img_paths = list(self.slots.paths)
            if not (mn <= len(img_paths) <= mx):
                need = ("exactly %d image%s" % (mn, "" if mn == 1 else "s")) if mn == mx else "%d to %d images" % (mn, mx)
                self.app.toast("“%s” needs %s (you added %d)." % (img_label.split(" (")[0], need, len(img_paths)), "warn")
                return None
            title = self.img_name.get().strip() or Path(img_paths[0]).stem
        else:
            what, look = self.what.get().strip(), self.look.get("1.0", "end").strip()
            if not what and not look:
                self.app.toast("Describe your object first.", "warn")
                return None
            title = what or look
        form = "flat" if self.form.get().startswith("Flat") else "parts"
        bbox = largest = None
        try:
            mode = self.size_mode.get()
            if mode.startswith("Largest"):
                largest = float(self.dims[0].get())
                if largest <= 0:
                    raise ValueError
            elif mode.startswith("Bounding"):
                w, d, h = (float(e.get()) for e in self.dims)
                if min(w, d, h) <= 0:
                    raise ValueError
                # Sand3D solids are centred in X/Y and start at Z = 0
                bbox = ([-w / 2, -d / 2, 0], [w / 2, d / 2, h])
        except ValueError:
            self.app.toast("Enter valid positive numbers for the target size.", "warn")
            return None
        cfg = self.app.cfg
        cfg["last_form"] = form
        header = prompts.build_header(form, bool(self.joints.get()), cfg["generation"]["sand3d_version"], bbox, largest)
        return {"mode": "image" if image_mode else "text", "image_paths": img_paths, "image_type": img_label,
                "what": what, "look": look, "text": "" if image_mode else prompts.build_text(what, look),
                "form": form, "header": header, "title": title, "size": cfg["active_size"],
                "model": cfg.active_model, "joints": bool(self.joints.get())}

    # ------------------------------------------------------------------ actions
    def on_go(self):
        if self.busy:
            self.cancel.set()
            self.say("Stopping…", "warn")
            return
        req = self._request()
        if not req:
            return
        if not req["model"]:
            self.app.toast("Set the LM Studio model name in Settings first.", "warn")
            self.app.go("settings")
            return
        self._start(req, None)

    def on_run_edited(self):
        if self.busy:
            return
        program = self.code.get("1.0", "end").strip()
        if not program:
            self.app.toast("There is no program to build yet.", "warn")
            return
        req = self.current_meta or {"what": "edited program", "look": "", "text": "", "form": "parts",
                                    "header": "", "title": "edited program", "size": self.app.cfg["active_size"],
                                    "model": "", "joints": False}
        req = dict(req)
        req.pop("images", None)
        req.pop("image_paths", None)
        self._start(req, program + "\n")

    def _start(self, req, program):
        self.cancel.clear()
        self.set_busy(True)
        self.log.delete("1.0", "end")
        if program is None:
            self.code.delete("1.0", "end")
        self.viewer.set_busy("Waking up Dust…" if program is None else "Building…")
        self.progress.configure(mode="indeterminate")
        self.progress.start()
        with self._buf_lock:
            self._buf.clear()
        self._tok_count, self._t_start = 0, time.time()
        self._streaming = program is None
        self.after(80, self._flush_tokens)
        threading.Thread(target=self._worker, args=(req, program), daemon=True).start()

    def _flush_tokens(self):
        with self._buf_lock:
            chunk, self._buf = "".join(self._buf), []
        if chunk and self._streaming:
            self.code.insert("end", chunk)
            self.code.see("end")
            el = max(time.time() - self._t_start, 0.1)
            self.say("Dust is writing code…  %d tokens  ·  %.1f tok/s" % (self._tok_count, self._tok_count / el))
        if self.busy:
            self.after(80, self._flush_tokens)

    # ------------------------------------------------------------------ worker thread
    def _worker(self, req, program):
        app, cfg = self.app, self.app.cfg
        post = app.post
        job_dir = None
        try:
            job_dir = library.new_job_dir(cfg["output_dir"], req["title"])
            stats = None
            if program is None:
                post(self.viewer.set_busy, "Dust is writing Sand3D code…")
                post(self.say, "Contacting LM Studio (model %s)…" % req["model"])
                lm = cfg["lmstudio"]
                client = lmstudio.LMStudioClient(lm["base_url"], lm["api_key"], lm["request_timeout"])

                def on_token(t):
                    with self._buf_lock:
                        self._buf.append(t)
                    self._tok_count += 1

                images_data = None
                if req.get("mode") == "image":
                    post(self.say, "Preparing %d image(s) (white background, size multiple of 32) …" % len(req["image_paths"]))
                    processed, saved = [], []
                    for i, pth in enumerate(req["image_paths"], 1):
                        im = imageprep.fit(pth)
                        name = "input_%d.png" % i
                        im.save(job_dir / name)
                        processed.append(im)
                        saved.append(name)
                        post(self.log_line, "image %d: %s -> %dx%d" % (i, Path(pth).name, im.width, im.height))
                    req["images"] = saved
                    images_data = [imageprep.to_data_url(im) for im in processed]
                    kind = client.model_types().get(req["model"])
                    if kind == "llm":
                        post(self.log_line, "WARNING: LM Studio lists '%s' as a text-only model. If the request "
                                            "fails, add the mmproj file next to the GGUF (see README)." % req["model"])
                text, stats = client.generate(req["model"], req["header"], req["text"], lm["prompt_mode"],
                                              cfg["generation"]["temperature"], cfg["generation"]["max_tokens"],
                                              on_token, self.cancel, images=images_data)
                if self.cancel.is_set():
                    post(self._finish_fail, "Stopped.", "", job_dir)
                    return
                program = prompts.clean_program(text)
                post(self._set_program, program)
                post(self.log_line, "LLM: %d tokens in %.1fs (%.1f tok/s), finish=%s" % (
                    stats["tokens"], stats["seconds"], stats["tok_per_s"], stats["finish"]))
                if stats["finish"] == "length":
                    post(self.log_line, "WARNING: the model hit the max-token limit - the program may be cut off. "
                                        "Raise 'Max tokens' in Settings and LM Studio's context length.")
                if not program.strip():
                    post(self._finish_fail, "The model returned an empty program.",
                         "Check that the loaded LM Studio model really is a Dust model.", job_dir)
                    return
            try:
                ast.parse(program)
            except SyntaxError as exc:
                post(self._finish_fail, "The generated code has a syntax error (line %s): %s" % (exc.lineno, exc.msg),
                     "You can fix it in the Program tab and press 'Build this program', or generate again.", job_dir)
                (job_dir / "program.py").write_text(program, encoding="utf-8")
                return

            if app.env.runtime_ok is False and not app.env.runtime_interpreter:
                (job_dir / "program.py").write_text(program, encoding="utf-8")
                post(self._finish_fail, "Code is ready, but the 3D runtime is not installed.",
                     "Open Settings → Python & 3D runtime → Install, then press 'Build this program'.", job_dir, "warn")
                return

            post(self.say, "Building the 3D model on your CPU…")
            post(self.viewer.set_busy, "Running the program…")

            def on_event(ev):
                post(self._on_event, ev)

            result = runtime.execute(cfg, app.env.python, program, job_dir, "model", on_event, self.cancel)
            post(self._finish_ok, job_dir, req, program, result, stats)
        except lmstudio.LMStudioError as exc:
            post(self._finish_fail, "LM Studio problem", str(exc), job_dir)
        except runtime.RuntimeFailure as exc:
            if program and job_dir is not None:
                try:
                    (job_dir / "program.py").write_text(program, encoding="utf-8")
                except Exception:
                    pass
            post(self._finish_fail, str(exc), exc.detail, job_dir)
        except Exception as exc:  # noqa
            import traceback
            post(self._finish_fail, "Unexpected error: %s" % exc, traceback.format_exc(), job_dir)

    # ------------------------------------------------------------------ UI callbacks (main thread)
    def _set_program(self, program):
        self._streaming = False
        with self._buf_lock:
            self._buf.clear()
        self.code.delete("1.0", "end")
        self.code.insert("1.0", program)
        self.highlight()

    def _on_event(self, ev):
        k = ev.get("event")
        if k == "progress":
            self.say(ev.get("message", ""))
            if ev.get("stage") == "render":
                self.progress.stop()
                self.progress.configure(mode="determinate")
                self.progress.set(ev["current"] / max(ev["total"], 1))
                self.viewer.set_busy("Rendering preview %d/%d…" % (ev["current"], ev["total"]))
        elif k == "log":
            self.log_line(ev.get("message", ""))

    def _finish_ok(self, job_dir, req, program, result, stats):
        files = {k: Path(v).name for k, v in result["files"].items()}
        frames = [Path(p).name for p in result.get("frames", [])]
        meta = dict(req)
        meta.pop("image_paths", None)
        meta.update({"created": time.strftime("%Y-%m-%d %H:%M:%S"), "files": files, "frames": frames,
                     "dims": result["dims"], "vertices": result["vertices"], "faces": result["faces"],
                     "engine": result.get("engine"), "llm": stats})
        library.save_meta(job_dir, meta)
        self.app.cfg.save()
        self.current_dir, self.current_meta = job_dir, meta
        self._show_result(job_dir, meta)
        self.set_busy(False)
        self.progress.set(1)
        self.say("Done - saved to %s" % job_dir, "ok")
        self.app.toast("3D model ready ✓", "ok")
        self.app.library_changed()

    def _show_result(self, job_dir, meta):
        frames = [str(job_dir / f) for f in meta.get("frames", [])]
        if frames:
            self.viewer.load(frames)
        else:
            self.viewer.clear("Model exported - preview unavailable")
        d = meta.get("dims", [0, 0, 0])
        self.info.configure(text="%.0f × %.0f × %.0f mm  ·  %s verts  ·  %s faces" % (
            d[0], d[1], d[2], f"{meta.get('vertices', 0):,}", f"{meta.get('faces', 0):,}"))
        for fmt, b in self.exp_btns.items():
            b.configure(state="normal" if fmt in meta.get("files", {}) else "disabled")
        self.folder_btn.configure(state="normal")

    def _finish_fail(self, title, detail="", job_dir=None, kind="bad"):
        self.set_busy(False)
        self.progress.set(0)
        self.viewer.clear("Something went wrong - see the Log tab" if kind == "bad" else "Code ready")
        self.say(title, kind)
        if detail:
            self.log_line(detail)
            self.tabs.set("Log")
        if kind == "bad":
            self.app.toast(title[:60], "bad")

    # ------------------------------------------------------------------ misc actions
    def highlight(self):
        tb = self.code
        text = tb.get("1.0", "end")
        for t in ("kw", "str", "cm", "num", "fn"):
            tb.tag_remove(t, "1.0", "end")
        if len(text) > 60000:
            return
        rules = (("cm", r"#[^\n]*"), ("str", r"\"[^\"\n]*\"|'[^'\n]*'"), ("kw", KEYWORDS),
                 ("fn", r"\bs3d\.\w+|\bsand3d\.\w+"), ("num", r"(?<![\w.])-?\d+(?:\.\d+)?"))
        for tag, rx in rules:
            for m in re.finditer(rx, text):
                tb.tag_add(tag, "1.0+%dc" % m.start(), "1.0+%dc" % m.end())

    def copy_code(self):
        self.clipboard_clear()
        self.clipboard_append(self.code.get("1.0", "end"))
        self.app.toast("Program copied", "ok", 1800)

    def export(self, fmt):
        if not self.current_dir or not self.current_meta:
            return
        name = self.current_meta.get("files", {}).get(fmt)
        if not name:
            return
        src = self.current_dir / name
        stem = prompts.slugify(self.current_meta.get("title", "model"))
        dst = filedialog.asksaveasfilename(defaultextension="." + fmt, initialfile="%s.%s" % (stem, fmt),
                                           filetypes=[(fmt.upper(), "*." + fmt)])
        if dst:
            shutil.copyfile(src, dst)
            mtl = src.with_suffix(".mtl")
            if fmt == "obj" and mtl.exists():
                shutil.copyfile(mtl, Path(dst).with_suffix(".mtl"))
            self.app.toast("Saved %s" % Path(dst).name, "ok")

    def open_folder(self):
        if self.current_dir:
            open_path(self.current_dir)

    def load_entry(self, meta):
        d = Path(meta["_dir"])
        self.current_dir, self.current_meta = d, meta
        if meta.get("mode") == "image":
            self.mode_btn.set("Image")
            self._input_mode_changed("Image")
            if meta.get("image_type") in IMAGE_TYPES:
                self.img_type.set(meta["image_type"])
                self._prev_img_key = None
                self._img_type_changed(meta["image_type"])
            self.slots.set_paths([d / n for n in meta.get("images", []) if (d / n).exists()])
            self.img_name.delete(0, "end")
            self.img_name.insert(0, meta.get("title", ""))
        else:
            self.mode_btn.set("Text")
            self._input_mode_changed("Text")
            self.what.delete(0, "end")
            self.what.insert(0, meta.get("what", ""))
            self.look.delete("1.0", "end")
            self.look.insert("1.0", meta.get("look", ""))
        self.form.set("Flat (CAD solid)" if meta.get("form") == "flat" else "Parts (objects)")
        pf = d / "program.py"
        self._set_program(pf.read_text(encoding="utf-8") if pf.exists() else "")
        self._show_result(d, meta)
        self.say("Loaded from library.", None)


def open_path(p):
    try:
        if os.name == "nt":
            os.startfile(str(p))  # noqa
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(p)])
        else:
            subprocess.Popen(["xdg-open", str(p)])
    except Exception:
        pass
