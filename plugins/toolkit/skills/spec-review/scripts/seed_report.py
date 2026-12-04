#!/usr/bin/env python3.13
"""spec-review 리포트를 템플릿에서 시드한다."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEPTH_SIGNAL_RULES: list[tuple[str, list[str], int]] = [
    (
        "대칭성 검사 (엔티티×동작 매트릭스)",
        [
            "생성",
            "조회",
            "검색",
            "수정",
            "변경",
            "삭제",
            "해지",
            "복원",
            "갱신",
            "만료",
            "승인",
            "반려",
            "할당",
            "차단",
            "알림",
            "이메일",
            "청구",
            "정산",
            "환불",
            "보관",
            "아카이브",
            "권한",
            "역할",
        ],
        8,
    ),
    (
        "규칙 인벤토리 A. 자동 실행",
        ["자동", "즉시", "함께 생성", "자동 생성", "자동 삭제", "자동 발송"],
        4,
    ),
    (
        "규칙 인벤토리 B. 경고만 표시",
        ["경고", "안내 메시지", "차단하지 않음", "허용", "계속 진행"],
        4,
    ),
    (
        "규칙 인벤토리 C. 상태 변경",
        ["상태", "전환", "활성", "비활성", "종료", "복원", "잠금", "삭제"],
        4,
    ),
    ("규칙 인벤토리 D. 수량·한도 제한", ["최대", "한도", "초과", "수량", "제한"], 4),
    (
        "규칙 인벤토리 E. 권한·접근 제어",
        ["권한", "역할", "접근", "관리자만", "Admin", "Operator"],
        4,
    ),
    (
        "규칙 인벤토리 F. 시간·기한",
        ["기한", "유효기간", "이내", "이후", "만료", "일", "개월", "년"],
        4,
    ),
    (
        "모호성 트리거 스캔",
        [
            "즉시 반영",
            "즉시 적용",
            "자동",
            "복구 불가",
            "삭제",
            "재발송",
            "초기화",
            "전원",
        ],
        4,
    ),
    (
        "라이프사이클/상태 전이 검토",
        ["생성", "수정", "종료", "복원", "재활성화", "갱신", "취소"],
        4,
    ),
    ("구조/확장성 검토", ["추가", "확장", "버전", "수정", "정책", "템플릿", "변경"], 4),
    (
        "운영/외부연동 검토",
        ["이메일", "알림", "배치", "API", "연동", "Export", "CSV", "SMTP"],
        4,
    ),
    (
        "이해관계자 질문 정리",
        ["미결", "정의 필요", "확정", "정책", "추후", "별도 논의"],
        4,
    ),
]

SYMMETRY_SIGNAL_LABEL = "대칭성 검사 (엔티티×동작 매트릭스)"

SYMMETRY_SIGNAL_GROUPS: list[tuple[str, list[str]]] = [
    ("조회", ["조회", "검색", "목록", "필터", "export", "csv"]),
    (
        "라이프사이클",
        [
            "생성",
            "수정",
            "변경",
            "상태",
            "전환",
            "해지",
            "복원",
            "갱신",
            "승인",
            "반려",
            "활성",
            "비활성",
            "취소",
        ],
    ),
    ("보관/삭제", ["삭제", "보관", "보존", "아카이브", "만료", "복구 불가"]),
    ("알림", ["알림", "이메일", "발송", "재발송", "통지"]),
    ("과금/정산", ["청구", "정산", "환불", "과금", "결제", "요금", "일할 계산"]),
    ("수량/한도", ["최대", "한도", "초과", "수량", "좌석", "저장공간", "용량"]),
    ("권한", ["권한", "역할", "접근", "관리자", "admin", "operator"]),
]


def extract_review_sections(source_text: str) -> list[str]:
    sections: list[str] = []
    seen: set[str] = set()

    for raw_line in source_text.splitlines():
        match = re.match(r"^(#{2,3})\s+(.*)$", raw_line.strip())
        if not match:
            continue

        title = match.group(2).strip()
        if not title or title == "목차" or title in seen:
            continue

        seen.add(title)
        sections.append(title)

    return sections


def summarize_signals(source_text: str, keywords: list[str], limit: int = 4) -> str:
    matches = [keyword for keyword in keywords if keyword in source_text]
    if not matches:
        return "신호 없음"
    return ", ".join(matches[:limit])


def summarize_symmetry_signals(source_text: str) -> str:
    lowered = source_text.lower()
    matches = [
        label
        for label, keywords in SYMMETRY_SIGNAL_GROUPS
        if any(keyword.lower() in lowered for keyword in keywords)
    ]
    if not matches:
        return "신호 없음"
    return ", ".join(matches)


def build_section_review_table(section_titles: list[str]) -> str:
    rows = [
        "### 섹션별 검토 메모",
        "",
        "| 섹션 | 검토 결과 |",
        "|---|---|",
    ]

    if not section_titles:
        rows.append(
            "| 주요 섹션 식별 실패 | 수동으로 섹션과 검토 결과를 기입해 주세요 |"
        )
        return "\n".join(rows)

    for title in section_titles:
        rows.append(f"| {title} | TODO: finding 있음 / 별도 finding 없음(검토 완료) |")

    return "\n".join(rows)


def build_depth_check_table(source_text: str) -> str:
    rows = [
        "### 분석 깊이 체크",
        "",
        "| 분석 패스 | 소스 문서 신호 | 검토 결과 | 관련 finding / 메모 |",
        "|---|---|---|---|",
    ]

    for label, keywords, limit in DEPTH_SIGNAL_RULES:
        signal = (
            summarize_symmetry_signals(source_text)
            if label == SYMMETRY_SIGNAL_LABEL
            else summarize_signals(source_text, keywords, limit)
        )
        rows.append(
            f"| {label} | {signal} | TODO: 검토 완료 / 신호 없음 | TODO: ID/메모 |"
        )

    return "\n".join(rows)


def replace_block(rendered: str, start_marker: str, end_marker: str, block: str) -> str:
    start_index = rendered.find(start_marker)
    if start_index < 0:
        return rendered

    end_index = rendered.find(end_marker, start_index)
    if end_index < 0:
        return rendered

    return rendered[:start_index] + block + "\n\n" + rendered[end_index:]


def replace_placeholders(
    template_text: str,
    document: str,
    project: str,
    date: str,
    risk: str,
) -> str:
    rendered = template_text
    replacements = {
        "[문서 이름 또는 경로]": document,
        "[프로젝트 이름]": project,
        "[프로젝트 이름 (해당 시)]": project,
        "[YYYY-MM-DD]": date,
        "{{DOCUMENT_NAME}}": document,
        "{{DOCUMENT_PATH}}": document,
        "{{PROJECT_NAME}}": project,
        "{{DATE}}": date,
        "{{RISK_LEVEL}}": risk,
    }

    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)

    rendered = re.sub(
        r"`CRITICAL`\s*/\s*`HIGH`\s*/\s*`MEDIUM`\s*/\s*`LOW`",
        f"`{risk}`",
        rendered,
        count=1,
    )
    return rendered


def render_report(
    template_text: str,
    document: str,
    project: str,
    date: str,
    risk: str,
    source_text: str,
) -> str:
    rendered = replace_placeholders(template_text, document, project, date, risk)

    if not source_text:
        return rendered

    section_review_table = build_section_review_table(
        extract_review_sections(source_text)
    )
    depth_check_table = build_depth_check_table(source_text)

    rendered = replace_block(
        rendered,
        "### 분석 깊이 체크",
        "### 섹션별 검토 메모",
        depth_check_table,
    )
    rendered = replace_block(
        rendered,
        "### 섹션별 검토 메모",
        "### 엔티티 × 동작 대칭 매트릭스",
        section_review_table,
    )
    return rendered


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed spec-review report from template"
    )
    parser.add_argument("report_path", help="Output markdown file path")
    parser.add_argument("--document", required=True, help="Document path or name")
    parser.add_argument("--project", required=True, help="Project name")
    parser.add_argument("--date", required=True, help="Review date (YYYY-MM-DD)")
    parser.add_argument(
        "--risk",
        required=True,
        choices=["CRITICAL", "HIGH", "MEDIUM", "LOW"],
        help="Overall risk",
    )
    parser.add_argument(
        "--source-doc",
        help="Source document path for auto-generating review sections and depth signals",
    )
    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent
    skill_dir = script_dir.parent
    template_path = skill_dir / "templates" / "spec-review-report.md"

    if not template_path.exists():
        print(f"ERROR: template file not found: {template_path}", file=sys.stderr)
        return 1

    (Path.cwd() / "docs" / "reports").mkdir(parents=True, exist_ok=True)

    output_path = Path(args.report_path).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    source_text = ""
    if args.source_doc:
        source_doc_path = Path(args.source_doc).expanduser().resolve()
        if not source_doc_path.exists() or not source_doc_path.is_file():
            print(
                f"ERROR: source document file not found: {source_doc_path}",
                file=sys.stderr,
            )
            return 1
        source_text = source_doc_path.read_text(encoding="utf-8")

    rendered = render_report(
        template_text=template_path.read_text(encoding="utf-8"),
        document=args.document,
        project=args.project,
        date=args.date,
        risk=args.risk,
        source_text=source_text,
    )

    output_path.write_text(rendered, encoding="utf-8")
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
