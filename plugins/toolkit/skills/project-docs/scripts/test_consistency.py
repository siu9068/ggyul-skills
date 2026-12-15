"""문서 간 일치 검사 회귀 테스트. python3 -B test_consistency.py"""
from pathlib import Path
from tempfile import TemporaryDirectory

import md_data
from check_consistency import problems, reading_hints
from md_render import rollups


def table(headers, *rows):
    head = "".join(f"<th>{c}</th>" for c in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


with TemporaryDirectory() as out:
    project = Path(out) / "project"
    project.mkdir()
    state = {"docs": {}}

    def write(key, *boards):
        files = []
        for i, board in enumerate(boards):
            file = f"{key}-{i}.dc.html"
            (project / file).write_text(board, encoding="utf-8")
            files.append({"file": file})
        state["docs"][key] = {"boards": files}

    def check(key=None):
        return "\n".join(problems(out, state, key))

    fn = '<h2 id="FN-001">예약</h2>'
    write("02", fn + fn)
    assert "FN-001" in check("02")
    write("02", fn, fn)
    assert "FN-001" in check()
    write("02", fn + '<svg><marker id="arr"/></svg>', '<a href="#artboard-a">FN-001</a><svg><marker id="arr"/></svg>')
    assert not check()

    write("V08", '<tr id="OQ-001"><td>OQ-001</td><td>거절</td></tr>')
    write("V09", '<tr><td><a href="#artboard-a">OQ-001</a></td><td>허용</td></tr>')
    assert "OQ-001" in check("V09") and not check("V08")
    write("V08", '<h3 id="OQ-001">예약</h3>' + table(["TC ID", "기대 결과"], ["OQ-001", "중복<br>거절"]))
    write("V09", table(["TC ID", "기대 결과"], ["OQ-002", "중복 거절"]))
    assert "OQ-001" in check() and "OQ-002" in check()
    write("V09", table(["TC ID", "기대 결과", "실제 결과"], ["OQ-001", "중복 거절", ""]))
    assert not check()
    write("V06", '<h3 id="IQ-001">환경</h3>')
    assert "IQ-001" in check("V06")
    write("V06", '<h3 id="IQ-001">환경</h3>' + table(["점검 ID", "기대값"], ["IQ-001", "A"]))
    write("V07", table(["점검 ID", "기대값"], ["IQ-001", "B"]))
    assert "IQ-001" in check("V07")
    write("V07", table(["점검 ID", "기대값"], ["IQ-001", "A"]))

    steps = '<h2 id="PQ-001">예약</h2>' + table(["단계", "기대 결과"], ["1", "예약 완료"])
    write("V10", table(["시나리오 ID", "단계 수"], ["PQ-001", 2]), steps)
    assert "PQ-001" in check("V10")
    write("V10", table(["시나리오 ID", "단계 수"], ["PQ-001", 1]), steps)
    write("V11", table(["시나리오 ID", "단계", "기대 결과"], ["PQ-001", 2, "예약 완료"]))
    assert "PQ-001" in check("V11")
    write("V11", table(["시나리오 ID", "단계", "기대 결과"], ["PQ-001", 1, "예약 완료"]))
    assert not check()

    write("V02", '<h2 id="URS-001">예약</h2><h2 id="URS-002">취소</h2>')
    def summary(total, done, gaps):
        return table(["항목", "수"], ["전체 URS", total], ["추적 완료", done], ["끊긴 추적", gaps])
    columns = ["URS ID", "FRS ID", "DS ID", "위험 ID", "위험 등급", "IQ 점검 ID", "OQ TC ID", "PQ 시나리오 ID", "결과"]
    trace = table(columns, ["URS-001", "FRS-001", "", "", "", "", "OQ-001", "", ""],
                  ["URS-002", "기록 없음", "", "", "", "", "", "", ""])
    write("V12", summary(2, 1, 1), trace.replace("<th>IQ 점검 ID</th>", ""))
    assert "IQ 점검 ID" in check("V12")
    write("V12", summary(2, 1, 1), trace.replace("OQ-001</td>", "OQ-001</td><td></td>"))
    assert "열 수" in check("V12")
    write("V12", summary(10, 9, 4))
    assert "전체 URS" in check("V12")
    write("V12", summary(3, 1, 2), trace)
    assert "전체 URS" in check("V12")
    write("V12", summary(2, 2, 0), trace)
    assert "추적 완료" in check("V12")
    write("V12", summary(2, 1, 1), trace.replace("URS-002", "URS-999"))
    assert "URS-999" in check()
    write("V12", summary(2, 1, 1), trace)
    assert not check(), check()
    write("V04", '<h2 id="FRS-001">예약</h2>')
    for original, fake in (("FRS-001", "FRS-999"), ("OQ-001", "OQ-999")):
        write("V12", summary(2, 1, 1), trace.replace(original, fake))
        assert fake in check("V12") and "추적 완료 0" in check()
    write("V12", summary(2, 1, 1), trace.replace("OQ-001", "").replace("FRS-001", "FRS-001 참고 OQ-001"))
    assert "추적 완료 0" in check("V12")
    write("V12", summary(2, 1, 1), trace, table(["항목", "수"], ["URS로 이어지지 않는 OQ TC", 1]))
    assert "미연결" in check("V12")
    # 병합된 요구사항에 시험이 두 번째 행에만 있는 경우
    merged = table(columns, ["URS-001", "FRS-001"] + [""] * 7,
                   ["FRS-001", "", "", "", "", "OQ-001", "", ""], ["URS-002"] + [""] * 8).replace("<td>URS-001", '<td rowspan="2">URS-001')
    write("V12", summary(2, 1, 1), merged)
    assert not check(), check()

    headers = ["TC ID", "기대 결과", "실제 결과", "판정", "증적", "수행자", "일자"]
    pending = table(["구분", "수"], ["통과", 0], ["실패", 0], ["미수행", 1])
    write("V09", table(headers, ["OQ-001", "중복 거절", "", "", "", "", ""]), pending)
    assert not check(), check()
    write("V09", table(headers, ["OQ-001", "중복 거절", "", "통과", "", "", ""]), pending)
    assert "근거" in check("V09") and "미수행" in check()
    write("V09", table(headers, ["OQ-001", "중복 거절", "", "미수행", "", "", ""]), pending)
    assert not check("V09")
    for verdict in ("PASS", "미확인"):
        write("V09", table(headers, ["OQ-001", "중복 거절", "", verdict, "", "", ""]))
        assert "판정값" in check("V09")
    for actual, evidence in (("미수행", "기록 1"), ("거절", "해당 없음"), ("거절", "미확인")):
        write("V09", table(headers, ["OQ-001", "중복 거절", actual, "통과", evidence, "담당", "2026-01-01"]))
        assert "수행근거" in check("V09") and "수행근거" in check("V13")
    write("V09", table(headers, ["OQ-001", "중복 거절", "", "", "", "", ""]))
    passed = trace.replace("OQ-001</td><td></td><td>", "OQ-001</td><td></td><td>통과")
    write("V12", summary(2, 1, 1), passed)
    assert "수행근거" in check("V12")
    write("V12", summary(2, 1, 1), passed.replace("통과", "미확인"))
    assert "판정값" in check("V12")
    write("V12", summary(2, 1, 1), merged)
    write("V13", table(["시험 단위", "판정", "수"], ["IQ 점검", "적합", 1]))
    assert "판정수" in check("V13")
    iq = ["점검 ID", "기대값", "실측값", "증적", "판정", "수행자", "일자"]
    write("V07", table(iq, ["IQ-001", "A", "미수행", "기록 1", "적합", "담당", "2026-01-01"]))
    assert "실측값" in check("V07")
    write("V07", table(iq, ["IQ-001", "A", "A", "기록 1", "적합", "담당", "2026-01-01"]))
    assert not check(), check()
    write("V09", table(headers, ["OQ-001", "중복 거절", "거절", "통과", "기록 1", "담당", "2026-01-01"]),
          table(["구분", "수"], ["통과", 1], ["실패", 0], ["미수행", 0]))
    write("V12", summary(2, 1, 1), passed)
    assert not check(), check()
    write("V12", summary(2, 1, 1), merged,
          table(["문서", "시험 단위", "판정", "수"], ["V09", "OQ TC", "미수행", 1]))
    assert "미수행" in check("V12")

    matrix = table(["URS ID", "PQ-001"], ["URS-001", "O"], ["URS-002", ""])
    write("V10", steps, matrix)
    assert "URS-001" in check("V12") and "PQ-001" in check()
    write("V12", summary(2, 1, 1), trace.replace("OQ-001</td><td>", "</td><td>PQ-001"))
    assert not check(), check()
    review = table(["유형", "변경 ID", "재검증"], ["결함", "해당 없음", "미완료"],
                   ["변경", "CHG-001", "미완료"], ["변경", "CHG-001", "미완료"], ["변경", "CHG-002", "완료"])
    write("V15-REV", review, table(["항목", "수"], ["미재검증 변경 수", 2]))
    assert "미재검증" in check("V15-REV")
    write("V15-REV", review, table(["항목", "수"], ["미재검증 변경 수", 1]))
    assert not check("V15-REV")
    # 시나리오 수와 단계 수를 구분한다.
    write("V10", steps.replace("</table>", "<tr><td>2</td><td>조회 완료</td></tr></table>"), matrix)
    write("V11", table(["시나리오 ID", "단계", "기대 결과", "판정"],
                       ["PQ-001", 1, "예약 완료", ""], ["PQ-001", 2, "조회 완료", ""]),
          table(["구분", "수"], ["미수행", 1]))
    write("V13", table(["시험 단위", "판정", "수"], ["PQ 시나리오", "미수행", 1], ["PQ 시나리오 단계", "미수행", 2]))
    assert not check(), check()
    write("V13", table(["시험 단위", "판정", "수"], ["PQ 시나리오", "미수행", 2]))
    assert "판정수" in check("V13")
    write("V11", table(["시나리오 ID", "단계", *headers[1:]],
                       ["PQ-001", 1, "예약 완료", "예약 완료", "통과", "-", "담당", "2026-01-01"],
                       ["PQ-001", 2, "조회 완료", "", "", "", "", ""]))
    assert "수행근거" in check("V11") and "증적" in check("V13")

    # 계획과 실행표에는 삭제된 시험도 남기고, 판정은 남아 있는 시험만 센다.
    state["docs"].clear()
    documents = {}
    for plan, report, head, items in (
        ("V06", "V07", ["점검 ID", "기대값"],
         [["IQ-001", "삭제됨"], ["IQ-002", "삭제됨"], ["IQ-003", "항목이 삭제됨"]]),
        ("V08", "V09", ["TC ID", "기대 결과"], [["OQ-001", "삭제됨"]]),
        ("V10", "V11", ["시나리오 ID", "단계", "기대 결과"],
         [["PQ-001", "1", "삭제됨"], ["PQ-001", "2", "완료"], ["PQ-002", "1", "삭제됨"]]),
    ):
        write(plan, table(head, *items))
        board = md_data.Board(plan, "계획", rows=[(head, row, "") for row in items])
        execution = md_data.read_table(md_data.execution_rows(report, [board]).splitlines())
        assert [row[:-5] for row in execution.data] == items
        documents[report] = [md_data.Board(report, "실행", rows=[(execution.head, r, "") for r in execution.data])]
        write(report, table(execution.head, *execution.data),
              table(["항목", "수"], ["미수행 수", 0 if report == "V09" else 1]))
    counts, = rollups("V12", documents)
    assert counts.data == [["IQ 점검", "미수행", "1"], ["OQ TC", "미수행", "0"], ["PQ 단계", "미수행", "1"]], counts.data
    write("V12", table(counts.head, *counts.data))
    write("V13", table(counts.head, ["IQ 점검", "미수행", 1], ["OQ TC", "미수행", 0], ["PQ 시나리오", "미수행", 1]))
    assert not check(), check()
    write("V07", table(iq, ["IQ-003", "항목이 삭제됨"] + [""] * 5))
    assert "IQ-001" in check("V07") and "IQ-002" in check("V07")
    for i, value in enumerate(("거절", "미수행", "기록 1", "담당", "2026-01-01"), 2):
        row = ["OQ-001", "삭제됨"] + [""] * 5
        row[i] = value
        write("V09", table(headers, row))
        assert "삭제" in check("V09") and headers[i] in check("V09")
    write("V09", table(headers, ["OQ-001", "삭제됨", "거절", "통과", "기록 1", "담당", "2026-01-01"]))
    assert "삭제" in check("V13")
print("ok")


head = ["이름", "기능", "메모", "판정", "증적"]
rows = [("a", head, [name, name, "기록 없음", "", ""], "") for name in ("등록", "변경", "취소")]
hints = list(reading_hints(rows))
assert len(hints) == 2 and "기능" in hints[0] and "메모" in hints[1], hints
