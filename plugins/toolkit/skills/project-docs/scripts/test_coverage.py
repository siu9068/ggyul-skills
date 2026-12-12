"""개발 문서와 코드 조사 목록 대조. python3 -B test_coverage.py"""
from pathlib import Path
from tempfile import TemporaryDirectory

from check_coverage import problems


def table(head, *rows):
    labels = "".join(f"<th>{h}</th>" for h in head)
    body = "".join(f'<tr id="{r[0]}">' + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in rows)
    return f"<table><tr>{labels}</tr>{body}</table>"


with TemporaryDirectory() as out:
    project = Path(out) / "project"
    project.mkdir()
    state = {"docs": {}}

    def write(key, *boards):
        files = []
        for n, text in enumerate(boards):
            file = f"d{key}-{n}.dc.html"
            (project / file).write_text(text, encoding="utf-8")
            files.append({"file": file})
        state["docs"][key] = {"boards": files}

    def check(inventory=None):
        return "\n".join(problems(out, state, inventory))

    feature = table(["기능 ID", "기능명"], ["FN-001", "예약 조회"])
    ac = table(["AC ID", "조건", "기대 결과"], ["FN-001-AC01", "예약 없음", "빈 목록 반환"])
    write("02", feature)
    assert "FN-001" in check()
    write("02", feature, ac.replace("빈 목록 반환", ""))
    assert "기대 결과" in check()
    write("02", feature, ac.replace("예약 없음", "미정"))
    assert "조건" in check()
    write("02", feature, ac.replace("FN-001", "FN-002"))
    assert "FN-002" in check()
    write("02", feature, ac)
    assert not check()
    assert "예약 등록" in check({"02": ["예약 조회", "예약 등록"]})
    assert "예약 조회" in check({"02": []})

    write("04", table(["화면 ID", "화면 이름"], ["SCR-001", "<b>예약</b>"]))
    write("07", table(["테이블 ID", "테이블"], ["TBL-001", "bookings"]))
    write("08", table(["API ID", "메서드", "경로", "상태"], ["API-001", "GET", "/bookings", "사용"],
                      ["API-002", "POST", "/bookings", "삭제됨"]))
    write("23", table(["작업 ID", "작업"], ["JOB-001", "예약 만료"]))
    inventory = {"02": ["예약 조회"], "04": ["예약"], "07": ["bookings"], "08": ["GET /bookings"], "23": ["예약 만료"]}
    assert not check(inventory), check(inventory)
    assert "04" in check({"04": ["예약", "예약"]})
    write("08", table(["API ID", "메서드", "경로"], ["API-001", "GET", "/bookings"],
                      ["API-002", "GET", "/bookings"]))
    assert "08" in check(inventory)
    write("08", table(["API ID", "메서드", "경로"], ["API-001", "GET", "/bookings"]))
    for k in inventory:
        assert k in check({k: []})
    assert "POST /bookings" in check({"08": ["POST /bookings"]})
    assert "GET /book" in check({"08": ["GET /book"]})
    write("08", table(["API ID", "이름"], ["API-001", "예약"]))
    assert "메서드" in check({"08": []})
    write("08", '<h2 id="API-001">예약</h2>')
    assert "메서드" in check({"08": []})
    write("08", "<h2>등록된 경로 없음</h2>")
    assert not check({"08": []})
    for bad in ([], {}, {"01": []}, {"02": "예약 조회"}, {"02": [""]}, {"08": ["GET"]}):
        assert check(bad), bad
    write("02", '<h1 id="FN-001">예약 조회</h1>')
    assert not check() and check({"02": ["예약 조회"]})
    del state["docs"]["23"]
    assert "23" in check(inventory)
print("ok")
