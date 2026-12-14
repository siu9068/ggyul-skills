"""Assemble the standalone atlas from fixed, local templates and placed data."""
from html import escape
import json
from pathlib import Path
import re

SHELL = Path(__file__).resolve().parents[1] / "assets" / "atlas.html"
PARTS = SHELL.parent / "templates"
# All components share the shell's main() scope. Navigation runs after the renderers.
SCRIPTS = (
    "runtime", "wires", "overview", "system", "permissions", "screens", "flowchart",
    "states", "sequence", "erd", "api", "code", "quiz", "extra", "navigation",
)


def render(d):
    """Inline local resources once. A placeholder in source text stays literal."""
    meta = d["meta"]
    slots = {
        "LANG": escape(meta.get("lang", "ko")),
        "TITLE": escape(f"{meta['project']} | onboarding"),
        "CSS": (PARTS / "atlas.css").read_text(encoding="utf-8"),
        "JS": "\n".join((PARTS / f"{name}.js").read_text(encoding="utf-8") for name in SCRIPTS),
        "DATA": json.dumps(d, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c"),
    }
    shell = SHELL.read_text(encoding="utf-8")
    pattern = re.compile(r"__ATLAS_([A-Z]+)__")
    if sorted(pattern.findall(shell)) != sorted(slots):
        raise ValueError("missing, duplicated or unknown Atlas slot")
    return pattern.sub(lambda m: slots[m[1]], shell)
