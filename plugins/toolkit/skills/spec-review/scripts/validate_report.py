#!/usr/bin/env python3.13
"""spec-review 리포트를 계약에 맞게 검증한다."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_SECTION_FRAGMENTS = [
    "요약",
    "발견된 문제 요약",
    "규칙 간 충돌 검사 결과",
    "Critical — 반드시 고쳐야 하는 문제",
    "High — 해당 기능 개발 전에 고쳐야 하는 문제",
    "Medium — 이번 기획 사이클에서 다루면 좋은 문제",
    "Low — 시간 될 때 개선하면 좋은 문제",
    "참고 사항",
    "구조 설계 분석 — 기획서가 미래 변화에 대응할 수 있는가",
    "백엔드 위험 분석",
    "더 나은 방향 제안",
    "다음에 할 일",
    "축별 커버리지",
]

AXIS_KEYS = ["A1", "A2", "A3", "A4", "A5", "A6", "A7"]
PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}")
TODO_PLACEHOLDER_RE = re.compile(r"\[TODO[^\]]*\]?", re.IGNORECASE)
FINDING_HEADING_RE = re.compile(r"^(###|####)\s+([A-Z]+-\d+)\b.*$", re.MULTILINE)
TOP_LEVEL_RE = re.compile(r"^##\s+.*$", re.MULTILINE)
QUOTE_RE = re.compile(r'"([^"\n]{6,})"')
BLOCKQUOTE_RE = re.compile(r"^>\s*(.+\S)\s*$", re.MULTILINE)
EMPTY_MARKERS = {"", "-", "—", "TODO", "TODO:", "[✓/△/?]", "[✅/❌]"}
EMPTY_SECTION_MARKERS = {"없음", "해당 없음", "충돌 없음", "0건", "없습니다"}
BACKEND_CONSEQUENCE_LABELS = (
    "백엔드 영향",
    "이대로 두면 생기는 문제",
    "백엔드 결과",
    "백엔드 consequence",
)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def heading_exists(text: str, fragment: str) -> bool:
    pattern = re.compile(rf"^##\s+.*{re.escape(fragment)}.*$", re.MULTILINE)
    return pattern.search(text) is not None


def find_heading_match(text: str, fragment: str) -> re.Match[str] | None:
    pattern = re.compile(rf"^(##|###)\s+.*{re.escape(fragment)}.*$", re.MULTILINE)
    return pattern.search(text)


def get_section_body(text: str, fragment: str) -> str:
    match = find_heading_match(text, fragment)
    if match is None:
        return ""

    next_match = TOP_LEVEL_RE.search(text, match.end())
    end = next_match.start() if next_match else len(text)
    return text[match.end() : end].strip()


def extract_markdown_table_rows(text: str, heading_fragment: str) -> list[list[str]]:
    match = find_heading_match(text, heading_fragment)
    if match is None:
        return []

    rows: list[list[str]] = []
    lines = text[match.end() :].splitlines()
    table_started = False

    for raw_line in lines:
        stripped = raw_line.strip()

        if stripped.startswith("## "):
            break

        if not stripped:
            if table_started:
                break
            continue

        if stripped.startswith("### ") and table_started:
            break

        if not stripped.startswith("|"):
            if table_started:
                break
            continue

        table_started = True
        normalized = (
            stripped.replace("|", "").replace("-", "").replace(":", "").replace(" ", "")
        )
        if not normalized:
            continue

        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not cells:
            continue

        header_name = cells[0]
        if header_name in {
            "섹션",
            "분석 패스",
            "유형",
            "심각도",
            "#",
            "축",
            "엔티티",
            "게이트",
        }:
            continue

        rows.append(cells)

    return rows


def extract_finding_blocks(text: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    matches = list(FINDING_HEADING_RE.finditer(text))

    for index, match in enumerate(matches):
        next_finding_start = (
            matches[index + 1].start() if index + 1 < len(matches) else None
        )
        next_top_level = TOP_LEVEL_RE.search(text, match.end())
        next_top_level_start = next_top_level.start() if next_top_level else None

        candidates = [
            value
            for value in (next_finding_start, next_top_level_start)
            if value is not None
        ]
        end = min(candidates) if candidates else len(text)
        blocks.append((match.group(2), text[match.start() : end]))

    return blocks


def extract_evidence_snippets(block: str) -> list[str]:
    snippets: list[str] = []

    for quote in QUOTE_RE.findall(block):
        normalized = quote.strip()
        if normalized:
            snippets.append(normalized)

    for quote_line in BLOCKQUOTE_RE.findall(block):
        normalized = quote_line.strip()
        if len(normalized) >= 6:
            snippets.append(normalized)

    unique_snippets: list[str] = []
    seen: set[str] = set()
    for snippet in snippets:
        if snippet in seen:
            continue
        seen.add(snippet)
        unique_snippets.append(snippet)

    return unique_snippets


def validate_report_name(report_path: Path, errors: list[str]) -> None:
    if not re.fullmatch(r"SPEC_REVIEW_.+\.md", report_path.name):
        fail(
            errors,
            f"리포트 파일명은 'SPEC_REVIEW_*' 패턴이어야 합니다: {report_path.name}",
        )


def validate_required_sections(text: str, errors: list[str]) -> None:
    for fragment in REQUIRED_SECTION_FRAGMENTS:
        if not heading_exists(text, fragment):
            fail(errors, f"필수 섹션 누락: {fragment}")


def validate_placeholders(text: str, errors: list[str]) -> None:
    leftovers = sorted(set(PLACEHOLDER_RE.findall(text)))
    if leftovers:
        fail(errors, f"치환되지 않은 placeholder 남음: {', '.join(leftovers)}")

    todo_placeholders = sorted(set(TODO_PLACEHOLDER_RE.findall(text)))
    if todo_placeholders:
        fail(errors, f"[TODO] placeholder 남음: {', '.join(todo_placeholders)}")


def validate_section_review_table(text: str, errors: list[str]) -> None:
    rows = extract_markdown_table_rows(text, "섹션별 검토 메모")
    if not rows:
        fail(errors, "'섹션별 검토 메모' 표를 파싱할 수 없습니다")
        return

    for row in rows:
        if len(row) < 2:
            fail(errors, "'섹션별 검토 메모' 표 행 형식이 잘못되었습니다")
            continue
        if any(cell.strip() == "" for cell in row[:2]):
            fail(errors, f"'섹션별 검토 메모' 표에 빈 셀이 있습니다: {' | '.join(row)}")
        if any("TODO" in cell.upper() for cell in row[:2]):
            fail(
                errors,
                f"'섹션별 검토 메모' 표에 TODO가 남아 있습니다: {' | '.join(row)}",
            )


def validate_depth_check_table(text: str, errors: list[str]) -> None:
    rows = extract_markdown_table_rows(text, "분석 깊이 체크")
    if not rows:
        fail(errors, "'분석 깊이 체크' 표를 파싱할 수 없습니다")
        return

    for row in rows:
        if len(row) < 4:
            fail(errors, "'분석 깊이 체크' 표 행 형식이 잘못되었습니다")
            continue
        if any("TODO" in cell.upper() for cell in row[:4]):
            fail(
                errors,
                f"'분석 깊이 체크' 표에 TODO가 남아 있습니다: {' | '.join(row[:4])}",
            )


def validate_axis_coverage(text: str, errors: list[str]) -> None:
    rows = extract_markdown_table_rows(text, "축별 커버리지")
    if not rows:
        fail(errors, "'축별 커버리지' 표를 파싱할 수 없습니다")
        return

    row_map: dict[str, list[str]] = {}
    for row in rows:
        if not row:
            continue
        first_cell = row[0].strip()
        for axis in AXIS_KEYS:
            if first_cell.startswith(axis):
                row_map[axis] = row
                break
    for axis in AXIS_KEYS:
        row = row_map.get(axis)
        if row is None:
            fail(errors, f"'축별 커버리지' 표에 {axis} 행이 없습니다")
            continue

        if any(cell.strip() in EMPTY_MARKERS for cell in row[1:]):
            fail(
                errors,
                f"'축별 커버리지'의 {axis} 행에 비어 있는 값이 있습니다: {' | '.join(row)}",
            )


def validate_finding_blocks(text: str, errors: list[str]) -> list[str]:
    evidence_snippets: list[str] = []
    finding_blocks = extract_finding_blocks(text)
    if not finding_blocks:
        fail(errors, "Finding 블록이 없습니다")
        return evidence_snippets

    for finding_id, block in finding_blocks:
        if "원문 근거" not in block:
            fail(errors, f"{finding_id}: '원문 근거' 섹션이 없습니다")

        block_snippets = extract_evidence_snippets(block)
        if not block_snippets:
            fail(errors, f"{finding_id}: verbatim quote가 없습니다")
        evidence_snippets.extend(block_snippets)

        if not any(label in block for label in BACKEND_CONSEQUENCE_LABELS):
            fail(errors, f"{finding_id}: 백엔드 결과/영향 섹션이 없습니다")

    return evidence_snippets


def validate_direction_proposals(text: str, errors: list[str]) -> None:
    body = get_section_body(text, "더 나은 방향 제안")
    if not body:
        fail(errors, "'더 나은 방향 제안' 섹션이 비어 있습니다")
        return

    proposals = [
        line.strip()
        for line in body.splitlines()
        if line.strip().startswith("- ")
        and "TODO" not in line.upper()
        and len(line.strip()) > 4
    ]
    if not proposals:
        fail(errors, "'더 나은 방향 제안'에 실제 제안 항목이 최소 1개 필요합니다")


def validate_completion_gate(text: str, errors: list[str]) -> None:
    rows = extract_markdown_table_rows(text, "완료 게이트 체크리스트")
    if not rows:
        fail(errors, "'완료 게이트 체크리스트' 표를 파싱할 수 없습니다")
        return

    for row in rows:
        if len(row) < 3:
            fail(errors, "'완료 게이트 체크리스트' 표 행 형식이 잘못되었습니다")
            continue
        status = row[-1].strip()
        if status != "✅":
            fail(errors, f"완료 게이트 항목이 완료 상태가 아닙니다: {' | '.join(row)}")


def validate_conflict_section(text: str, errors: list[str]) -> None:
    body = get_section_body(text, "규칙 간 충돌 검사 결과")
    if not body:
        fail(errors, "'규칙 간 충돌 검사 결과' 섹션이 비어 있습니다")
        return

    if (
        "TODO" in body.upper()
        or PLACEHOLDER_RE.search(body)
        or TODO_PLACEHOLDER_RE.search(body)
    ):
        fail(errors, "'규칙 간 충돌 검사 결과' 섹션에 placeholder가 남아 있습니다")
        return

    if any(marker in body for marker in EMPTY_SECTION_MARKERS):
        return

    meaningful_lines = [
        line.strip()
        for line in body.splitlines()
        if line.strip() and not re.fullmatch(r"[|\-: ]+", line.strip())
    ]
    if not meaningful_lines:
        fail(errors, "'규칙 간 충돌 검사 결과' 섹션에 실제 내용이 없습니다")


def validate_symmetry_matrix(text: str, errors: list[str]) -> None:
    rows = extract_markdown_table_rows(text, "엔티티 × 동작 대칭 매트릭스")
    if not rows:
        fail(errors, "'엔티티 × 동작 대칭 매트릭스' 표를 파싱할 수 없습니다")
        return

    entity_rows = [row for row in rows if row and row[0].strip()]
    if not entity_rows:
        fail(errors, "'엔티티 × 동작 대칭 매트릭스'에 엔티티 데이터 행이 없습니다")


def validate_source_quotes(
    source_text: str, evidence_snippets: list[str], errors: list[str]
) -> None:
    if not evidence_snippets:
        fail(errors, "source-doc 검증을 위한 원문 인용이 없습니다")
        return

    missing = [snippet for snippet in evidence_snippets if snippet not in source_text]
    if missing:
        preview = "; ".join(missing[:3])
        fail(errors, f"source-doc에서 verbatim quote를 찾지 못했습니다: {preview}")


def validate_report(report_path: Path, source_doc_path: Path | None) -> list[str]:
    errors: list[str] = []
    text = report_path.read_text(encoding="utf-8")

    validate_report_name(report_path, errors)
    validate_required_sections(text, errors)
    validate_placeholders(text, errors)
    validate_section_review_table(text, errors)
    validate_depth_check_table(text, errors)
    validate_axis_coverage(text, errors)
    evidence_snippets = validate_finding_blocks(text, errors)
    validate_direction_proposals(text, errors)
    validate_completion_gate(text, errors)
    validate_conflict_section(text, errors)
    validate_symmetry_matrix(text, errors)

    if source_doc_path is not None:
        validate_source_quotes(
            source_doc_path.read_text(encoding="utf-8"), evidence_snippets, errors
        )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate spec-review report")
    parser.add_argument("report", help="Report markdown file path")
    parser.add_argument(
        "--source-doc", help="Source document path for quote validation"
    )
    args = parser.parse_args()

    report_path = Path(args.report).expanduser().resolve()
    if not report_path.exists() or not report_path.is_file():
        print(f"ERROR: report file not found: {report_path}", file=sys.stderr)
        return 1

    source_doc_path: Path | None = None
    if args.source_doc:
        source_doc_path = Path(args.source_doc).expanduser().resolve()
        if not source_doc_path.exists() or not source_doc_path.is_file():
            print(
                f"ERROR: source document file not found: {source_doc_path}",
                file=sys.stderr,
            )
            return 1

    errors = validate_report(report_path, source_doc_path)
    if errors:
        print("INVALID", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print("VALID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
