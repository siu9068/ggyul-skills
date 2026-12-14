"""Render a local fixture on p1 in the current ego-browser task space."""
import json
import os
from pathlib import Path
import subprocess
import tempfile


def dom(url, *, capture=False):
    space = int(os.environ["ATLAS_SPACE"])
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "dom.html"
        callback = Path(__file__).with_name("capture.js").read_text() if capture else "() => null"
        script = f"""
const task = await taskSpace({space}), page = task.page("p1");
await page.goto({json.dumps(url)});
await page.waitForLoadState();
const html = await page.evaluate(() => document.documentElement.outerHTML);
const result = JSON.stringify([html, await page.evaluate({callback})]);
await (await import("node:fs/promises")).writeFile({json.dumps(str(dest))}, result);
"""
        subprocess.run(["ego-browser", "nodejs"], input=script, text=True, check=True, timeout=60)
        markup, metrics = json.loads(dest.read_text(encoding="utf-8"))
        return (markup, metrics) if capture else markup


def compare(markdown, page):
    """Compare an already confirmed source with results observed through the live UI."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from markdown_data import parse
    from review import SEAL

    marker, _, body = markdown.read_text(encoding="utf-8").partition("\n\n")
    if not marker.startswith(SEAL):
        raise ValueError("expected confirmed Markdown")
    data = parse(body)[0]
    html, ui = dom(page.resolve().as_uri(), capture=True)
    if 'data-atlas="ok"' not in html or not ui["views"] or ui["missingPaths"] or ui["overflow"]:
        raise ValueError(f"render failed, missing paths {ui['missingPaths']}, overflow {ui['overflow']}")
    tables = [t for c in data["data"].get("clusters", []) for t in c["tables"]]
    expected = {
        "routes": [a["method"] + " " + a["path"] for a in data["api"].get("items", [])],
        "tables": [t["name"] for t in tables],
        "columns": [[t["name"] + "." + c["name"], c.get("type", ""), c.get("pk", False), c.get("fk", "")]
                    for t in tables for c in t["columns"]],
        "screens": [(s["server"] + " " if s.get("server") else "") +
                    ("$ " if data["screens"].get("frame") == "terminal" else "") + (s.get("path") or s["label"])
                    for s in data["screens"].get("items", [])],
        "steps": sum(len(f["steps"]) for f in data["flows"].get("items", [])),
        "quiz": len(data["quiz"].get("items", [])),
    }
    for key, value in expected.items():
        if isinstance(value, list):
            if sorted(value) != sorted(ui[key]):
                raise ValueError(f"{key} differ from source")
        elif value != ui[key]:
            raise ValueError(f"{key}: expected {value}, rendered {ui[key]}")
    for section in ("process", "states", "data"):
        if ui["views"].get(section, 0) != len(data[section].get("clusters" if section == "data" else "items", [])):
            raise ValueError(f"{section}: some tabs were not rendered")
    print({key: len(value) if isinstance(value, list) else value for key, value in ui.items() if key != "text"})


if __name__ == "__main__":
    import sys
    compare(*map(Path, sys.argv[1:]))
