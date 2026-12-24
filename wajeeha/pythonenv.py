"""Finds a usable external Python (needed because bpy + Sand3D run in real Python 3.13),
and creates / checks the private virtual-env that holds them."""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import config as C
from .paths import data_dir, resource_path

NOWIN = 0x08000000 if os.name == "nt" else 0   # CREATE_NO_WINDOW
PROBE = "import sys,json,struct;print(json.dumps({'v':list(sys.version_info[:3]),'exe':sys.executable,'bits':struct.calcsize('P')*8}))"


def clean_env():
    """Environment for child interpreters (PyInstaller leaves variables that break them)."""
    env = dict(os.environ)
    for k in list(env):
        if k in ("PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP") or k.startswith("_MEI") or k.startswith("_PYI"):
            env.pop(k, None)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    return env


@dataclass
class PyInfo:
    path: str
    version: tuple
    source: str
    bits: int = 64

    @property
    def ok(self):
        return tuple(self.version[:2]) == C.REQUIRED_PYTHON and self.bits == 64

    @property
    def vstr(self):
        return ".".join(map(str, self.version))

    @property
    def label(self):
        return "%s %s  -  %s  (%s)" % ("OK" if self.ok else "!!", self.vstr, self.path, self.source)


def probe(path: str, source="") -> "PyInfo | None":
    try:
        p = subprocess.run([path, "-c", PROBE], capture_output=True, text=True, timeout=25,
                           creationflags=NOWIN, stdin=subprocess.DEVNULL, env=clean_env())
        if p.returncode != 0:
            return None
        d = json.loads(p.stdout.strip().splitlines()[-1])
        return PyInfo(d["exe"] or path, tuple(d["v"]), source, d.get("bits", 64))
    except Exception:
        return None


def _expand_custom(p: str) -> str:
    p = os.path.expandvars(os.path.expanduser((p or "").strip().strip('"')))
    if p and os.path.isdir(p):
        for rel in ("python.exe", "Scripts/python.exe", "bin/python3", "bin/python"):
            if os.path.isfile(os.path.join(p, rel)):
                return os.path.join(p, rel)
    return p


def find_candidates(custom: str = ""):
    """All Python interpreters we can find, in priority order."""
    found, seen = [], set()

    def add(path, source):
        if not path or not os.path.isfile(path):
            return
        key = os.path.normcase(os.path.realpath(path))
        if key in seen:
            return
        info = probe(path, source)
        seen.add(key)
        if info:
            found.append(info)

    if custom:
        add(_expand_custom(custom), "custom path")

    # 1) PATH environment variable
    names = (["python.exe", "python3.exe", "python3.13.exe"] if os.name == "nt"
             else ["python3.13", "python3", "python"])
    for d in os.environ.get("PATH", "").split(os.pathsep):
        d = d.strip().strip('"')
        for n in names:
            add(os.path.join(d, n), "PATH")
    for n in ("python", "python3"):
        add(shutil.which(n) or "", "PATH")

    # 2) Windows 'py' launcher
    if os.name == "nt" and shutil.which("py"):
        try:
            out = subprocess.run(["py", "-0p"], capture_output=True, text=True, timeout=15,
                                 creationflags=NOWIN, stdin=subprocess.DEVNULL).stdout
            for line in out.splitlines():
                m = re.search(r"[A-Za-z]:\\.*?\.exe", line)
                if m:
                    add(m.group(0), "py launcher")
        except Exception:
            pass

    # 3) Typical install folders
    if os.name == "nt":
        roots = [os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python"),
                 os.environ.get("ProgramFiles", r"C:\Program Files"),
                 os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "C:\\"]
        for r in roots:
            for d in sorted(glob.glob(os.path.join(r, "Python3*")), reverse=True):
                add(os.path.join(d, "python.exe"), "install folder")
    else:
        for p in ("/usr/bin/python3.13", "/usr/local/bin/python3.13", "/opt/homebrew/bin/python3.13"):
            add(p, "install folder")
    return found


def pick_best(cands, custom="", chosen=""):
    """custom path > explicit choice from the dropdown > first Python 3.13 > anything."""
    for want in (_expand_custom(custom), chosen):
        if want:
            for c in cands:
                if os.path.normcase(c.path) == os.path.normcase(want):
                    return c
            info = probe(want, "custom path")
            if info:
                return info
    for c in cands:
        if c.ok:
            return c
    return cands[0] if cands else None


# ---------------------------------------------------------------------------- venv + runtime
def venv_dir(cfg) -> Path:
    v = cfg["python"].get("venv_dir") or ""
    return Path(v) if v else data_dir() / "runtime" / "venv"


def venv_python(vdir: Path) -> Path:
    return vdir / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def runner_copy() -> Path:
    """Copy runner.py to a stable folder (the exe's temp folder disappears between runs)."""
    dst = data_dir() / "runtime" / "runner.py"
    dst.parent.mkdir(parents=True, exist_ok=True)
    src = resource_path("wajeeha/runner.py")
    try:
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
    except Exception:
        shutil.copyfile(src, dst)
    return dst


def runtime_interpreter(cfg, base: "PyInfo | None") -> "str | None":
    """Interpreter that will execute generated programs."""
    if cfg["python"]["use_venv"]:
        vp = venv_python(venv_dir(cfg))
        return str(vp) if vp.exists() else None
    return base.path if base else None


def check_runtime(python_path: str):
    """-> dict(python, bpy, sand3d, error) or {'error': ...}"""
    try:
        p = subprocess.run([python_path, str(runner_copy()), "--check"], capture_output=True, text=True,
                           timeout=120, creationflags=NOWIN, stdin=subprocess.DEVNULL, env=clean_env())
        for line in p.stdout.splitlines():
            if line.startswith("@@WJ@@ "):
                d = json.loads(line[7:])
                if d.get("event") == "check":
                    return d
        return {"error": (p.stderr or p.stdout or "no output").strip()[-300:]}
    except Exception as exc:
        return {"error": str(exc)}


def _stream(cmd, log, cancel=None, cwd=None):
    log("$ " + " ".join(cmd))
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                         errors="replace", creationflags=NOWIN, stdin=subprocess.DEVNULL, env=clean_env(), cwd=cwd)
    for line in p.stdout:
        line = line.rstrip()
        if line:
            log(line)
        if cancel is not None and cancel.is_set():
            p.kill()
            return 130
    return p.wait()


def install_runtime(cfg, base: PyInfo, log, cancel=None) -> bool:
    """Create the venv (optional) and pip-install bpy + sand3d. Returns True on success."""
    if not base:
        log("No Python interpreter selected.")
        return False
    if not base.ok:
        log("WARNING: Python %s found, but the model card requires Python %d.%d (bpy %s has no wheel "
            "for other versions). Install Python 3.13 from python.org and rescan."
            % (base.vstr, *C.REQUIRED_PYTHON, C.BPY_SPEC))
        return False

    if cfg["python"]["use_venv"]:
        vd = venv_dir(cfg)
        vp = venv_python(vd)
        if not vp.exists():
            vd.parent.mkdir(parents=True, exist_ok=True)
            log("Creating private environment at %s" % vd)
            if _stream([base.path, "-m", "venv", str(vd)], log, cancel) != 0:
                log("Could not create the virtual environment.")
                return False
        py = str(vp)
    else:
        py = base.path

    pip = [py, "-m", "pip"]
    _stream(pip + ["install", "--upgrade", "pip", "--progress-bar", "off"], log, cancel)
    log("Installing %s (large download, ~300-400 MB) and Sand3D ..." % C.BPY_SPEC)
    rc = _stream(pip + ["install", "--progress-bar", "off", C.BPY_SPEC, C.SAND3D_ZIP], log, cancel)
    if rc != 0 and shutil.which("git") and not (cancel and cancel.is_set()):
        log("Retrying Sand3D through git ...")
        rc = _stream(pip + ["install", "--progress-bar", "off", C.BPY_SPEC, C.SAND3D_GIT], log, cancel)
    if rc != 0:
        log("Installation failed (exit code %s)." % rc)
        return False
    info = check_runtime(py)
    log("Runtime check: %s" % json.dumps(info))
    return bool(info.get("bpy") and info.get("sand3d"))
