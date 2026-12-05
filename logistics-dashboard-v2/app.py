import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
_PARTS = sorted(APP_DIR.glob("app_part_*.py"))
_ns = globals()
for _p in _PARTS:
    _src = _p.read_text(encoding="utf-8")
    exec(compile(_src, str(_p), "exec"), _ns)
