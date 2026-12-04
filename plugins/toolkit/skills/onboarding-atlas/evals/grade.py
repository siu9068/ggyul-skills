#!/usr/bin/env python3
"""Mechanical grader for an onboarding HTML: python3 grade.py PAGE.html keys/<fixture>.json [--text OUT.txt]

Works on any HTML, with or without the skill, so with-skill and baseline runs are scored the same way.
Writes grading.json next to the page (skill-creator viewer format) and prints the summary.
--text also dumps what a reader can reach (rendered DOM plus embedded data) for the comprehension test.
"""
import html as htmlmod, json, os, re, subprocess, sys, tempfile

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def render(path):
    with tempfile.TemporaryDirectory() as prof:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={prof}",
                            "--virtual-time-budget=5000", "--enable-logging=stderr", "--dump-dom", "file://" + os.path.abspath(path)],
                           capture_output=True, text=True, timeout=90)
    return r.stdout, r.stderr


def text_of(dom):
    dom = re.sub(r"<style[\s\S]*?</style>", " ", dom)
    dom = re.sub(r"<script(?![^>]*application/json)[\s\S]*?</script>", " ", dom)  # keep embedded data, drop code
    return re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", dom)))


def main():
    page, keyfile = sys.argv[1], sys.argv[2]
    key = json.load(open(keyfile, encoding="utf-8"))
    src = open(page, encoding="utf-8").read()
    dom, err = render(page)
    text = text_of(dom)
    if "--text" in sys.argv:
        open(sys.argv[sys.argv.index("--text") + 1], "w", encoding="utf-8").write(text)
    out = []
    def check(name, ok, evidence): out.append({"text": name, "passed": bool(ok), "evidence": evidence})

    local = [u for u in re.findall(r'(?:src|href)="([^"#]+)"', src) if not re.match(r"(https?:)?//|data:|mailto:|#", u) and re.search(r"\.(js|css|png|jpg|svg|json)$", u)]
    check("One self-contained HTML file with no local file dependencies", not local, f"local refs: {local[:5]}")
    errs = [l for l in err.splitlines() if "Uncaught" in l or "SyntaxError" in l]
    check("Page renders in Chrome with no uncaught JS errors", len(dom) > 2000 and not errs, f"dom {len(dom)} chars, errors: {errs[:2]}")

    total = hit = 0
    for group, pats in key["must"].items():
        missing = [p for p in pats if not re.search(p, text, re.I if group in ("rules", "commands") else 0)]
        total += len(pats); hit += len(pats) - len(missing)
        check(f"Nothing dropped: all {len(pats)} {group} from the code appear", not missing, f"missing: {missing}" if missing else "all present")
    guesses = len(re.findall(r"추정|추측|inferred|guess", text, re.I))
    check("Guesses are labelled as guesses (3+ markers)", guesses >= 3, f"{guesses} markers")
    svgs = dom.count("<svg")
    check("At least 4 drawn diagrams in the rendered page", svgs >= 4, f"{svgs} svg elements")
    inter = len(re.findall(r"<button|onclick=|addEventListener\(|<details|<input", dom + src))
    check("Interactive: 10+ controls or handlers", inter >= 10, f"{inter}")
    motion = len(re.findall(r"@keyframes|animateMotion|<animate|requestAnimationFrame|transition:", src))
    check("Motion: animation or transitions present", motion >= 2, f"{motion}")
    emph = len(re.findall(r"<mark|class=\"[^\"]*(callout|key|highlight|important|핵심)", dom))
    check("Emphasis: must-knows are visually marked (5+)", emph >= 5, f"{emph} marked elements")
    check("Self-check quiz present", re.search(r"퀴즈|quiz|이해도", text, re.I) and re.search(r"choice|answer|정답|보기", dom, re.I), "")
    paras = [len(htmlmod.unescape(re.sub(r"<[^>]+>", "", p))) for p in re.findall(r"<(?:p|li|td)\b[^>]*>([\s\S]*?)</(?:p|li|td)>", re.sub(r"<script[\s\S]*?</script>", "", dom))]
    walls = [n for n in paras if n > 320]
    check("Low density: no text block over 320 chars", not walls, f"{len(walls)} long blocks, longest {max(paras or [0])}")
    cites = len(set(re.findall(r"[\w./\[\]-]+\.(?:tsx?|py|ya?ml|toml|json)(?::\d+)?", text)))
    check("Evidence: 10+ distinct code paths cited", cites >= 10, f"{cites} distinct paths")

    body = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", dom)
    loose = re.findall(r"[\w./\[\]-]+\.(?:tsx?|py|ya?ml|toml|json):\d+", text_of(re.sub(r"<details[\s\S]*?</details>", " ", body)))
    check("Folded evidence: line-level code citations sit in collapsed blocks, not in the reading text", len(loose) <= 3, f"{len(loose)} outside <details>: {loose[:3]}")
    hidden = len(re.findall(r"<(?:section|div|article)\b[^>]*(?:\shidden(?:=\"\")?[\s>]|display:\s*none)", body))
    check("One topic per screen: 5+ sections hidden until chosen from the nav", hidden >= 5, f"{hidden} hidden blocks")
    dec = len(re.findall(r"class=\"[^\"]*\b(?:decision|diamond|rhombus)\b", body)) + body.count("<polygon") + len(re.findall(r'"kind":\s*"decision"', src))  # tabbed charts render one at a time
    check("Flowcharts with decision branches drawn (3+ decision shapes)", dec >= 3, f"{dec} decision shapes")
    seqs = len(re.findall(r'class="seq"', body))
    check("Data flows: 3 to 6 sequence diagrams on one screen, readable without clicking", 3 <= seqs <= 6, f"{seqs} sequence diagrams")
    http = re.findall(r'class="arr[^"]*"[^>]*><span>\d+\. ((?:GET|POST|PUT|PATCH|DELETE)\b[^<]*)', body)
    check("Sequence arrows named in plain words, not HTTP calls", not http, f"{len(http)} HTTP labels: {http[:3]}")
    reading = text_of(re.sub(r"<details[\s\S]*?</details>|<pre[\s\S]*?</pre>|<code[\s\S]*?</code>", " ", body))
    asides = len(re.findall(r"[(（][^()（）]{2,}[)）]", reading))
    check("Few parenthetical asides in the reading text (under 15)", asides < 15, f"{asides} asides")

    ok = sum(o["passed"] for o in out)
    res = {"expectations": out, "summary": {"passed": ok, "failed": len(out) - ok, "total": len(out), "pass_rate": round(ok / len(out), 3), "facts": f"{hit}/{total}"}}
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(page)), "..", "grading.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out: print(("PASS " if o["passed"] else "FAIL ") + o["text"] + ("  [" + o["evidence"] + "]" if o["evidence"] else ""))
    print(f"\n{res['summary']['passed']}/{res['summary']['total']} checks, facts {hit}/{total}")


if __name__ == "__main__":
    main()
