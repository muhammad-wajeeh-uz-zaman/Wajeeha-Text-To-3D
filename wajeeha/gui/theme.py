import os
import customtkinter as ctk

# (light, dark) colour pairs - a "desert dusk" palette: indigo night, sand-gold accent, violet highlights.
BG = ("#f3efe6", "#12101b")
SIDEBAR = ("#e9e3d5", "#0d0b14")
PANEL = ("#fffdf8", "#1a1727")
PANEL2 = ("#efe9db", "#231f36")
BORDER = ("#d9d0bd", "#2e2a46")
TEXT = ("#211d2c", "#eceaf6")
MUTED = ("#6c6680", "#8e89a8")
ACCENT = ("#e79a35", "#f0a84a")
ACCENT_HOVER = ("#f2ac4e", "#ffc06c")
ON_ACCENT = "#1c1307"
VIOLET = "#8b6cff"
OK = "#4cd08a"
WARN = "#f0a84a"
BAD = "#ff6b7a"

FONT = "Segoe UI" if os.name == "nt" else "Helvetica"
MONO = "Consolas" if os.name == "nt" else "Courier"


def font(size=13, weight="normal"):
    return ctk.CTkFont(family=FONT, size=size, weight=weight)


def mono(size=12):
    return ctk.CTkFont(family=MONO, size=size)


def is_dark():
    return ctk.get_appearance_mode() == "Dark"
