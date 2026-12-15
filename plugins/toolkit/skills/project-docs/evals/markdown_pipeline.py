"""44종 서식의 합성 데이터 통합 평가. 독립 검토 절차를 모의하며 내용 정확성은 평가하지 않는다.

ego-browser skill 확인 후 python3 -B evals/markdown_pipeline.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from design_capture import capture_row
from test_design_capture import png
import diagrams
import docs_state as ds
import md_data
import md_review
import pipeline


SURVEY = {"02": "주문 조회", "04": "주문 목록", "07": "orders", "08": "GET /orders", "23": "주문 집계"}
FIELDS = {
    "목표 ID": "GOAL-001", "지표 ID": "KPI-001", "근거 구분": "구현 기준", "우선순위": "높음", "흐름 구분": "정상",
    "메뉴 ID": "NAV-001", "메뉴": "주문 조회", "상위": "상점", "화면": "/orders",
    "기능 ID": "FN-001", "기능명": SURVEY["02"], "AC ID": "FN-001-AC01", "화면 ID": "SCR-001",
    "화면 이름": SURVEY["04"], "테이블 ID": "TBL-001", "테이블": SURVEY["07"], "API ID": "API-001",
    "메서드": "GET", "경로": "/orders", "작업 ID": "JOB-001", "작업": SURVEY["23"],
    "역할 ID": "ROLE-001", "업무 흐름 ID": "FLOW-001", "정책 ID": "POL-001", "오류 코드": "ERR-001",
    "환경 ID": "ENV-DEV", "컴포넌트 ID": "CMP-001", "번호": "1", "단계": "1", "단계 수": "1",
    "기대 결과": "목록 표시", "기대값": "설치 완료", "출처 ID": "FN-001", "조건": "로그인",
    "URS ID": "URS-001", "FRS ID": "FRS-001", "DS ID": "DS-001", "위험 ID": "RISK-001",
    "TC ID": "OQ-001", "시나리오 ID": "PQ-001", "PQ-001": "O", "IQ 점검 ID": "IQ-001", "OQ TC ID": "OQ-001",
    "PQ 시나리오 ID": "PQ-001", "변경 ID": "CHG-001", "재검증": "미수행", "결과": "",
    "판정": "미수행", "시험 단위": "OQ TC", "수": "1", "일자": "", "결론": "", "받은 값": "",
}
DIAGRAMS = {
    "flow": ["시작|주문 조회|로그인", "주문 조회|종료|완료"],
    "state": ["시작|접수|생성", "접수|완료|처리"],
    "architecture": ["웹|서버|HTTPS", "서버|DB|SQL"],
    "class": ["Order|id, userId|User|N:1", "User|id, name||"],
    "erd": ["orders|PK id, FK user_id|users|N:1", "users|PK id, name||"],
    "screen": ["SCR-001|조회|버튼|조회|"],
    "sequence": ["1|웹|서버|주문 조회|거절|요청|", "2|서버|웹|목록 반환||응답|성공"],
}


def fill(key, template, root):
    lines = template.splitlines()
    output, kind, check = [], "", 0
    for i, line in enumerate(lines):
        if key == "05" and line == "## 화면별 시안":
            line = "## SCR-001 주문 목록"
        output.append(line)
        if line.startswith("### "):
            kind = line.split("[")[-1].rstrip("]") if line.endswith("]") else ""
        if not line.startswith("|---") or (i + 1 < len(lines) and lines[i + 1].startswith("|")):
            continue  # 실행표는 seed가 계획에서 생성한다
        if kind:
            rows = ["상점|주문 조회|"] if key == "16" and kind == "flow" else DIAGRAMS[kind]
            output.extend("|" + row + "|" for row in rows)
            continue
        head = md_data.cells(lines[i - 1])
        row = [FIELDS.get(col, "표본") for col in head]
        if key == "07" and head[0] == "테이블 ID":
            output.append("| TBL-002 | users | 사용자 |")
        if key == "05" and "SHA256" in head:
            row = capture_row(root, "SCR-001", "기본", "회원", "디자인 원본", "sample.png")
        if key == "04" and head[0] == "번호":
            row[1] = "조회"
        if key == "04" and head[0] == "기능":
            row[0] = "FN-001"
        if key == "V06" and head[0] == "점검 ID":
            check += 1
            row[0] = f"IQ-{check:03}"
        if key == "V02" and head[0] == "URS ID" and "요구 내용" in head and "URS-001" in "\n".join(output):
            output[-2:] = ["- 해당 없음"]
            continue
        output.append("| " + " | ".join(row) + " |")
    return "\n".join(output) + "\n"


def evaluate(root):
    out = root / "docs/project-docs"
    for args in (["init", "-q"], ["-c", "user.name=eval", "-c", "user.email=eval@example.org",
                                  "commit", "--allow-empty", "-qm", "fixture"]):
        subprocess.run(["git", *args], cwd=root, check=True)
    args = ["--root", str(root), "--out", str(out)]
    (root / "sample.png").write_bytes(png())
    if ds.main(args + ["init", "--scope", "all"]):
        raise RuntimeError("합성 세트 초기화 실패")
    (out / "md").mkdir(exist_ok=True)
    (out / "md/inventory.md").write_text("".join(f"## {k}\n- {v}\n" + ("- users\n" if k == "07" else "")
                                                  for k, v in SURVEY.items()))
    for key in [*ds.KEYS, "needs"]:
        if key.startswith("V"):
            packet = out / "inputs" / key
            md_review.packet(root, out, key, packet)
            assert {p.name for p in packet.iterdir()} == {ds.page_id(k) + ".md" for k in md_review.DEPS[key]}
        pipeline.seed(root, out, key)
        path = md_review.source(out, key)
        path.write_text(fill(key, path.read_text(), root))
        pipeline.check_input(out, key, root)
        refs = [k + ":" + ds.page_name(k) for k in md_review.DEPS[key]] if key.startswith("V") else ["git:HEAD"]
        if key == "05":
            refs.append("sample.png:SCR-001")
        form = md_review.form(root, out, key).replace("- 근거:", "\n".join("- 근거: " + ref for ref in refs))
        proof = out / "fixture-review.md"
        proof.write_text(form.replace("- 대조:", "- 대조: 합성 입력 검토 모의").replace("- 판정:", "- 판정: 일치"))
        md_review.approve(root, out, key, proof)
    if pipeline.main(args + ["build", "--complete", "--prefix", "EVAL"]):
        raise RuntimeError("합성 세트 발행 실패")
    files = {p.name: p.read_text() for p in (out / "html").glob("*.html")}
    assert len(files) == 45 and "d00-문서-맵.html" in files and "index.html" in files
    links = 0
    for name, html in files.items():
        for href in re.findall(r'href="([^"]+)"', html):
            target, _, fragment = href.partition("#")
            assert (target or name) in files, (name, href)
            assert not fragment or f'id="{fragment}"' in files[target or name], (name, href)
            links += 1
    functions = files["d02-기능-정의서.html"]
    assert functions.index('href="#feature-FN-001">주문 조회</a>') < functions.index('id="feature-FN-001"')
    assert functions.index('>FN-001 주문 조회</h2>') < functions.index('id="FN-001-AC01"')
    for pid in ("d01", "d03", "d05", "d15", "v14"):
        page = next(html for name, html in files.items() if name.startswith(pid + "-"))
        assert page.index('id="pd-contents"') < page.index('id="artboard-'), pid
    for pid in ("d00", "d04", "d07", "d08", "d16", "d17", "d19", "d23", "v10"):
        page = next(html for name, html in files.items() if name.startswith(pid + "-"))
        assert 'id="pd-contents"' not in page, pid
    assert "<td>추적 완료</td><td>1</td>" in files["v12-추적표.html"]
    assert all('data-screen="SCR-001"' in files[f] for f in ("d04-스토리보드.html", "d05-UI-디자인-시안.html"))
    story = files["d04-스토리보드.html"]
    assert 'class="sb-wire"' in story and 'class="sb-notes"' in story and 'class="sb-cards"' in story
    assert story.count('data-desc="1"') == story.count('data-n="1"') == 1
    for key, name in (("01", "d01-서비스-기획서.html"), ("15", "d15-PRD.html")):
        html = files[name]
        assert not any(marker in html for marker in ("pd-lead", "pd-basis", "data-basis=")), name
        # ID의 링크와 앵커만 벗겨 원본의 열 순서와 근거 구분을 포함한 행을 대조한다.
        plain = re.sub(r"</?(?:a|span)\b[^>]*>", "", html)
        for board in md_data.parse(key, md_review.source(out, key).read_text()):
            for kind, item in board.parts:
                if kind == "table" and "근거 구분" in item.head:
                    header = "".join(f"<th>{col}</th>" for col in item.head)
                    rows = "".join("<tr><td>" + "</td><td>".join(row) + "</td></tr>" for row in item.data)
                    assert f"<thead><tr>{header}</tr></thead><tbody>{rows}</tbody>" in plain, (name, item.head)
    design = files["d05-UI-디자인-시안.html"]
    assert "<th>레이블</th>" not in story and "data:image/png;base64," in design
    assert "sample.png" not in design and "SHA256" not in design
    assert 'data-erd-overview="07"' in next(html for name, html in files.items() if name.startswith("d07-"))
    api = next(html for name, html in files.items() if name.startswith("d08-"))
    assert api.index('class="api-index"') < api.index('id="API-001"')
    assert 'href="#artboard-d08-02">API-001</a>' in api
    assert "전체 메뉴 트리" in next(html for name, html in files.items() if name.startswith("d16-"))
    svg = sum(html.count("<svg ") for html in files.values())
    for kind in set(DIAGRAMS) - {"screen"}:
        assert any(f'aria-label="{diagrams.NAMES[kind]} ' in html
                   for html in files.values()), kind
    for report, expected in (("v07", "설치 완료"), ("v09", "목록 표시"), ("v11", "목록 표시")):
        html = next(html for name, html in files.items() if name.startswith(report + "-"))
        assert f"<td>{expected}</td>" + "<td></td>" * 5 in html, report
    def plan():
        raw = subprocess.check_output([sys.executable, "-B", ds.__file__, *args, "plan", "--existing"], text=True)
        return json.JSONDecoder().raw_decode(raw)[0]

    assert not plan()["pass2"]
    review = out / "md/reviews/d01.md"
    original = review.read_text()
    proof.write_text(original.split("\n", 1)[1].replace("검토 모의", "검토 모의."))
    md_review.approve(root, out, "01", proof)
    assert original != review.read_text() and not md_review.check_many(root, out, ds.ORDER)
    assert not plan()["pass2"]
    review.write_text(original)
    history = root / ds.HISTORY
    history.parent.mkdir(exist_ok=True)
    history.write_text("변경 기록")
    assert set(plan()["why"]) == {"10", "25"}
    assert set(md_review.check_many(root, out, ["10", "25"])) == {"10", "25"}
    history.unlink()
    print(f"SYNTHETIC OK documents={len(files)-1} links={links} svg={svg} 실제 내용 평가 제외")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        evaluate(Path(tmp).resolve())
