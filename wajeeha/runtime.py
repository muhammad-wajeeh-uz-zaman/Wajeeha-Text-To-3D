"""Runs a generated Sand3D program in the external Python and streams progress events."""
import json
import subprocess
import threading
import time

from . import pythonenv

TAG = "@@WJ@@ "
NOISE = ("Draco is not available", "MeshOptimizer is not available")


class RuntimeFailure(Exception):
    def __init__(self, message, detail=""):
        super().__init__(message)
        self.detail = detail


def _run_once(python, program_path, outdir, stem, engine, cfg, on_event, cancel):
    pv = cfg["preview"]
    cmd = [python, str(pythonenv.runner_copy()), "--program", str(program_path), "--outdir", str(outdir),
           "--stem", stem, "--formats", ",".join(cfg["export_formats"]), "--engine", engine,
           "--frames", str(int(pv["frames"])), "--size", str(int(pv["size"])),
           "--samples", str(int(pv["samples"])), "--elevation", str(float(pv["elevation"]))]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", creationflags=pythonenv.NOWIN, stdin=subprocess.DEVNULL,
                            env=pythonenv.clean_env())
    timed_out = threading.Event()
    finished = threading.Event()
    deadline = time.time() + float(cfg["exec_timeout"])

    def watchdog():
        while not finished.is_set():
            if (cancel is not None and cancel.is_set()) or time.time() > deadline:
                if time.time() > deadline:
                    timed_out.set()
                try:
                    proc.kill()
                except Exception:
                    pass
                return
            time.sleep(0.2)

    threading.Thread(target=watchdog, daemon=True).start()
    result, error, tail = None, None, []
    try:
        for line in proc.stdout:
            line = line.rstrip()
            if line.startswith(TAG):
                try:
                    ev = json.loads(line[len(TAG):])
                except ValueError:
                    continue
                if ev.get("event") == "done":
                    result = ev
                elif ev.get("event") == "error":
                    error = ev
                on_event(ev)
            elif line and not any(n in line for n in NOISE):
                tail.append(line)
                tail[:] = tail[-25:]
    finally:
        rc = proc.wait()
        finished.set()
    return rc, result, error, "\n".join(tail), timed_out.is_set()


def execute(cfg, base, program, job_dir, stem, on_event, cancel=None):
    """Build the model + export + preview frames. Returns the runner's 'done' event dict."""
    python = pythonenv.runtime_interpreter(cfg, base)
    if not python:
        raise RuntimeFailure("The 3D runtime is not installed yet.",
                             "Open Settings -> Python & 3D runtime and press 'Install / repair 3D runtime'.")
    program_path = job_dir / "program.py"
    program_path.write_text(program, encoding="utf-8")

    engine = cfg["preview"]["engine"]
    first = {"auto": "workbench"}.get(engine, engine)
    rc, result, error, tail, timed_out = _run_once(python, program_path, job_dir, stem, first, cfg, on_event, cancel)

    # Workbench needs an OpenGL context; if the process died without reporting, retry on pure-CPU Cycles.
    if result is None and error is None and engine == "auto" and not timed_out \
            and not (cancel is not None and cancel.is_set()):
        on_event({"event": "log", "message": "Fast preview unavailable on this machine - retrying with CPU renderer."})
        rc, result, error, tail, timed_out = _run_once(python, program_path, job_dir, stem, "cycles", cfg,
                                                       on_event, cancel)
    if cancel is not None and cancel.is_set():
        raise RuntimeFailure("Cancelled.")
    if timed_out:
        raise RuntimeFailure("Building the model took longer than %ds and was stopped." % cfg["exec_timeout"],
                             "Raise 'Build timeout' in Settings, or simplify the prompt.")
    if error:
        raise RuntimeFailure(error.get("message", "Build failed."), error.get("traceback", tail))
    if result is None:
        raise RuntimeFailure("The 3D runtime exited unexpectedly (code %s)." % rc, tail)
    return result
