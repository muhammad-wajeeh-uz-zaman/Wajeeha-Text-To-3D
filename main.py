"""Wajeeha Text-to-3D  -  entry point."""
import os
import sys
import traceback


def _crash_log(text):
    try:
        from wajeeha.paths import data_dir
        with open(os.path.join(str(data_dir()), "crash.log"), "a", encoding="utf-8") as fh:
            fh.write(text + "\n")
    except Exception:
        pass


def _fatal(message):
    _crash_log(message)
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, "Wajeeha Text-to-3D", 0x10)
    except Exception:
        sys.stderr.write(message + "\n")


def main():
    # A windowed .exe has no console: make sure print()/tracebacks never crash the app.
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    try:
        import tkinter  # noqa: F401
    except ImportError:
        _fatal("Wajeeha needs Python's tkinter, but this Python was installed without it.\n\n"
               "Fix: Windows Settings > Apps > Python 3.13 > Modify > Modify, tick "
               "'tcl/tk and IDLE', then run install.bat and build.bat again.")
        return 1
    try:
        from wajeeha.gui.app import WajeehaApp
        WajeehaApp().mainloop()
    except Exception:
        _crash_log(traceback.format_exc())
        raise


if __name__ == "__main__":
    sys.exit(main())
