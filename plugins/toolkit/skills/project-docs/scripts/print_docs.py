"""검증된 로컬 HTML을 같은 브라우저에서 문서별로 인쇄한다."""
import json
from pathlib import Path
import subprocess


PRINT = r"""
const fs = await import("node:fs/promises");
const dir = __DIR__;
const task = await taskSpace("project-docs measure heights");
const page = (await task.pages())[0];
await page.goto("about:blank");
for (const name of await fs.readdir(dir + "/html")) {
  if (!name.endsWith(".html") || name === "index.html") continue;
  const html = await fs.readFile(dir + "/html/" + name, "utf8");
  await page.evaluate(async source => {
    document.open(); document.write(source); document.close();
    for (const meta of document.querySelectorAll(".pd-meta")) meta.open = true;
    await document.fonts.ready;
    await Promise.all([...document.images].map(image => image.decode()));
  }, html);
  const result = await page.cdp("Page.printToPDF", {
    scale: 0.92, printBackground: true, preferCSSPageSize: true, displayHeaderFooter: true,
    headerTemplate: "<span></span>",
    footerTemplate: '<div style="width:100%;text-align:center;color:#52697b;font:11px sans-serif"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'
  });
  await fs.writeFile(dir + "/pdf/" + name.slice(0,-5) + ".pdf", Buffer.from(result.data,"base64"));
}
"""


def export(work):
    work = Path(work)
    (work / "pdf").mkdir()
    result = subprocess.run(["ego-browser", "nodejs"], input=PRINT.replace("__DIR__", json.dumps(str(work))),
                            capture_output=True, text=True, timeout=1800)
    if result.returncode:
        raise ValueError("PDF 인쇄 실패 " + (result.stderr or result.stdout)[-350:])
    for page in (work / "html").glob("*.html"):
        if page.name == "index.html":
            continue
        with (work / "pdf" / page.with_suffix(".pdf").name).open("rb") as pdf:
            if pdf.read(5) != b"%PDF-":
                raise ValueError(f"{page.name} PDF 형식 오류")
