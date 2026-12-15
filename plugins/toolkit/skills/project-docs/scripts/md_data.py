"""문서용 Markdown 부분집합. 원문 검사와 HTML 생성이 같은 표와 ID를 쓴다."""
from dataclasses import dataclass, field
import hashlib
import json
import re
from pathlib import Path

import api_index
import design_boards
import erd_overview
import ia_tree
import check_consistency
import check_coverage
import docs_state as ds

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
ID = re.compile(r"(?<![A-Za-z0-9_-])(?:" + "|".join(
    pattern for key, patterns in ds.ID_FMT.items() if key != "00" for pattern in patterns
) + r")(?![A-Za-z0-9_-])")
OVERVIEWS = {"07": "전체 ERD", "08": "API 목록", "16": "전체 메뉴 트리"}
KINDS = {"flow", "sequence", "class", "erd", "state", "architecture", "screen"}


@dataclass
class Table:
    head: list
    data: list
    kind: str = ""


@dataclass
class Board:
    name: str
    title: str
    parts: list = field(default_factory=list)
    ids: list = field(default_factory=list)
    rows: list = field(default_factory=list)


def cells(line):
    if not line.startswith("|") or not line.endswith("|"):
        raise ValueError("표 양 끝에 | 필요")
    return [s.strip().replace(r"\|", "|") for s in re.split(r"(?<!\\)\|", line[1:-1])]


def read_table(lines):
    head = cells(lines[0])
    if len(lines) < 3 or not all(head) or len(set(head)) != len(head):
        raise ValueError("표 머리 또는 데이터 누락, 열 이름 중복")
    sep = cells(lines[1])
    if len(sep) != len(head) or not all(re.fullmatch(r":?-{3,}:?", s) for s in sep):
        raise ValueError("표 구분선 오류")
    rows = [cells(line) for line in lines[2:]]
    if any(len(row) != len(head) or not any(row) for row in rows):
        raise ValueError("표 열 수 불일치 또는 빈 행")
    return Table(head, rows)


def parse(key, text):
    if ds.SECRET_RE.search(text):
        raise ValueError(f"{key} 비밀값 의심")
    lines = [line.strip() for line in text.strip().splitlines()]
    if not lines or lines[0] != "# " + ds.page_name(key):
        raise ValueError(f"{key} 첫 줄에 # {ds.page_name(key)} 필요")
    boards, seen, kind = [], set(), ""
    pid = ds.page_id(key)
    i = 1
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line:
            continue
        if kind and not line.startswith("|"):
            raise ValueError(f"{key}:{i} [{kind}] 다음 표 누락")
        if line.startswith("## "):
            title = line[3:].strip()
            board = Board(f"{pid}-{len(boards)+1:02}.dc.html", title)
            boards.append(board)
            scenario = ""
            values = [title]
        elif not boards:
            raise ValueError(f"{key}:{i} ## 보드 제목 필요")
        elif line.startswith("### "):
            heading = line[4:].strip()
            match = re.search(r"\s+\[([a-z]+)\]$", heading)
            if match:
                kind = match[1]
                if kind == "screen" and key != "04":
                    raise ValueError("[screen]은 04 전용이다. 05에는 실제 시안 원본을 사용한다.")
                if kind not in KINDS:
                    raise ValueError(f"{key}:{i} 알 수 없는 도식 {kind}")
                heading = heading[:match.start()]
            board.parts.append(("heading", heading))
            values = [heading]
        elif line.startswith("|"):
            start = i - 1
            while i < len(lines) and lines[i].startswith("|"):
                i += 1
            try:
                table = read_table(lines[start:i])
            except ValueError as e:
                raise ValueError(f"{key}:{start+1} {e}") from e
            table.kind, kind = kind, ""
            board.parts.append(("table", table))
            values = []
            for row in table.data:
                if "시나리오 ID" in table.head:
                    scenario = row[table.head.index("시나리오 ID")]
                board.rows.append((table.head, row, scenario))
                values.extend(row)
        elif line == "```json":
            if "```" not in lines[i:]:
                raise ValueError(f"{key}:{i} JSON 블록 미종료")
            end = lines.index("```", i)
            block = "\n".join(lines[i:end])
            json.loads(block, parse_constant=ds.reject_json_constant)
            board.parts.append(("json", block))
            i = end + 1
            continue
        elif line.startswith("- ") or (key == "00" and line == "자동 생성"):
            values = [line.removeprefix("- ")]
            board.parts.append(("item", values[0]))
        else:
            raise ValueError(f"{key}:{i} 지원하지 않는 문법. 제목, 표, 목록, JSON만 허용")
        for value in values:
            plain = re.sub(r"`[^`]+`", "", value)
            if len(re.findall(r"[가-힣][.!?](?=\s|$)", plain)) >= 2:
                raise ValueError(f"{key} {board.title} 한 칸에 한 문장만 쓴다. {plain[:36]}")
            if re.search(r"\([^()]*[가-힣][^()]*\)", plain):
                raise ValueError(f"{key} {board.title} 한글 괄호 부연을 분리한다")
            for ident in ID.findall(plain):
                if ds.id_owner(ident) == key and ident not in seen:
                    board.ids.append(ident)
                    seen.add(ident)
    if key == "V12" and boards:
        links = {}
        for b in boards:
            for head, row, _ in b.rows:
                if {"URS ID", "FRS ID", "결과"} <= set(head):
                    fields = dict(zip(head, row))
                    if re.fullmatch(r"URS-\d+", fields["URS ID"]):
                        refs = links.setdefault(fields["URS ID"], set())
                        for column in ("FRS ID", "IQ 점검 ID", "OQ TC ID", "PQ 시나리오 ID"):
                            refs.update(ID.findall(fields.get(column, "")))
        done = sum(any(i.startswith("FRS-") for i in refs) and
                   any(i.startswith(("IQ-", "OQ-", "PQ-")) for i in refs) for refs in links.values())
        totals = Table(["항목", "수"], [["전체 URS", str(len(links))], ["추적 완료", str(done)],
                                       ["끊긴 추적", str(len(links) - done)]])
        boards[0].parts.insert(0, ("table", totals))
        boards[0].rows.extend((totals.head, row, "") for row in totals.data)
    if not boards or kind or any(not b.parts or b.parts[-1][0] == "heading" for b in boards):
        raise ValueError(f"{key} 본문 또는 도식 표 누락")
    if key == "08":
        # 본문이 앞에서 다른 API를 인용해도 링크 대상은 요청 대상 표가 있는 보드다.
        definitions = api_index.entries(boards)
        by_name = {board.name: board for board in boards}
        for board in boards:
            board.ids = [ident for ident in board.ids if ident not in definitions]
        for ident, (name, _) in definitions.items():
            by_name[name].ids.append(ident)
    if key == "00" and (len(boards) != 1 or boards[0].parts != [("item", "자동 생성")]):
        raise ValueError("00은 자동 생성 서식을 사용한다")
    return boards


def inventory(path):
    result = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("# "):
            continue
        if line.startswith("## ") and line[3:] in check_coverage.COLUMNS and line[3:] not in result:
            items = result[line[3:]] = []
        elif line.startswith("- ") and result:
            items.append(line[2:].strip())
        else:
            raise ValueError("조사 목록은 ## 문서 키 아래 - 항목을 한 줄씩 쓴다")
    return result


PLANNING_CORE = {
    "01": {"서비스 개요", "대상과 문제 해결", "사용자와 역할", "업무 흐름", "업무 흐름도", "단계별 처리"},
    "15": {"제품 목표와 범위", "사용자 스토리", "동작과 인수 조건"},
}


def check_planning_rows(key, title, table):
    sources = {"01": {"기획 근거", "구현 기준", "가설"}, "15": {"승인 요구", "구현 기준", "요구 후보"}}
    for row in table.data:
        fields = dict(zip(table.head, row))
        if title not in {"업무 흐름도", "단계별 처리", "시나리오 분기"} and any(
                cell in check_consistency.NO_EVIDENCE for cell in row):
            raise ValueError(f"{key} {title} 내용 누락. 근거가 부족한 선택 항목은 생략한다")
        if "근거 구분" in fields and fields["근거 구분"] not in sources[key]:
            raise ValueError(f"{key} {title} 근거 구분 오류")
        for column, prefix in (("역할 ID", "ROLE"), ("기능 ID", "FN"), ("목표 ID", "GOAL"), ("지표 ID", "KPI")):
            if column in fields and not re.fullmatch(prefix + r"-\d{3}", fields[column]):
                raise ValueError(f"{key} {title} 행마다 {column} 하나 필요")
        if title == "동작과 인수 조건":
            if fields["흐름 구분"] not in {"정상", "대안", "예외"}:
                raise ValueError("15 흐름 구분 오류")
            if not re.fullmatch(fields["기능 ID"] + r"-AC\d{2}", fields["AC ID"]):
                raise ValueError("15 기능과 AC ID 불일치")


def check_prd_links(documents):
    """단독으로는 스토리와 정상 흐름을, 전체 발행에서는 실제 정의 행까지 대조한다."""
    def ids(key, first, column):
        return {row[0] for board in documents[key] for head, row, _ in board.rows
                if head[0] == first and column in head and "삭제됨" not in row}

    rows = [dict(zip(h, row)) for board in documents["15"] for h, row, _ in board.rows
            if "기능 ID" in h and "삭제됨" not in row]
    stories = {r["기능 ID"] for r in rows if "역할 ID" in r}
    normal = {r["기능 ID"] for r in rows if r.get("흐름 구분") == "정상"}
    missing = (stories - normal) | ({r["기능 ID"] for r in rows} - stories)
    missing |= {row[head.index("목표 ID")] for board in documents["15"] for head, row, _ in board.rows
                if "목표 ID" in head} - ids("15", "목표 ID", "제품 목표")
    if "01" in documents:
        missing |= {r["역할 ID"] for r in rows if "역할 ID" in r} - ids("01", "역할 ID", "역할명")
    if "02" in documents:
        missing |= stories ^ ids("02", "기능 ID", "기능명")
        missing |= {r["AC ID"] for r in rows if "AC ID" in r} - ids("02", "AC ID", "기대 결과")
    if missing:
        raise ValueError("15 사용자 스토리, 정상 흐름 또는 정의 불일치 " + ", ".join(sorted(missing)))


def check_template(key, boards):
    """기본 절이 조용히 사라지거나 도식 열 순서가 바뀌는 것을 막는다."""
    text = (TEMPLATES / "documents" / (ds.page_id(key) + ".md")).read_text(encoding="utf-8")
    if key in OVERVIEWS or key == "05":
        title, pos = ("화면 대응", -1) if key == "05" else (OVERVIEWS[key], 0)
        if boards[pos].title != title or boards[pos].parts != [("item", "자동 생성")] or sum(
                board.title == title for board in boards) != 1:
            raise ValueError(f"{key} {title} 자동 생성 보드의 위치와 서식을 확인한다")
    sections = {}
    for title, head in re.findall(r"^### (.+)\n\n(\|.*\|)$", text, re.M):
        name, _, kind = title.partition(" [")
        sections[name] = (kind.rstrip("]"), cells(head))
    required = PLANNING_CORE.get(key, set(sections))
    if key in ds.EXEC_DOCS:
        columns = sections["실행 기록"][1]
        sections["과거 수행 기록"] = ("", ["당시 " + c if c in ("기대값", "기대 결과") else c for c in columns])
    seen = set()
    for board in boards:
        for i, (kind, title) in enumerate(board.parts):
            if kind != "heading" or title not in sections:
                continue
            seen.add(title)
            expected, columns = sections[title]
            part, value = board.parts[i+1]
            if key == "V14" and title == "승인 기록" and (
                    part != "table" or value.data != [["사용 승인 결론", ""], ["승인자 서명", ""], ["일자", ""]]):
                raise ValueError("V14 사용 승인 결론, 승인자 서명과 일자는 빈칸으로 둔다")
            if key not in PLANNING_CORE and part == "item" and value in ("해당 없음", "기록 없음"):
                continue
            if part != "table" or value.kind != expected:
                raise ValueError(f"{key} {title} 서식에 맞는 표 필요")
            if key == "V10" and title == "URS 추적표":
                valid = (len(value.head) > 1 and value.head[0] == "URS ID" and
                         all(re.fullmatch(r"PQ-\d{3}", h) for h in value.head[1:]))
            elif columns[-1] == "역할명":
                valid = len(value.head) >= len(columns) and value.head[:len(columns)-1] == columns[:-1]
            else:
                valid = value.head == columns
            if not valid:
                raise ValueError(f"{key} {title} 열 이름 또는 순서 불일치. 기준 {columns}")
            if key in PLANNING_CORE:
                check_planning_rows(key, title, value)
    missing = required - seen
    if missing:
        raise ValueError(f"{key} 서식 절 누락 " + ", ".join(sorted(missing)))


def validate(documents, survey, key=None, root=None, hints=True):
    docs = {k: {"boards": [{"file": b.name} for b in boards]} for k, boards in documents.items()}
    parsed = {b.name: b for boards in documents.values() for b in boards}
    selected = {key} if key else set(docs)
    for k in selected:
        check_template(k, documents[k])
    if "07" in selected:
        erd_overview.schema(documents["07"])
    if "16" in selected:
        ia_tree.render(documents["16"])
    if "05" in selected:
        design_boards.check(documents, root)
    if "15" in documents and {"15", "02"} & selected:
        check_prd_links(documents)
    required = selected & check_coverage.COLUMNS.keys()
    missing = required - survey.keys()
    if missing:
        raise ValueError("독립 조사 목록 누락 " + ", ".join(sorted(missing)))
    errors = check_consistency.problems(".", {"docs": docs}, key, parsed, hints=hints)
    scope = {k: docs[k] for k in selected}
    errors += check_coverage.problems(".", {"docs": scope}, {k: survey[k] for k in required} or None, parsed)
    if errors:
        raise ValueError("\n".join(errors))


def execution_history(out, key, boards, old):
    """수행 행은 그대로 유지하거나 과거 표로만 옮긴다. 원문은 Markdown에 둔다."""
    def records(group, rendered=False):
        found = {}
        for board in group:
            for head, row, _ in board.rows:
                fields = dict(zip(head, row))
                if "증적" not in fields or fields.get("판정") in (None, "", "미수행"):
                    continue
                trial = " ".join(filter(None, (row[0], fields.get("단계"), fields["증적"])))
                if trial in found:
                    raise ValueError(f"{key} 같은 시험에 증적 재사용 {trial}")
                if rendered:
                    row = [" ".join(value.replace("`", "").split()) for value in row]
                digest = hashlib.sha256(json.dumps(row).encode()).hexdigest()
                found[trial] = [digest, check_consistency.past_test(head)]
        return found

    current = comparison = records(boards)
    previous = old.get("executions")
    if previous is None and old.get("boards"):
        # 지문을 저장하기 전 발행한 세트는 마지막으로 검토한 보드와 한 번 대조한다.
        source = Path(out) / "md/csv" / (ds.page_id(key) + ".md")
        if source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest() == old.get("md_sha"):
            return current
        project = Path(out) / "project"
        prior = []
        for board in old.get("boards", []):
            name = board["file"]
            digest = old.get("evidence", {}).get(name, {}).get("digest")
            if Path(name).name != name or not digest or ds.board_digest(project, name) != digest:
                raise ValueError(f"{key} 이전 수행 기록 확인 필요 {name}")
            prior.append(check_consistency.Board(project / name))
        previous = records(prior)
        comparison = records(boards, rendered=True)
    for trial, (digest, archived) in (previous or {}).items():
        if trial not in comparison or comparison[trial][0] != digest or (archived and not comparison[trial][1]):
            raise ValueError(f"{key} 과거 수행 기록 원문 유지 필요 {trial}")
    return current


def execution_rows(key, plan):
    """시험 계획에서 실행표 틀만 뽑는다. 실제 측정과 판정은 비워 둔다."""
    _, prefix = check_consistency.PAIRS[key]
    errors = []
    values = check_consistency.expectations([(b.name, *r) for b in plan for r in b.rows], prefix, errors)
    if errors or not values:
        raise ValueError("\n".join(errors) or "시험 계획에 기대 결과 없음")
    columns = {"IQ": ["점검 ID", "기대값", "실측값"], "OQ": ["TC ID", "기대 결과", "실제 결과"],
               "PQ": ["시나리오 ID", "단계", "기대 결과", "실제 결과"]}[prefix] + ["판정", "증적", "수행자", "일자"]
    rows = [[ident] + ([step] if prefix == "PQ" else []) + [expected] + [""] * 5
            for (ident, step), expected in values.items()]
    return "\n".join("| " + " | ".join(v.replace("|", r"\|") for v in row) + " |"
                     for row in [columns, ["---"] * len(columns), *rows])


def id_rules():
    names = {ds.page_name(k): k for k in ds.ORDER}
    rules = []
    spec = (TEMPLATES.parent / "references/docs.md").read_text(encoding="utf-8")
    for line in spec.split("## ID 소유 규칙\n")[1].split("## 00\n")[0].splitlines():
        if line.startswith("| "):
            label, name, fmt, example = cells(line)
            if name in names:
                rules.append((names[name], label, fmt, example.replace("`", "")))
    return rules
