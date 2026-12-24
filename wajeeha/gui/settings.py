import threading
from tkinter import filedialog

import customtkinter as ctk

from .. import config as C
from .. import lmstudio, pythonenv
from . import theme as T
from .studio import open_path
from .widgets import Card, ghost_button, heading, muted, primary_button

ENGINES = {"Auto - fast, falls back to CPU renderer": "auto", "Workbench - fastest": "workbench",
           "Cycles (CPU) - nicer lighting": "cycles", "No preview": "none"}


def _num(text, default, cast=float, lo=None, hi=None):
    try:
        v = cast(float(str(text).strip()))
    except (ValueError, TypeError):
        return default
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return v


class SettingsPage(ctk.CTkScrollableFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self._row = 0
        self.install_thread = None
        self.install_cancel = threading.Event()
        self._cand_map = {}
        self._build()
        self.load_from_cfg()

    # ---------------------------------------------------------------- building blocks
    def _section(self, title, subtitle=""):
        card = Card(self)
        card.grid(row=self._row, column=0, sticky="ew", pady=(0, 14), padx=(0, 6))
        self._row += 1
        card.grid_columnconfigure(1, weight=1)
        heading(card, title, 15).grid(row=0, column=0, columnspan=4, sticky="w", padx=18, pady=(14, 0))
        if subtitle:
            muted(card, subtitle, 12, wraplength=760).grid(row=1, column=0, columnspan=4, sticky="w", padx=18, pady=(0, 8))
        card._r = 2
        return card

    def _field(self, card, label, widget_factory, hint=None):
        r = card._r
        muted(card, label, 12).grid(row=r, column=0, sticky="w", padx=(18, 12), pady=5)
        w = widget_factory(card)
        w.grid(row=r, column=1, columnspan=3, sticky="ew", padx=(0, 18), pady=5)
        card._r += 1
        if hint:
            muted(card, hint, 11, wraplength=700).grid(row=card._r, column=1, columnspan=3, sticky="w",
                                                      padx=(0, 18), pady=(0, 4))
            card._r += 1
        return w

    def _entry(self, **kw):
        return lambda p: ctk.CTkEntry(p, height=32, font=T.font(12), fg_color=T.PANEL2, border_color=T.BORDER, **kw)

    # ---------------------------------------------------------------- UI
    def _build(self):
        # ---- LM Studio
        c = self._section("LM Studio connection",
                          "Wajeeha talks to LM Studio's local server (OpenAI-compatible). In LM Studio: load the Dust GGUF "
                          "(Q4_K_M recommended) → Developer tab → Start Server.")
        self.url = self._field(c, "Server URL", self._entry())
        self.key = self._field(c, "API key (optional)", self._entry(show="•"),
                               "LM Studio ignores the key unless you enabled authentication.")
        self.mode = self._field(c, "Prompt mode", lambda p: ctk.CTkSegmentedButton(
            p, values=["chat", "raw"], height=30, selected_color=T.VIOLET, unselected_color=T.PANEL2,
            fg_color=T.PANEL2), "chat = LM Studio applies the model's own template (default).  raw = sends the exact "
                                "ChatML text from the model card to /v1/completions - use it if outputs look wrong.")
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.grid(row=c._r, column=0, columnspan=4, sticky="ew", padx=18, pady=(4, 14))
        c._r += 1
        ghost_button(row, "Test connection", self.test_lm, width=130).pack(side="left")
        ghost_button(row, "Refresh model list", self.test_lm, width=140).pack(side="left", padx=8)
        self.lm_status = ctk.CTkLabel(row, text="", font=T.font(12), text_color=T.MUTED, justify="left", anchor="w")
        self.lm_status.pack(side="left", padx=8)

        # ---- Models
        c = self._section("Dust models",
                          "Choose which size is active and type/pick the exact model name as LM Studio lists it. "
                          "Switch between 2B / 4B / 9B any time - also from the Studio page.")
        self.active_var = ctk.StringVar(value=self.app.cfg["active_size"])
        self.model_boxes = {}
        notes = {"2B": "fastest · ~1.6 GB Q4_K_M", "4B": "balanced", "9B": "best quality · slowest on CPU"}
        for size in C.SIZES:
            r = c._r
            ctk.CTkRadioButton(c, text="Dust " + size, variable=self.active_var, value=size,
                               font=T.font(13, "bold"), fg_color=T.VIOLET, width=100,
                               command=self._active_changed).grid(row=r, column=0, sticky="w", padx=18, pady=6)
            cb = ctk.CTkComboBox(c, values=[""], height=32, font=T.font(12), fg_color=T.PANEL2, border_color=T.BORDER)
            cb.grid(row=r, column=1, columnspan=2, sticky="ew", padx=(0, 10), pady=6)
            muted(c, notes[size], 11).grid(row=r, column=3, sticky="w", padx=(0, 18))
            self.model_boxes[size] = cb
            c._r += 1
        muted(c, "Image input needs a vision-enabled model: keep mmproj-Q8_0.gguf (or -f16) in the SAME folder as the model's "
                 ".gguf so LM Studio shows the eye badge. Tip: leave LM Studio's “Just-in-Time model loading” on and Wajeeha will auto-load whichever model "
                 "you select here.", 11, wraplength=760).grid(row=c._r, column=0, columnspan=4, sticky="w", padx=18,
                                                              pady=(2, 14))
        c._r += 1

        # ---- Generation
        c = self._section("Generation")
        self.temp = self._field(c, "Temperature", self._entry(width=90), "0 = greedy (what the model card benchmarks use).")
        self.maxtok = self._field(c, "Max tokens", self._entry(width=90),
                                  "Longer objects need longer programs. Make sure LM Studio's context length is ≥ this + prompt.")
        self.s3dver = self._field(c, "Header “version”", self._entry(width=90),
                                  "Keep 1.x.x unless the model card changes (it is sent literally in the JSON header).")
        self.timeout = self._field(c, "LM Studio timeout (s)", self._entry(width=90),
                                   "CPU generation is slow - give it room.")

        # ---- Python
        c = self._section("Python & 3D runtime",
                          "The finished .exe still needs a real Python 3.13 to run the generated Sand3D programs "
                          "(Blender's bpy). Wajeeha looks for Python in your PATH environment variable, the py launcher "
                          "and the usual install folders. If it isn't there, point to it manually.")
        self.py_status = ctk.CTkLabel(c, text="Checking…", font=T.font(12), text_color=T.MUTED, anchor="w",
                                      justify="left", wraplength=760)
        self.py_status.grid(row=c._r, column=0, columnspan=4, sticky="w", padx=18, pady=(0, 6))
        c._r += 1
        self.py_menu = self._field(c, "Detected Pythons", lambda p: ctk.CTkOptionMenu(
            p, values=["(scanning…)"], height=32, font=T.font(11), fg_color=T.PANEL2, button_color=T.BORDER,
            text_color=T.TEXT, command=self._py_chosen, dynamic_resizing=False))
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.grid(row=c._r, column=0, columnspan=4, sticky="ew", padx=18, pady=5)
        row.grid_columnconfigure(1, weight=1)
        c._r += 1
        muted(row, "Custom Python path", 12).grid(row=0, column=0, sticky="w", padx=(0, 12))
        self.custom = ctk.CTkEntry(row, height=32, font=T.font(12), fg_color=T.PANEL2, border_color=T.BORDER,
                                   placeholder_text=r"C:\Users\you\AppData\Local\Programs\Python\Python313\python.exe")
        self.custom.grid(row=0, column=1, sticky="ew")
        ghost_button(row, "Browse…", self._browse_python, width=80).grid(row=0, column=2, padx=6)
        ghost_button(row, "Apply & rescan", self.rescan_python, width=110).grid(row=0, column=3)
        self.use_venv = ctk.CTkSwitch(c, text="Keep bpy + Sand3D in a private environment (recommended)",
                                      font=T.font(12), progress_color=T.VIOLET)
        self.use_venv.grid(row=c._r, column=0, columnspan=4, sticky="w", padx=18, pady=6)
        c._r += 1
        self.rt_status = ctk.CTkLabel(c, text="", font=T.font(12), text_color=T.MUTED, anchor="w", justify="left",
                                      wraplength=760)
        self.rt_status.grid(row=c._r, column=0, columnspan=4, sticky="w", padx=18, pady=(4, 4))
        c._r += 1
        row = ctk.CTkFrame(c, fg_color="transparent")
        row.grid(row=c._r, column=0, columnspan=4, sticky="ew", padx=18, pady=(0, 6))
        c._r += 1
        self.install_btn = primary_button(row, "Install / repair 3D runtime", self.install_runtime, width=220, height=36)
        self.install_btn.pack(side="left")
        ghost_button(row, "Check runtime", self.check_runtime, width=120).pack(side="left", padx=8)
        ghost_button(row, "Python download page", lambda: open_path("https://www.python.org/downloads/"),
                     width=160).pack(side="left")
        self.install_prog = ctk.CTkProgressBar(c, height=5, mode="indeterminate", progress_color=T.ACCENT)
        self.install_prog.grid(row=c._r, column=0, columnspan=4, sticky="ew", padx=18, pady=(4, 0))
        self.install_prog.set(0)
        c._r += 1
        self.install_log = ctk.CTkTextbox(c, height=150, font=T.mono(11), fg_color=("#f6f2e8", "#110f1a"))
        self.install_log.grid(row=c._r, column=0, columnspan=4, sticky="ew", padx=18, pady=(6, 14))
        c._r += 1

        # ---- Preview & export
        c = self._section("Preview & export", "Previews are rendered on the CPU: a set of turntable frames you can drag to rotate.")
        self.engine = self._field(c, "Preview engine", lambda p: ctk.CTkOptionMenu(
            p, values=list(ENGINES), height=32, font=T.font(12), fg_color=T.PANEL2, button_color=T.BORDER,
            text_color=T.TEXT, dynamic_resizing=False))
        self.frames = self._field(c, "Turntable frames", self._entry(width=90))
        self.psize = self._field(c, "Preview size (px)", self._entry(width=90))
        self.samples = self._field(c, "Cycles samples", self._entry(width=90), "Only used by the Cycles renderer.")
        self.exec_to = self._field(c, "Build timeout (s)", self._entry(width=90))
        fm = self._field(c, "Also export", lambda p: ctk.CTkFrame(p, fg_color="transparent"))
        self.fmt_vars = {}
        ctk.CTkCheckBox(fm, text="GLB (always)", state="disabled", width=110, font=T.font(12)).pack(side="left", padx=(0, 10))
        for f in ("obj", "stl", "ply"):
            v = ctk.BooleanVar()
            ctk.CTkCheckBox(fm, text=f.upper(), variable=v, width=70, font=T.font(12),
                            fg_color=T.VIOLET).pack(side="left", padx=(0, 10))
            self.fmt_vars[f] = v

        # ---- Output & appearance
        c = self._section("Output & appearance")
        self.out = self._field(c, "Save models in", self._entry())
        ghost_button(c, "Browse…", self._browse_out, width=80).grid(row=c._r - 1, column=4, padx=(0, 18))
        self.appear = self._field(c, "Theme", lambda p: ctk.CTkSegmentedButton(
            p, values=["Dark", "Light", "System"], command=self._theme, selected_color=T.VIOLET,
            unselected_color=T.PANEL2, fg_color=T.PANEL2))

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=self._row, column=0, sticky="e", pady=(0, 24), padx=(0, 6))
        primary_button(row, "Save settings", self.save, width=170, height=40).pack(side="right")

    # ---------------------------------------------------------------- config <-> widgets
    def load_from_cfg(self):
        cfg = self.app.cfg

        def put(entry, value):
            entry.delete(0, "end")
            entry.insert(0, str(value))

        put(self.url, cfg["lmstudio"]["base_url"])
        put(self.key, cfg["lmstudio"]["api_key"])
        self.mode.set(cfg["lmstudio"]["prompt_mode"])
        for s, cb in self.model_boxes.items():
            cb.set(cfg["models"].get(s, ""))
        self.active_var.set(cfg["active_size"])
        put(self.temp, cfg["generation"]["temperature"])
        put(self.maxtok, cfg["generation"]["max_tokens"])
        put(self.s3dver, cfg["generation"]["sand3d_version"])
        put(self.timeout, cfg["lmstudio"]["request_timeout"])
        put(self.custom, cfg["python"]["custom_path"]) if cfg["python"]["custom_path"] else None
        (self.use_venv.select if cfg["python"]["use_venv"] else self.use_venv.deselect)()
        pv = cfg["preview"]
        inv = {v: k for k, v in ENGINES.items()}
        self.engine.set(inv.get(pv["engine"], list(ENGINES)[0]))
        put(self.frames, pv["frames"])
        put(self.psize, pv["size"])
        put(self.samples, pv["samples"])
        put(self.exec_to, cfg["exec_timeout"])
        for f, v in self.fmt_vars.items():
            v.set(f in cfg["export_formats"])
        put(self.out, cfg["output_dir"])
        self.appear.set(cfg["appearance"].capitalize())

    def collect(self):
        cfg = self.app.cfg
        cfg["lmstudio"]["base_url"] = self.url.get().strip() or C.DEFAULTS["lmstudio"]["base_url"]
        cfg["lmstudio"]["api_key"] = self.key.get().strip()
        cfg["lmstudio"]["prompt_mode"] = self.mode.get()
        cfg["lmstudio"]["request_timeout"] = _num(self.timeout.get(), 600, int, 10, 36000)
        for s, cb in self.model_boxes.items():
            cfg["models"][s] = cb.get().strip()
        cfg["active_size"] = self.active_var.get()
        cfg["generation"]["temperature"] = _num(self.temp.get(), 0.0, float, 0.0, 2.0)
        cfg["generation"]["max_tokens"] = _num(self.maxtok.get(), 15000, int, 256, 200000)
        cfg["generation"]["sand3d_version"] = self.s3dver.get().strip() or "1.x.x"
        cfg["python"]["custom_path"] = self.custom.get().strip()
        cfg["python"]["use_venv"] = bool(self.use_venv.get())
        pv = cfg["preview"]
        pv["engine"] = ENGINES.get(self.engine.get(), "auto")
        pv["frames"] = _num(self.frames.get(), 12, int, 4, 72)
        pv["size"] = _num(self.psize.get(), 480, int, 128, 1600)
        pv["samples"] = _num(self.samples.get(), 24, int, 1, 512)
        cfg["exec_timeout"] = _num(self.exec_to.get(), 300, int, 20, 7200)
        cfg["export_formats"] = ["glb"] + [f for f, v in self.fmt_vars.items() if v.get()]
        cfg["output_dir"] = self.out.get().strip() or cfg["output_dir"]
        cfg["appearance"] = self.appear.get().lower()

    def save(self, quiet=False):
        self.collect()
        self.app.cfg.save()
        self.app.settings_saved()
        if not quiet:
            self.app.toast("Settings saved", "ok", 1800)

    # ---------------------------------------------------------------- handlers
    def _active_changed(self):
        self.app.cfg["active_size"] = self.active_var.get()
        self.app.settings_saved()

    def _theme(self, v):
        ctk.set_appearance_mode(v.lower())
        self.app.after(150, self.app.theme_changed)

    def _browse_out(self):
        d = filedialog.askdirectory(initialdir=self.out.get() or None)
        if d:
            self.out.delete(0, "end")
            self.out.insert(0, d)

    def _browse_python(self):
        f = filedialog.askopenfilename(title="Select python.exe (Python 3.13)",
                                       filetypes=[("Python", "python*.exe python3* python"), ("All files", "*")])
        if f:
            self.custom.delete(0, "end")
            self.custom.insert(0, f)
            self.rescan_python()

    def _py_chosen(self, label):
        path = self._cand_map.get(label)
        if path:
            self.app.cfg["python"]["interpreter"] = path
            self.app.cfg["python"]["custom_path"] = ""
            self.custom.delete(0, "end")
            self.rescan_python()

    # ---- LM Studio
    def test_lm(self):
        self.collect()
        self.lm_status.configure(text="Contacting LM Studio…", text_color=T.MUTED)
        lm = self.app.cfg["lmstudio"]

        def work():
            ok, msg, models = lmstudio.LMStudioClient(lm["base_url"], lm["api_key"]).ping()
            self.app.post(self._lm_result, ok, msg, models)

        threading.Thread(target=work, daemon=True).start()

    def _lm_result(self, ok, msg, models):
        self.lm_status.configure(text=("✓ " if ok else "✗ ") + msg.split("\n")[0],
                                 text_color=T.OK if ok else T.BAD)
        self.app.env.lm_ok, self.app.env.lm_msg, self.app.env.models = ok, msg, models
        self.set_models(models)
        self.app.update_pills()

    def set_models(self, models):
        for size, cb in self.model_boxes.items():
            cur = cb.get()
            cb.configure(values=models or [""])
            if models and (not cur or cur not in models):
                guess = next((m for m in models if size.lower() in m.lower() and "dust" in m.lower()), None) \
                    or next((m for m in models if size.lower() in m.lower()), None)
                if guess and (not cur or cur == C.DEFAULTS["models"][size]):
                    cb.set(guess)

    # ---- Python
    def rescan_python(self):
        self.collect()
        self.app.cfg.save()
        self.py_status.configure(text="Scanning for Python…", text_color=T.MUTED)
        self.app.scan_environment(python_only=True)

    def show_python(self):
        env = self.app.env
        labels = [c.label for c in env.candidates] or ["(no Python found)"]
        self._cand_map = {c.label: c.path for c in env.candidates}
        self.py_menu.configure(values=labels)
        if env.python:
            lab = next((c.label for c in env.candidates if c.path == env.python.path), env.python.label)
            if lab not in labels:
                self.py_menu.configure(values=labels + [lab])
                self._cand_map[lab] = env.python.path
            self.py_menu.set(lab)
            if env.python.ok:
                self.py_status.configure(text="✓ Using Python %s  (%s)" % (env.python.vstr, env.python.path), text_color=T.OK)
            else:
                self.py_status.configure(
                    text="⚠ Found Python %s at %s, but bpy needs Python %d.%d. Install Python 3.13 (64-bit) from "
                         "python.org, or set a custom path above." % (env.python.vstr, env.python.path, *C.REQUIRED_PYTHON),
                    text_color=T.WARN)
        else:
            self.py_menu.set(labels[0])
            self.py_status.configure(
                text="✗ No Python found in PATH or standard folders. Install Python 3.13 (tick “Add python.exe to PATH”) "
                     "or enter the full path to python.exe above.", text_color=T.BAD)
        self.show_runtime()

    def show_runtime(self):
        env = self.app.env
        if env.runtime_ok:
            i = env.runtime_info
            self.rt_status.configure(text="✓ 3D runtime ready - bpy %s · Sand3D %s · Python %s" % (
                i.get("bpy"), i.get("sand3d"), i.get("python")), text_color=T.OK)
        else:
            self.rt_status.configure(text="✗ 3D runtime not ready: %s" % (env.runtime_msg or "not installed"),
                                     text_color=T.BAD)

    def check_runtime(self):
        self.rt_status.configure(text="Checking…", text_color=T.MUTED)
        self.app.scan_environment(runtime_only=True)

    def install_runtime(self):
        if self.install_thread and self.install_thread.is_alive():
            self.install_cancel.set()
            return
        self.collect()
        self.app.cfg.save()
        base = self.app.env.python
        self.install_cancel.clear()
        self.install_log.delete("1.0", "end")
        self.install_btn.configure(text="Cancel installation", fg_color=T.BAD, hover_color="#ff8a96", text_color="white")
        self.install_prog.start()

        def log(line):
            self.app.post(self._log, line)

        def work():
            try:
                ok = pythonenv.install_runtime(self.app.cfg, base, log, self.install_cancel)
            except Exception as exc:  # noqa
                log("Installer crashed: %s" % exc)
                ok = False
            self.app.post(self._install_done, ok)

        self.install_thread = threading.Thread(target=work, daemon=True)
        self.install_thread.start()

    def _log(self, line):
        self.install_log.insert("end", line + "\n")
        self.install_log.see("end")

    def _install_done(self, ok):
        self.install_prog.stop()
        self.install_prog.set(1 if ok else 0)
        self.install_btn.configure(text="Install / repair 3D runtime", fg_color=T.ACCENT, hover_color=T.ACCENT_HOVER,
                                   text_color=T.ON_ACCENT)
        self.app.toast("3D runtime installed ✓" if ok else "Installation did not finish - see the log",
                       "ok" if ok else "bad")
        self.app.scan_environment(runtime_only=True)
