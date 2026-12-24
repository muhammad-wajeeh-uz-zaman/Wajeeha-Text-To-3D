import copy
import json
from pathlib import Path

from .paths import data_dir, default_output_dir

# Pinned to exactly what the Dust model card documents (Python 3.13 runtime).
BPY_SPEC = "bpy==5.2.5"
SAND3D_ZIP = "sand3d @ https://github.com/Sandflow-ai/sand3d/archive/refs/tags/v1.7.0.zip"
SAND3D_GIT = "sand3d @ git+https://github.com/Sandflow-ai/sand3d@v1.7.0"
REQUIRED_PYTHON = (3, 13)

SIZES = ["2B", "4B", "9B"]

DEFAULTS = {
    "lmstudio": {
        "base_url": "http://localhost:1234/v1",
        "api_key": "lm-studio",
        "prompt_mode": "chat",          # "chat" (/chat/completions) or "raw" (/completions, exact ChatML)
        "request_timeout": 600,
    },
    "active_size": "2B",
    # The identifier LM Studio shows for each loaded/downloaded model (pick from the dropdown in Settings).
    "models": {
        "2B": "dust-research-v1-2b",
        "4B": "dust-research-v1-4b",
        "9B": "dust-research-v1-9b",
    },
    "generation": {
        "temperature": 0.0,             # the model card benchmarks use greedy decoding
        "max_tokens": 15000,
        "sand3d_version": "1.x.x",      # literal value from the model card header
    },
    "python": {
        "custom_path": "",
        "interpreter": "",
        "use_venv": True,
        "venv_dir": "",
    },
    "preview": {
        "engine": "auto",               # auto | workbench | cycles | none
        "frames": 12,
        "size": 480,
        "samples": 24,
        "elevation": 22,
    },
    "export_formats": ["glb", "obj", "stl"],
    "exec_timeout": 300,
    "output_dir": "",
    "appearance": "dark",
    "last_form": "parts",
}


def _merge(base, over):
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


class Config(dict):
    path = None

    @classmethod
    def load(cls):
        cfg = cls(copy.deepcopy(DEFAULTS))
        cfg.path = Path(data_dir()) / "config.json"
        if cfg.path.exists():
            try:
                _merge(cfg, json.loads(cfg.path.read_text(encoding="utf-8")))
            except Exception:
                pass
        if not cfg["output_dir"]:
            cfg["output_dir"] = str(default_output_dir())
        return cfg

    def save(self):
        try:
            self.path.write_text(json.dumps(self, indent=2), encoding="utf-8")
        except Exception:
            pass

    @property
    def active_model(self) -> str:
        return self["models"].get(self["active_size"], "")
