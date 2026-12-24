import queue
import threading
import traceback
from dataclasses import dataclass, field

import customtkinter as ctk
from PIL import Image

from .. import APP_NAME, __version__, lmstudio, pythonenv
from ..config import Config
from ..paths import resource_path
from . import theme as T
from .library_page import LibraryPage
from .settings import SettingsPage
from .studio import StudioPage
from .widgets import StatusPill, Toast


@dataclass
class EnvState:
    python: object = None
    candidates: list = field(default_factory=list)
    runtime_ok: object = None          # None = unknown, True / False
    runtime_msg: str = ""
    runtime_info: dict = field(default_factory=dict)
    runtime_interpreter: object = None
    lm_ok: object = None
    lm_msg: str = ""
    models: list = field(default_factory=list)


class WajeehaApp(ctk.CTk):
    def __init__(self):
        self.cfg = Config.load()
        ctk.set_appearance_mode(self.cfg["appearance"])
        ctk.set_default_color_theme("dark-blue")
        super().__init__(fg_color=T.BG)
        self.title("%s  ·  powered by Sandflow Dust" % APP_NAME)
        self.geometry("1360x860")
        self.minsize(1140, 740)
        self.env = EnvState()
        self._q = queue.Queue()
        self._scan_lock = threading.Lock()
        self._library_dirty = True
        self._set_icon()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)
        self.pages = {"studio": StudioPage(self.content, self),
                      "library": LibraryPage(self.content, self),
                      "settings": SettingsPage(self.content, self)}
        self.toast_w = Toast(self)
        self.current = None
        self.go("studio")

        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(50, self._pump)
        self.after(300, self.scan_environment)

    # ------------------------------------------------------------------ plumbing
    def post(self, fn, *args):
        """Thread-safe: run fn(*args) on the Tk main thread."""
        self._q.put((fn, args))

    def _pump(self):
        try:
            while True:
                fn, args = self._q.get_nowait()
                try:
                    fn(*args)
                except Exception:
                    traceback.print_exc()
        except queue.Empty:
            pass
        self.after(40, self._pump)

    def toast(self, text, kind="info", ms=3800):
        self.toast_w.show(text, kind, ms)

    def _set_icon(self):
        import os
        if os.name != "nt":
            return
        ico = resource_path("assets/icon.ico")

        def apply():
            try:
                self.iconbitmap(str(ico))
            except Exception:
                pass
        self.after(250, apply)

    # ------------------------------------------------------------------ sidebar
    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=232, corner_radius=0, fg_color=T.SIDEBAR)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.grid_rowconfigure(5, weight=1)

        head = ctk.CTkFrame(sb, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(22, 18))
        try:
            logo = ctk.CTkImage(Image.open(resource_path("assets/logo.png")), size=(46, 46))
            ctk.CTkLabel(head, image=logo, text="").pack(side="left")
        except Exception:
            pass
        tb = ctk.CTkFrame(head, fg_color="transparent")
        tb.pack(side="left", padx=10)
        ctk.CTkLabel(tb, text="Wajeeha", font=T.font(22, "bold"), text_color=T.TEXT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(tb, text="TEXT → 3D", font=T.font(11, "bold"), text_color=T.ACCENT, anchor="w").pack(anchor="w")

        self.nav = {}
        for i, (key, label) in enumerate((("studio", "✦   Studio"), ("library", "▦   Library"), ("settings", "⚙   Settings"))):
            b = ctk.CTkButton(sb, text=label, anchor="w", height=42, corner_radius=12, font=T.font(14, "bold"),
                              fg_color="transparent", hover_color=T.PANEL2, text_color=T.TEXT,
                              command=lambda k=key: self.go(k))
            b.grid(row=1 + i, column=0, sticky="ew", padx=14, pady=2)
            self.nav[key] = b

        self.model_chip = ctk.CTkLabel(sb, text="", font=T.font(12, "bold"), text_color="white", fg_color=T.VIOLET,
                                       corner_radius=12, height=28)
        self.model_chip.grid(row=4, column=0, sticky="w", padx=18, pady=(16, 0))

        pills = ctk.CTkFrame(sb, fg_color="transparent")
        pills.grid(row=6, column=0, sticky="sew", padx=18, pady=(0, 8))
        self.pill_lm = StatusPill(pills, "LM Studio", lambda: self.scan_environment())
        self.pill_py = StatusPill(pills, "Python 3.13", lambda: self.go("settings"))
        self.pill_rt = StatusPill(pills, "3D runtime", lambda: self.go("settings"))
        for p in (self.pill_lm, self.pill_py, self.pill_rt):
            p.pack(anchor="w", pady=6)
        ctk.CTkLabel(sb, text="v%s · Dust weights: CC BY-NC 4.0\nfor non-commercial use" % __version__,
                     font=T.font(10), text_color=T.MUTED, justify="left", anchor="w").grid(
            row=7, column=0, sticky="w", padx=18, pady=(0, 16))
        self.refresh_header_model()

    def refresh_header_model(self):
        self.model_chip.configure(text="  Dust %s  " % self.cfg["active_size"])

    def go(self, name):
        if self.current == "settings" and name != "settings":
            self.pages["settings"].save(quiet=True)
        for k, p in self.pages.items():
            p.grid_forget()
        self.pages[name].grid(row=0, column=0, sticky="nsew")
        for k, b in self.nav.items():
            b.configure(fg_color=T.PANEL2 if k == name else "transparent")
        self.current = name
        if name == "library" and self._library_dirty:
            self.pages["library"].refresh()
            self._library_dirty = False

    def open_in_studio(self, meta):
        self.go("studio")
        self.pages["studio"].load_entry(meta)

    def library_changed(self):
        self._library_dirty = True
        if self.current == "library":
            self.pages["library"].refresh()
            self._library_dirty = False

    def settings_saved(self):
        self.pages["studio"].refresh_model_label()
        self.refresh_header_model()
        ctk.set_appearance_mode(self.cfg["appearance"])

    def theme_changed(self):
        self.pages["studio"].viewer.refresh_theme()

    # ------------------------------------------------------------------ environment checks
    def scan_environment(self, python_only=False, runtime_only=False):
        if not self._scan_lock.acquire(blocking=False):
            return
        if not (python_only or runtime_only):
            self.pill_lm.set("warn", "checking…")
        self.pill_py.set("warn", "checking…") if not runtime_only else None
        self.pill_rt.set("warn", "checking…")

        def work():
            try:
                env, cfg = self.env, self.cfg
                if not runtime_only:
                    env.candidates = pythonenv.find_candidates(cfg["python"]["custom_path"])
                    env.python = pythonenv.pick_best(env.candidates, cfg["python"]["custom_path"],
                                                     cfg["python"]["interpreter"])
                interp = pythonenv.runtime_interpreter(cfg, env.python)
                env.runtime_interpreter = interp
                if not interp:
                    env.runtime_ok = False
                    env.runtime_info = {}
                    env.runtime_msg = ("no usable Python found" if not env.python else
                                       "bpy / Sand3D are not installed yet")
                else:
                    info = pythonenv.check_runtime(interp)
                    env.runtime_info = info
                    env.runtime_ok = bool(info.get("bpy") and info.get("sand3d"))
                    env.runtime_msg = "" if env.runtime_ok else (info.get("error") or "bpy / Sand3D missing")
                if not (python_only or runtime_only):
                    lm = cfg["lmstudio"]
                    env.lm_ok, env.lm_msg, env.models = lmstudio.LMStudioClient(
                        lm["base_url"], lm["api_key"]).ping()
            except Exception:
                traceback.print_exc()
            finally:
                self._scan_lock.release()
                self.post(self._env_done)

        threading.Thread(target=work, daemon=True).start()

    def _env_done(self):
        self.update_pills()
        s = self.pages["settings"]
        s.show_python()
        if self.env.models:
            s.set_models(self.env.models)
        self.pages["studio"].update_env()

    def update_pills(self):
        e = self.env
        if e.lm_ok is None:
            self.pill_lm.set("warn", "checking…")
        elif e.lm_ok:
            self.pill_lm.set("ok", "%d model(s)" % len(e.models))
        else:
            self.pill_lm.set("bad", "offline - click to retry")
        if e.python is None:
            self.pill_py.set("bad", "not found")
        elif e.python.ok:
            self.pill_py.set("ok", e.python.vstr)
        else:
            self.pill_py.set("warn", "%s (need 3.13)" % e.python.vstr)
        if e.runtime_ok:
            self.pill_rt.set("ok", "bpy %s" % e.runtime_info.get("bpy"))
        else:
            self.pill_rt.set("bad", "not installed")

    def _close(self):
        try:
            self.pages["settings"].collect()
            self.cfg.save()
        except Exception:
            pass
        self.destroy()
