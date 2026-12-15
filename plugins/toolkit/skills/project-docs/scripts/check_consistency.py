"""보드의 실제 ID 정의와 시험 계획, 보고서, 추적표의 값을 대조한다."""
from collections import Counter, defaultdict
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path
import re


class Board(HTMLParser):
    """표의 열 이름, 행, 현재 시나리오를 읽는다. 링크 문구는 셀 값으로만 쓴다."""

    def __init__(self, path):
        super().__init__()
        self.ids, self.rows, self.header, self.row = [], [], [], []
        self.scenario, self.cell = "", None
        self.spans = {}
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        ident = dict(attrs).get("id", "")
        if ident and tag != "marker" and not ident[0].islower():
            self.ids.append(ident)
            if re.fullmatch(r"PQ-\d+", ident):
                self.scenario = ident
        if tag == "table":
            self.header, self.spans = [], {}
        elif tag == "tr":
            self.row, self.heading = [], True
        elif tag in ("td", "th"):
            self.cell = []
            span = dict(attrs).get("rowspan") or ""
            self.span = int(span) if span.isdecimal() else 1
            if tag == "td":
                self.heading = False
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def fill_spans(self):
        while len(self.row) in self.spans:
            col = len(self.row)
            remaining, value = self.spans.pop(col)
            if remaining > 1:
                self.spans[col] = remaining - 1, value
            self.row.append(value)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.fill_spans()
            value = " ".join("".join(self.cell).split())
            if self.span > 1:
                self.spans[len(self.row)] = self.span - 1, value
            self.row.append(value)
            self.cell = None
        elif tag == "tr" and self.row:
            self.fill_spans()
            if self.heading:
                self.header = self.row
            else:
                if self.row[0] == "시나리오 ID" and len(self.row) == 2:
                    self.scenario = self.row[1]
                self.rows.append((self.header, self.row, self.scenario))


PAIRS = {"V07": ("V06", "IQ"), "V09": ("V08", "OQ"), "V11": ("V10", "PQ")}


def expectations(rows, prefix, errors):
    values, counts = {}, {}
    for file, head, row, scenario in rows:
        fields = dict(zip(head, row))
        ident = row[0]
        if prefix == "PQ" and "단계 수" in fields and re.fullmatch(r"PQ-\d+", ident):
            counts[ident] = fields["단계 수"]
        expected = fields.get("기대 결과", fields.get("기대값"))
        if expected is None and len(row) == 2 and head in ([], ["ID", "내용"]):
            expected = row[1]
        if expected is None:
            continue
        if prefix == "PQ":
            ident = fields.get("시나리오 ID", scenario)
        if not re.fullmatch(prefix + r"-\d+", ident):
            continue
        step = fields.get("단계", "") if prefix == "PQ" else ""
        if (ident, step) in values:
            errors.append(f"FAIL 시험중복 {file} {ident} {step} 기대 결과가 두 번 기록됨")
        if not expected:
            errors.append(f"FAIL 기대결과 {file} {ident} {step} 빈칸")
        values[ident, step] = expected
    actual = Counter(ident for ident, step in values)
    for ident, count in counts.items():
        if str(actual[ident]) != count:
            errors.append(f"FAIL 단계수 V10 {ident} 목록 {count}, 본문 {actual[ident]}")
    return values


TRACE_DOCS = {"FRS": "V04", "IQ": "V06", "OQ": "V08", "PQ": "V10"}


def traceability(rows, definitions, scenarios, docs, errors):
    requirements = {i for i in definitions["V02"] if re.fullmatch(r"URS-\d+", i)}
    labels = ("전체 URS", "추적 완료", "끊긴 추적")
    totals, traces = {}, defaultdict(set)
    columns = {"URS ID", "FRS ID", "DS ID", "위험 ID", "위험 등급", "IQ 점검 ID", "OQ TC ID", "PQ 시나리오 ID", "결과"}
    checked = set()
    for file, head, row, _ in rows:
        name = row[0].removesuffix(" 수")
        if len(row) == 2:
            if name in labels:
                totals[name] = row[1]
            elif name in ("URS로 이어지지 않는 OQ TC", "URS로 이어지지 않는 TC"):
                totals["미연결"] = row[1]
        if "URS ID" in head and "FRS ID" in head and any(h.startswith(("IQ", "OQ", "PQ", "DS")) for h in head):
            if (file, tuple(head)) not in checked:
                checked.add((file, tuple(head)))
                missing = columns.difference(head)
                if missing:
                    errors.append(f"FAIL 추적 {file} 필수 열 누락 " + ", ".join(sorted(missing)))
            if len(row) != len(head):
                errors.append(f"FAIL 추적 {file} {row[0]} 열 수 {len(row)}, 머리글 {len(head)}")
            fields = dict(zip(head, row))
            urs = fields.get("URS ID", "")
            if not re.fullmatch(r"URS-\d+", urs):
                continue
            refs = traces[urs]
            for header, value in fields.items():
                prefix = header.split(" ")[0]
                owner = TRACE_DOCS.get(prefix)
                if not owner:
                    continue
                for ident in re.findall(r"\b" + prefix + r"-\d+\b", value):
                    if owner in docs and ident not in definitions[owner]:
                        errors.append(f"FAIL 추적 {file} {urs} {ident} {owner} 정의 없음")
                    else:
                        refs.add(ident)
    if "미연결" in totals and "V08" in docs:
        planned = {i for i in definitions["V08"] if re.fullmatch(r"OQ-\d+", i)}
        missing = planned.difference(*traces.values())
        if totals["미연결"] != str(len(missing)):
            errors.append(f"FAIL 집계 V12 미연결 OQ TC {totals['미연결']}, 본문 {len(missing)}")
    matrix = {}
    for _, head, row, _ in scenarios:
        if head[:1] == ["URS ID"] and re.fullmatch(r"URS-\d+", row[0]):
            for pq, mark in zip(head[1:], row[1:]):
                if re.fullmatch(r"PQ-\d+", pq):
                    linked = matrix.setdefault(row[0], set())
                    if mark in ("O", "●", "✓"):
                        linked.add(pq)
    for urs, expected in matrix.items():
        listed = {i for i in traces.get(urs, []) if i.startswith("PQ-")}
        for pq in sorted(expected ^ listed):
            errors.append(f"FAIL 추적 V12 {urs} {pq} V10 시나리오 연결과 다름")
    if not totals and not traces and not requirements:
        return
    if any(not re.fullmatch(r"[0-9]+", totals.get(label, "")) for label in labels):
        errors.append("FAIL 집계 V12 전체 URS, 추적 완료, 끊긴 추적 수를 정수로 적는다")
        return
    total, done, gaps = (int(totals[label]) for label in labels)
    if total != done + gaps:
        errors.append(f"FAIL 집계 V12 전체 URS {total}, 추적 완료 {done}, 끊긴 추적 {gaps}")
    if requirements and total != len(requirements):
        errors.append(f"FAIL 집계 V12 전체 URS {total}, V02 정의 {len(requirements)}")
    if requirements and requirements != set(traces):
        errors.append("FAIL 추적 V12 V02와 다른 URS " + ", ".join(sorted(requirements ^ set(traces))))
    if traces:
        linked = sum(any(i.startswith("FRS-") for i in refs) and
                     any(i.startswith(("IQ-", "OQ-", "PQ-")) for i in refs) for refs in traces.values())
        if done != linked or total != len(traces):
            errors.append(f"FAIL 집계 V12 본문 전체 URS {len(traces)}, 추적 완료 {linked}")


VERDICTS = {"통과", "실패", "적합", "부적합", "미수행"}
NO_EVIDENCE = {"", "-", "기록 없음", "미정", "미수행", "미확인", "해당 없음", "N/A"}


def deleted_test(fields):
    return fields.get("기대 결과", fields.get("기대값")) == "삭제됨"


def past_test(head):
    return "당시 기대값" in head or "당시 기대 결과" in head


def result_counts(rows, keys, errors):
    """실행표의 판정을 보고서와 추적표, 요약 보고서의 같은 시험 단위와 비교한다."""
    recorded = defaultdict(set)
    for report, (_, prefix) in PAIRS.items():
        results = defaultdict(list)
        for file, head, row, _ in rows[report]:
            if not re.fullmatch(prefix + r"-\d+", row[0]):
                continue
            fields = dict(zip(head, row))
            if deleted_test(fields):
                filled = [c for c in ("실측값", "실제 결과", "판정", "증적", "수행자", "일자") if fields.get(c)]
                if filled:
                    errors.append(f"FAIL 삭제시험 {file} {row[0]} 수행 기록이 있음 " + ", ".join(filled))
                continue
            if "판정" not in head:
                continue
            verdict = fields.get("판정") or "미수행"
            if verdict not in VERDICTS:
                errors.append(f"FAIL 판정값 {file} {row[0]} {verdict}")
                continue
            past = past_test(head)
            if not past:
                results[row[0]].append(verdict)
            elif verdict == "미수행" or fields.get("당시 기대값", fields.get("당시 기대 결과")) in ("", "삭제됨"):
                errors.append(f"FAIL 과거 수행 기록 {file} {row[0]} 당시 기대값과 수행 판정 필요")
            if verdict != "미수행":
                actual = "실측값" if prefix == "IQ" else "실제 결과"
                missing = [c for c in (actual, "증적", "수행자", "일자")
                           if fields.get(c, "") in NO_EVIDENCE]
                if missing:
                    errors.append(f"FAIL 수행근거 {file} {row[0]} {verdict} 근거 누락 " + ", ".join(missing))
                elif not past:
                    recorded[row[0]].add(verdict)
        steps = Counter(v for values in results.values() for v in values)
        # 혼합 판정의 시나리오 집계는 레포마다 수용 기준이 다르므로 임의로 결정하지 않는다.
        scenarios = (Counter(v[0] for v in results.values())
                     if all(len(set(v)) == 1 for v in results.values()) else None)
        for key in (report, "V12", "V13"):
            if key not in keys:
                continue
            for file, head, row, _ in rows[key]:
                fields = dict(zip(head, row))
                unit = fields.get("시험 단위", "")
                if key == report and len(row) == 2:
                    verdict, n = row[0].removesuffix(" 수"), row[1]
                elif unit.startswith(prefix) and "판정" in fields and "수" in fields:
                    verdict, n = fields["판정"], fields["수"]
                else:
                    continue
                if verdict not in VERDICTS:
                    if unit.startswith(prefix):
                        errors.append(f"FAIL 판정값 {file} {unit} {verdict}")
                    continue
                counts = steps
                if prefix == "PQ" and "단계" not in unit:
                    counts = scenarios
                if counts is not None and n != str(counts[verdict]):
                    errors.append(f"FAIL 판정수 {file} {prefix} {verdict} {n}, {report} 실행표 {counts[verdict]}")

    if "V12" in keys:
        for file, head, row, _ in rows["V12"]:
            fields = dict(zip(head, row))
            verdict = fields.get("결과", "")
            if "URS ID" not in fields or "FRS ID" not in fields or verdict in ("", "미수행"):
                continue
            if verdict not in VERDICTS:
                errors.append(f"FAIL 판정값 {file} {fields['URS ID']} {verdict}")
                continue
            tests = [ident for label in ("IQ 점검 ID", "OQ TC ID", "PQ 시나리오 ID")
                     for ident in re.findall(r"\b(?:IQ|OQ|PQ)-\d+\b", fields.get(label, ""))]
            if not any(verdict in recorded[ident] for ident in tests):
                errors.append(f"FAIL 수행근거 {file} {fields['URS ID']} {verdict} 연결된 시험에 판정 기록 없음")


def change_counts(rows, errors):
    pending, total = set(), None
    for file, header, row, _ in rows:
        if row[0] == "미재검증 변경 수" and len(row) == 2:
            total = row[1]
        if not {"변경 ID", "재검증"}.issubset(header):
            continue
        fields = dict(zip(header, row))
        change = fields.get("변경 ID", "")
        if re.fullmatch(r"CHG-\d+", change) and fields.get("재검증") in ("미완료", "미수행"):
            pending.add(change)
    if total is not None and total.isdecimal() and int(total) != len(pending):
        errors.append(f"FAIL 집계 V15-REV 미재검증 변경 수 {total}, 중복 제외 {len(pending)}")


def reading_hints(rows):
    """재검토 후보만 찾는다. 필수 항목과 승인 기록은 빈칸이어도 보존한다."""
    for _, group in groupby(rows, key=lambda r: id(r[1])):
        table = list(group)
        file, header, _, _ = table[0]
        if not header or len(table) < 3 or any(len(row) != len(header) for _, _, row, _ in table):
            continue
        seen = {}
        for i, label in enumerate(header):
            if not label or label in ("실제 결과", "판정", "증적", "일자", "서명", "승인", "수행자"):
                continue
            values = tuple(row[i] for _, _, row, _ in table)
            if set(values) <= {"", "기록 없음", "해당 없음", "미정"}:
                yield f"REVIEW 열 {file} {label} 값 없음. 선택 열이면 생략"
            elif values in seen and len(set(values)) >= 3:
                yield f"REVIEW 열 {file} {label}, {seen[values]} 값 동일. 의미와 링크 확인"
            seen[values] = label


def problems(out, state, key=None, parsed=None, hints=True):
    """개별 검사에서는 작성 중인 계획서와 아직 갱신 전인 보고서를 비교하지 않는다."""
    docs = state["docs"]
    keys = set(docs) if key is None else {key}
    needed = keys | {plan for report, (plan, _) in PAIRS.items() if report in keys}
    if "V12" in keys:
        needed.update(("V02", *TRACE_DOCS.values()))
    if keys.intersection(("V12", "V13")):
        needed.update(PAIRS)
    errors, owners, rows = [], {}, defaultdict(list)
    definitions = defaultdict(set)
    for k in sorted(needed):
        for b in docs.get(k, {}).get("boards", []):
            path = Path(out) / "project" / b["file"]
            if parsed is None and not path.is_file():
                continue  # 파일 존재 여부는 docs_state의 check와 lint가 검사한다
            board = Board(path) if parsed is None else parsed[path.name]
            for ident in board.ids:
                if ident in owners and k in keys:
                    errors.append(f"FAIL ID중복 {path.name} {ident} 기존 정의 {owners[ident]}")
                owners[ident] = path.name
                definitions[k].add(ident)
            rows[k].extend((path.name, *r) for r in board.rows)
    if hints and key and key.isdigit():
        for hint in reading_hints(rows[key]):
            print(hint)
    for report, (plan, prefix) in PAIRS.items():
        if plan not in keys and report not in keys:
            continue
        planned = expectations(rows[plan], prefix, errors)
        defined = {i for i in definitions[plan] if re.fullmatch(prefix + r"-\d+", i)}
        for ident in sorted(defined - {i for i, _ in planned}):
            errors.append(f"FAIL 기대결과 {plan} {ident} 기대 결과 행이 없다")
        if report not in keys or report not in docs:
            continue
        recorded = expectations(rows[report], prefix, errors)
        if plan in docs:
            for ident, step in sorted(planned.keys() | recorded.keys()):
                if planned.get((ident, step)) != recorded.get((ident, step)):
                    errors.append(f"FAIL 기대결과 {report} {ident} {step} {plan}과 ID 또는 기대 결과 불일치")
    result_counts(rows, keys, errors)
    if "V15-REV" in keys:
        change_counts(rows["V15-REV"], errors)
    if "V12" in keys:
        traceability(rows["V12"], definitions, rows["V10"], docs, errors)
    return errors
