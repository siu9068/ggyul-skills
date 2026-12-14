"""기존 출력 폴더를 읽기만 한다. 정의 표의 값과 시퀀스 표 재렌더링 검사.

ego-browser skill 확인 후 python3 -B evals/compare_tables.py <기존 출력 폴더>
"""
import argparse
from collections import Counter
from itertools import groupby
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_html
import check_consistency
import check_coverage
import docs_state as ds
import md_data
import md_render
import measure_heights


def rows(source, key):
    text = (source / "md" / (ds.page_id(key) + ".md")).read_text(encoding="utf-8")
    for is_table, group in groupby(text.splitlines(), lambda line: line.startswith("|")):
        if is_table:
            block = list(group)
            if len(block) > 2:
                table = md_data.read_table(block)
                yield table


def original(source, key):
    paths = [source / "html" / build_html.page_filename({"id": ds.page_id(key), "name": ds.page_name(key)}),
             source / "html" / (ds.page_name(key) + ".html"),
             source / "html" / (ds.page_id(key) + ".html")]
    found = next(p for p in paths if p.exists())
    return check_consistency.Board(found).rows


def definitions(data, prefix, labels):
    result = Counter()
    for head, row, _ in data:
        fields = dict(zip(head, row))
        if all(col in fields for col in labels) and re.fullmatch(prefix + r"-\d+", fields[labels[0]]):
            result[tuple(fields[col] for col in labels)] += 1
    return result


def evaluate(source):
    for key, (prefix, *labels) in check_coverage.COLUMNS.items():
        expected = definitions(original(source, key), prefix, labels)
        actual = definitions(((t.head, row, "") for t in rows(source, key) for row in t.data), prefix, labels)
        print(f"{key} original={sum(expected.values())} md={sum(actual.values())} diff={sum((expected-actual).values())+sum((actual-expected).values())}")
        assert expected == actual and actual
    head = ["단계", "보내는 쪽", "받는 쪽", "동작", "실패 시"]
    expected = [row for h, row, _ in original(source, "18") if h == head]
    blocks = re.findall(r"^\| 단계 \| 보내는 쪽 .*\n(?:^\|.*(?:\n|$))+", (source / "md/d18.md").read_text(), re.M)
    text = "# 18 시스템 플로우와 시퀀스\n" + "".join(
        f"## 순서 {i}\n### 호출과 실패 처리 [sequence]\n{block}\n" for i, block in enumerate(blocks, 1))
    boards = md_data.parse("18", text)
    state = {"scope": "dev", "docs": {"18": {"written": "sample", "release_tag": None}}}
    with TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        project.mkdir()
        actual = []
        for _, board, raw in md_render.render({"18": boards}, state, "EVAL"):
            path = project / board["file"]
            path.write_text(raw)
            actual.extend(row for h, row, _ in check_consistency.Board(path).rows if h == head)
        assert actual == expected and expected
        print(f"18 sequences={len(boards)} rows={len(actual)}")
        assert shutil.which("ego-browser") and not measure_heights.main(["--out", tmp])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    evaluate(parser.parse_args().source)
