#!/usr/bin/env python3
"""Mechanical grader for an onboarding HTML: python3 grade.py PAGE.html keys/<fixture>.json [--text OUT.txt]

Keyword hits measure presence only. Check the endpoint inventory separately against the fixture.
Writes grading.json one directory above the page (skill-creator viewer format) and prints the summary.
--text also dumps what a reader can reach (rendered DOM plus embedded data) for the comprehension test.
"""
import html as htmlmod, json, os, re, sys
from pathlib import Path
from browser import dom as rendered_dom
from collections import Counter
from html.parser import HTMLParser


def text_of(dom):
    dom = re.sub(r"<style[\s\S]*?</style>", " ", dom)
    dom = re.sub(r"<script[\s\S]*?</script>", " ", dom)
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", dom)))


class ReadingBlocks(HTMLParser):
    """Measure each section as selected, including summaries but excluding folded content."""
    blocks = {"p", "li", "td", "summary"}

    def __init__(self):
        super().__init__()
        self.closed = []
        self.hidden = 0
        self.stack = []
        self.lengths = []

    def handle_starttag(self, tag, attrs):
        if tag == "details":
            self.closed.append("open" not in dict(attrs))
            self.hidden += self.closed[-1]
        elif tag == "summary" and self.closed:
            self.hidden -= self.closed[-1]
        if tag in self.blocks and not self.hidden:
            self.stack.append([])

    def handle_data(self, data):
        if self.stack and not self.hidden:
            self.stack[-1].append(data)

    def handle_endtag(self, tag):
        if tag in self.blocks and not self.hidden and self.stack:
            self.lengths.append(len(" ".join("".join(self.stack.pop()).split())))
        if tag == "summary" and self.closed:
            self.hidden += self.closed[-1]
        elif tag == "details" and self.closed:
            self.hidden -= self.closed.pop()


def block_lengths(body):
    reader = ReadingBlocks()
    reader.feed(body)
    reader.close()
    return reader.lengths


def endpoint_errors(dom, expected):
    data = re.search(r'<script[^>]*\bid="atlas-data"[^>]*>(.*?)</script>', dom, re.S)
    if data:
        # Other sections (including the survey itself) cannot fill holes in the API list.
        rows = json.loads(data[1]).get("api", {}).get("items", [])
        actual = Counter(f"{r.get('method')} {r.get('path')}" for r in rows)
        wanted = Counter(expected)
        return [f"missing {route}" for route in wanted - actual] + [f"extra {route}" for route in actual - wanted]
    # A baseline page has no structured Atlas rows. Look for whole method/path pairs.
    text = text_of(re.sub(r"<wbr\s*/?>", "", dom))
    return [f"missing {route}" for route in expected if not re.search(r"(?<!\S)" + re.escape(route) + r"(?!\S)", text)]


def main():
    page, keyfile = sys.argv[1], sys.argv[2]
    key = json.load(open(keyfile, encoding="utf-8"))
    src = open(page, encoding="utf-8").read()
    dom, ui = rendered_dom(Path(page).resolve().as_uri(), capture=True)
    text = ui["text"]
    if "--text" in sys.argv:
        open(sys.argv[sys.argv.index("--text") + 1], "w", encoding="utf-8").write(text)
    out = []
    def check(name, ok, evidence): out.append({"text": name, "passed": bool(ok), "evidence": evidence})

    local = [u for u in re.findall(r'(?:src|href)="([^"#]+)"', src) if not re.match(r"(https?:)?//|data:|mailto:|#", u) and re.search(r"\.(js|css|png|jpg|svg|json)$", u)]
    check("One self-contained HTML file with no local file dependencies", not local, f"local refs: {local[:5]}")
    check("Atlas render completed", 'data-atlas="ok"' in dom and 'class="fatal"' not in dom, f"dom {len(dom)} chars")
    total = hit = 0
    for group, pats in key["must"].items():
        missing = [p for p in pats if not re.search(p, text, re.I if group in ("rules", "commands") else 0)]
        total += len(pats); hit += len(pats) - len(missing)
        check(f"Keyword coverage: {len(pats)} {group} patterns", not missing, f"missing: {missing}" if missing else "all present")
    if key.get("endpoints"):
        mismatches = endpoint_errors(dom, key["endpoints"])
        if 'id="atlas-data"' in dom and Counter(ui["routes"]) != Counter(key["endpoints"]):
            mismatches.append("rendered API rows differ")
        check("Fixture endpoint methods and full paths", not mismatches, ", ".join(mismatches) or "all present")
    check("No inferred claims in published data", not re.search(r'"inferred"\s*:\s*true', dom), "check semantic accuracy separately")
    svgs = ui["diagrams"]
    check("All diagram paths drawn", not ui["missingPaths"], str(ui["missingPaths"]))
    check("No page overflow", not ui["overflow"], str(ui["overflow"]))
    check("At least 4 drawn diagrams in the rendered page", svgs >= 4, f"{svgs} diagrams")
    body = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", dom)
    inter = len(re.findall(r"<button|<details|<input", body))
    check("Interactive: 10+ controls", inter >= 10, f"{inter}")
    motion = len(re.findall(r"@keyframes|animateMotion|<animate|requestAnimationFrame|transition:", src))
    check("Motion: animation or transitions present", motion >= 2, f"{motion}")
    emph = len(re.findall(r"<mark|class=\"[^\"]*(callout|key|highlight|important|핵심)", body))
    check("Emphasis: must-knows are visually marked (5+)", emph >= 5, f"{emph} marked elements")
    check("Self-check quiz present", re.search(r"퀴즈|quiz|이해도", text, re.I) and ui["quiz"] > 0, "")
    paras = block_lengths(body)
    walls = [n for n in paras if n > 320]
    check("Low density: no text block over 320 chars", not walls, f"{len(walls)} long blocks, longest {max(paras or [0])}")
    cites = set(re.findall(r"[\w./\[\]-]+\.[a-zA-Z]+:\d+(?:-\d+)?", text_of(body)))
    check("Evidence: 10+ distinct line references cited", len(cites) >= 10, f"{len(cites)} references")

    loose = re.findall(r"[\w./\[\]-]+\.(?:tsx?|py|ya?ml|toml|json):\d+", text_of(re.sub(r"<details[\s\S]*?</details>", " ", body)))
    check("Folded evidence: line-level code citations sit in collapsed blocks, not in the reading text", len(loose) <= 3, f"{len(loose)} outside <details>: {loose[:3]}")
    hidden = len(re.findall(r"<(?:section|div|article)\b[^>]*(?:\shidden(?:=\"\")?[\s>]|display:\s*none)", body))
    check("One topic per screen: 5+ sections hidden until chosen from the nav", hidden >= 5, f"{hidden} hidden blocks")
    dec = ui["decisions"]
    check("Flowcharts with decision branches drawn (3+ decision shapes)", dec >= 3, f"{dec} decision shapes")
    seqs = len(re.findall(r'class="seq"', body))
    check("Data flows: 1 to 6 sequence diagrams on one screen, readable without clicking", 1 <= seqs <= 6, f"{seqs} sequence diagrams")
    http = re.findall(r'class="arr[^"]*"[^>]*><span>\d+\. ((?:GET|POST|PUT|PATCH|DELETE)\b[^<]*)', body)
    check("Sequence arrows named in plain words, not HTTP calls", not http, f"{len(http)} HTTP labels: {http[:3]}")
    reading = text_of(re.sub(r"<details[\s\S]*?</details>|<pre[\s\S]*?</pre>|<code[\s\S]*?</code>", " ", body))
    asides = len(re.findall(r"[(（][^()（）]{2,}[)）]", reading))
    check("Few parenthetical asides in the reading text (under 15)", asides < 15, f"{asides} asides")

    ok = sum(o["passed"] for o in out)
    res = {"expectations": out, "summary": {"passed": ok, "failed": len(out) - ok, "total": len(out), "pass_rate": round(ok / len(out), 3), "keyword_coverage": f"{hit}/{total}"}}
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(page)), "..", "grading.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out: print(("PASS " if o["passed"] else "FAIL ") + o["text"] + ("  [" + o["evidence"] + "]" if o["evidence"] else ""))
    print(f"\n{res['summary']['passed']}/{res['summary']['total']} checks, keyword coverage {hit}/{total}")


if __name__ == "__main__":
    main()
