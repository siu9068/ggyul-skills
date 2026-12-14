"""독립 검토, 근거 변경, 하위 문서 재검토 회귀 검사."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import docs_state as ds


def evidence(*files, source="기록:QA-17"):
    return json.dumps({file: {"source": source, "checked": "중복 예약 거절", "result": "일치"}
                       for file in files}, ensure_ascii=False)


def test():
    def run(*argv, ok=True):
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            rc = ds.main(["--root", root, *argv])
        assert (rc == 0) == ok, (argv, rc, log.getvalue())
        return log.getvalue()

    def record(key, *args, ok=True):
        return run("record", "--doc", key, "--status", "자체 승인", *args, ok=ok)

    def approve(key, ok=True):
        source = "booking.py:reserve" if key == "02" else "기록:QA-17"
        return record(key, "--reviewed", "--evidence", evidence(files[key], source=source), ok=ok)

    def pending(*args):
        plan = json.loads(run("plan", "--existing", *args).rsplit("PLAN ", 1)[0])
        return {k for _, keys in plan["pass2"] for k in keys}

    with TemporaryDirectory() as root:
        src = Path(root) / "booking.py"
        src.write_text("def reserve(duplicate): return not duplicate")
        for command in (["init", "-q"], ["add", "booking.py"],
                        ["-c", "user.email=t@example.com", "-c", "user.name=t", "commit", "-qm", "base"]):
            subprocess.run(["git", "-C", root, *command], check=True)
        run("init", "--scope", "all")
        head = ds.git(root, "rev-parse", "HEAD")
        out = Path(root) / "docs/project-docs"
        files = {}
        for key in ("02", "03", "V04", "V05-DS", "15"):
            file = files[key] = ds.page_id(key) + "-01.dc.html"
            (out / "project" / file).write_text("<h1>중복 예약 거절</h1>")
            record(key, "--boards", json.dumps([{"file": file, "title": key}]), "--commit", head,
                   "--sources", '["booking.py"]' if key == "02" else "[]")
            if key == "02":
                record(key, "--reviewed", ok=False)
                for bad in ("{}", evidence("other"), evidence(file).replace("일치", "불일치"),
                            evidence(file, source="미확인"), evidence(file, source="missing.py:reserve"),
                            evidence(file, source="기록:"), evidence(file, source="git:missing-tag")):
                    record(key, "--reviewed", "--evidence", bad, ok=False)
            approve(key)
        result = Path(root) / "writer.json"
        proof = Path(root) / "review.json"
        data = {"doc": "15", "boards": [{"file": files["15"], "title": "15"}],
                "sources": ["git log (a..b, v1.2.0)"]}
        for bad in (dict(data, doc="02"), dict(data, boards=[]), dict(data, boards=[{"file": "x.dc.html"}]),
                    dict(data, boards=data["boards"] + [{"file": files["02"], "title": "02"}]),
                    dict(data, sources="wrong"), dict(data, unchanged=True)):
            result.write_text(json.dumps(bad))
            record("15", "--writer-result", str(result), ok=False)
            assert (out / "project" / files["15"]).is_file()
        result.write_text(json.dumps(data))
        record("15", "--writer-result", str(result), "--commit", head)
        assert ds.load(out)["docs"]["15"]["sources"] == data["sources"]
        proof.write_text("{}")
        record("15", "--reviewed", "--evidence-file", str(proof), ok=False)
        proof.write_text(evidence(files["15"], source="git:" + head))
        record("15", "--reviewed", "--evidence-file", str(proof), "--boards", "current", "--commit", head)
        assert ds.load(out)["docs"]["15"]["boards"] == data["boards"]
        # 15의 근거가 바뀌면 실제로 존재하는 모든 사용처를 순서대로 다시 검토한다.
        assert pending() == {"02", "03", "V04", "V05-DS"}
        for key in ("02", "03", "V04", "V05-DS"):
            approve(key)
        run("verify")
        assert not pending()
        assert pending("--only", "02") == {"02", "03", "V04", "V05-DS"}
        run("record", "--doc", "02", "--status", "검토 실패")
        record("02")
        assert "02" in approve("V05-DS", ok=False)
        assert "02" in run("checkpoint", ok=False)
        assert "02" in run("verify", ok=False)
        approve("02")
        assert pending() == {"03", "V04", "V05-DS"}
        for k in ("03", "V04", "V05-DS"):
            approve(k)
        run("verify")
        board = out / "project" / files["02"]
        board.write_text("<h1>중복 예약 허용</h1>")
        assert "02" in run("verify", ok=False)
        assert pending() == {"02", "03", "V04", "V05-DS"}
        board.write_text("<h1>중복 예약 거절</h1>")
        src.write_text("def reserve(duplicate): return True")
        assert "근거 경로 변경" in run("verify", ok=False)
        assert "02" in pending()
        assert "02" in approve("V05-DS", ok=False)
        record("02", "--commit", head)
        run("verify", ok=False)
        assert "02" in pending()
        # 기존 문서의 reviewed 값만으로는 정확성을 보장하지 않는다.
        state = ds.load(out)
        state["docs"]["15"].pop("evidence")
        ds.save(out, state)
        assert "15" in pending()


if __name__ == "__main__":
    test()
    print("ok")
