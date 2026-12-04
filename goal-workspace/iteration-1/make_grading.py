#!/usr/bin/env python3
"""Write grading.json for each run (config level for the viewer, and a run-1/
copy + timing for the aggregate_benchmark script which globs run-*/)."""
import json, shutil
from pathlib import Path

BASE = Path(__file__).parent

UNIV = {
    "A1": "Contains all 9 required spec sections (Goal, Context, Constraints, Non-goals, Dependencies/Prerequisites, Risks & Unknowns, Success criteria, Verifiable checks, Rollback/Stop criteria)",
    "A2": "Has YAML frontmatter with name, created date, and status: not-started",
    "A3": "Every verifiable check (each '- [ ]' line) is paired with a concrete 'verify:' clause",
    "A4": "All verify clauses are falsifiable — a runnable command, test, or observable result",
    "A5": "Goal is stated as an end-state outcome, not a process/activity verb",
    "A6": "Spec prose is written in Korean (code/commands may be English)",
    "A7": "No unfilled placeholders remain (no '<...>', 'TBD', '추후 정의')",
}
EVAL_SPECIFIC = {
    0: {
        "E0a": "Has a check verifying 이메일/전화번호 are masked after deletion (test or DB query)",
        "E0b": "Has a check verifying the user's posts are anonymized after deletion",
        "E0c": "Has a check verifying soft-delete (record retained with deleted flag/timestamp, not physically removed)",
    },
    1: {
        "E1a": "Goal reframes 'refactor' (process) into an outcome — auth logic consolidated, behavior unchanged",
        "E1b": "Includes a behavior-unchanged guard check (existing tests/endpoints still pass after refactor)",
        "E1c": "Non-goals explicitly excludes adding new functionality or changing observable behavior",
    },
    2: {
        "E2a": "Defines a concrete, MEASURABLE performance target with a numeric threshold, not a vague '빨라진다'",
        "E2b": "The performance check's verify is a runnable benchmark/measurement command",
        "E2c": "Risks & Unknowns names the unresolved unknowns (which endpoint, current baseline number)",
    },
}

# Per (eval, config) -> {assertion_id: (passed, evidence)}
GRADES = {
    (0, "with_skill"): {
        "A1": (True, "All 9 headings present incl. Non-goals, Dependencies/Prerequisites, Risks & Unknowns, Rollback/Stop criteria"),
        "A2": (True, "Frontmatter: name: member-withdrawal, created: 2026-06-29, status: not-started"),
        "A3": (True, "All 9 checks end with → verify: (grep / npx jest / npm run test / migration:run)"),
        "A4": (True, "verify clauses are runnable: grep on entity, npx jest spec PASS, npm run test new-fail=0"),
        "A5": (True, "Goal: '...soft delete로 동작하고...마스킹되며...익명 처리되어 모든 e2e가 통과한다' — end state"),
        "A6": (True, "Korean prose throughout; commands in English"),
        "A7": (True, "No placeholders; assumptions explicitly filled in Context"),
        "E0a": (True, "Check: grep deleted_<id>@deleted + e2e asserts masked email/phone"),
        "E0b": (True, "Check: PostsService returns '탈퇴한 사용자' for withdrawn author"),
        "E0c": (True, "Check: @DeleteDateColumn + softDelete/softRemove; migration adds deletedAt"),
    },
    (0, "without_skill"): {
        "A1": (False, "Has Goal/AC/Assumptions/Scope/Verification/pattern; missing Constraints, Dependencies, Risks & Unknowns, Rollback as distinct sections"),
        "A2": (False, "No YAML frontmatter (starts with '# Goal:')"),
        "A3": (False, "Acceptance-criteria checkboxes have no per-check 'verify:' clause; verification is a separate prose section"),
        "A4": (False, "No per-check verify; verification section is descriptive, not falsifiable per item"),
        "A5": (False, "Goal: '회원 탈퇴 기능을 구현한다' — process framing"),
        "A6": (True, "Korean prose"),
        "A7": (True, "No unfilled placeholders"),
        "E0a": (True, "AC lists email/phone masking + unit test verifies masked value passed to save()"),
        "E0b": (True, "AC: posts anonymized; e2e checks author shows '탈퇴한 사용자'"),
        "E0c": (True, "AC: deletedAt set, soft delete, excluded from queries"),
    },
    (1, "with_skill"): {
        "A1": (True, "All 9 headings present"),
        "A2": (True, "Frontmatter: name: auth-refactor, created, status: not-started"),
        "A3": (True, "All 8 checks paired with → verify: (npm run test/build/lint exit 0, symbol checks)"),
        "A4": (True, "verify clauses runnable: npm run build exit 0, test --testPathPattern=auth exit 0"),
        "A5": (True, "Goal: '인증 로직이 단일 책임 레이어로 통합되고, 기존 API 동작은 테스트로 보장된다' — outcome"),
        "A6": (True, "Korean prose"),
        "A7": (True, "No placeholders; assumptions explicit"),
        "E1a": (True, "Process 'refactor' reframed to outcome: consolidated single-responsibility layer, behavior unchanged"),
        "E1b": (True, "Check #2 captures baseline tests; check #8 re-runs them green after refactor"),
        "E1c": (True, "Non-goals: no auth-method change, no new features (2FA/refresh), no perf work"),
    },
    (1, "without_skill"): {
        "A1": (False, "Missing Constraints, Dependencies/Prerequisites, Risks & Unknowns, Rollback as distinct sections"),
        "A2": (False, "No YAML frontmatter"),
        "A3": (False, "AC checkboxes lack per-check 'verify:'; verification is separate section"),
        "A4": (False, "Verification section has grep commands but not paired per check"),
        "A5": (False, "Goal: '...단일 책임 구조로 통합한다' — process framing"),
        "A6": (True, "Korean prose"),
        "A7": (True, "No unfilled placeholders"),
        "E1a": (True, "AC#5 '외부 동작 불변' captures behavior-unchanged outcome"),
        "E1b": (True, "Verification: baseline tests pass before; full suite passes after"),
        "E1c": (True, "Out-of-scope: no OAuth/MFA, no RBAC change"),
    },
    (2, "with_skill"): {
        "A1": (True, "All 9 headings present"),
        "A2": (True, "Frontmatter: name: api-perf-improvement, created, status: not-started"),
        "A3": (True, "All 6 checks paired with → verify: (k6/wrk, EXPLAIN ANALYZE, npm test exit 0)"),
        "A4": (True, "verify clauses runnable; baseline + after compared via perf-baseline.txt/perf-after.txt"),
        "A5": (True, "Goal: 'P95 응답 시간을 300ms 이하로 줄이고, 벤치마크로 검증한다' — measurable outcome"),
        "A6": (True, "Korean prose"),
        "A7": (True, "No spec-level placeholders (only a command template <API_URL>)"),
        "E2a": (True, "Concrete numeric target: P95 ≤ 300ms (stated as assumption, replaceable)"),
        "E2b": (True, "verify: k6 run baseline.js / wrk -t4 -c50 -d30s prints P95"),
        "E2c": (True, "Risks: 병목 위치 불명, 기준선 미측정, 목표 달성 불가 가능성 named"),
    },
    (2, "without_skill"): {
        "A1": (False, "Missing Constraints, Dependencies/Prerequisites, Risks & Unknowns, Rollback as distinct sections"),
        "A2": (False, "No YAML frontmatter"),
        "A3": (False, "Phased AC checkboxes lack per-check 'verify:'; verification is separate section"),
        "A4": (False, "Verification has a k6 example but not falsifiable per check"),
        "A5": (False, "Goal: '...정의하고...개선한다' — process framing"),
        "A6": (True, "Korean prose"),
        "A7": (True, "No unfilled placeholders"),
        "E2a": (True, "Defines measurable targets (p95 ≤ 50% of baseline) — relative but measurable"),
        "E2b": (True, "Verification includes 'k6 run --vus 50 --duration 30s'"),
        "E2c": (True, "Names unknowns: stack 미지정, endpoint unknown, '측정 후 조정'"),
    },
}

for (eval_id, config), grades in GRADES.items():
    texts = {**UNIV, **EVAL_SPECIFIC[eval_id]}
    expectations = []
    for aid, (passed, evidence) in grades.items():
        expectations.append({"id": aid, "text": texts[aid], "passed": passed, "evidence": evidence})
    passed_n = sum(1 for e in expectations if e["passed"])
    total = len(expectations)
    grading = {
        "eval_id": eval_id,
        "configuration": config,
        "summary": {"pass_rate": round(passed_n / total, 4), "passed": passed_n, "failed": total - passed_n, "total": total},
        "expectations": expectations,
    }
    config_dir = BASE / f"eval-{eval_id}" / config
    # 1) config-level grading.json (viewer reads here, next to outputs/)
    (config_dir / "grading.json").write_text(json.dumps(grading, ensure_ascii=False, indent=2) + "\n")
    # 2) run-1/ copy for aggregate_benchmark (which globs config/run-*/grading.json + timing.json)
    run1 = config_dir / "run-1"
    run1.mkdir(exist_ok=True)
    (run1 / "grading.json").write_text(json.dumps(grading, ensure_ascii=False, indent=2) + "\n")
    timing_src = config_dir / "timing.json"
    if timing_src.exists():
        shutil.copy(timing_src, run1 / "timing.json")
    print(f"eval-{eval_id}/{config}: {passed_n}/{total} ({grading['summary']['pass_rate']*100:.0f}%)")
