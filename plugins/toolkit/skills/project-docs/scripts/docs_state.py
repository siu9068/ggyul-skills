#!/usr/bin/env python3
"""project-docs의 실행 계획, 상태 기록, 캔버스 배치, 집계, 검사. 표준 라이브러리만 쓴다.

공통 옵션: --root <레포> (기본 .), --out <출력 폴더> (기본 <root>/docs/project-docs, 상대 경로는 root 기준)
상태 파일: <out>/docs-state.json
  {"version": null|"v1", "since": SHA|null, "since_tag": 태그|null, "dir": "docs/project-docs", "scope": "dev"|"all",
   "auto_update": bool, "versions": [{"version", "since", "until", "until_tag", "date", "dir"}],
   "docs": {"<문서 키>": {"page", "status", "commit", "written", "sources", "boards", "note", "version", "worktree", "reviewed"}}}
  commit은 문서를 마지막으로 코드와 맞춰 본 커밋(plan의 기준), written은 보드 내용을 마지막으로 쓴 커밋, version은 그때의 세트 버전이다
  worktree는 이미 반영한 미커밋 파일의 Git 해시, reviewed는 2차 검토 완료 여부다.
  version이 null이면 버전 관리를 하지 않는다. <out>/versions/<버전>/은 동결본이고 그 상태 파일에는 "frozen": true가 있다.
보드 파일: <out>/project/<file>
변경 감지는 작업 트리 기준이다: git diff <기준 커밋> (HEAD 인자 없이) + untracked 파일.

명령
  init   --scope dev|all [--auto-update yes|no] [--version v1]  상태 파일과 project/를 만든다 (있으면 scope와 auto_update만 바꾼다)
                                 --version을 주면 버전 관리를 켜고 since=HEAD
  config [--scope dev|all] [--auto-update yes|no] 값을 바꾸고 현재 값을 출력한다
  checkpoint [--version v2] [--at 커밋|태그]  현재 세트를 versions/<버전>/에 동결하고 새 버전으로 잇는다
  begin  [--new]                 실행을 시작하거나 이어간다. --new는 실패 잠금만 풀고 미해결 수정 횟수를 유지한다
  plan   [--existing] [--only K,K | --all | --since SHA]  이번에 쓸 문서를 웨이브별로 낸다. 1차와 2차 목록, 문서별 이유, changed_files.
                                 Markdown은 직접 변경을 먼저 확인하고 상위 승인 후 사용처를 다시 판정한다. screen은 미분류 변경이다
  record --doc K --status S [--reviewed --evidence JSON] [--commit SHA] [--sources JSON배열|a,b] [--boards JSON] [--note T] [--page ID] [--version V]
                                 --boards current는 링크만 고쳐 기존 목록을 유지할 때 쓴다. --boards를 주면 written과 version을 함께 올린다
                                 --writer-result 파일은 --boards와 --sources를, --evidence-file 파일은 --evidence를 대신한다
                                 수정 전에 --status "수정 중" --note 사유로 횟수를 예약한다. --same-facts는 근거 설명만 다를 때 쓴다
  canvas [--title T]             상태의 보드 목록으로 project/canvas.json의 페이지와 보드 자리를 맞춘다
  stamp                          00 문서 맵의 data-doc-status 칸에 작성 상태를, data-doc-base 칸에 그 문서를 쓴 기준(태그 또는 커밋 7자리)을,
                                 버전 관리 중이면 각 문서 보드의 data-doc-version 칸에 그 문서를 마지막으로 쓴 버전을 적는다
  deps                           00 문서 맵에 넣을 근거와 사용처 관계 표
  report                         문서별 작성 상태, "기록 없음" 수, "소유 문서 미작성" 수 표
  check  --doc K [--prev F] [--files a,b]  검토 기준 가운데 기계로 볼 수 있는 것: ID 형식, 남의 ID 정의, 기존 ID 유지, 링크 대상,
                                 괄호 부연, 서술형, 시크릿, 04 번호 짝, 05 시안 누락, 부제와 그림 설명 단락
  verify [--complete] [--inventory JSON파일] 등록된 세트의 검토 완료, 필수 페이지, 최종 링크, 시험과 추적표 일치 검사
  lint                           project/의 형식: support.js 줄, x-dc, data-dc-script, canvas.json boards와 order, 파일 이름
"""
import argparse
import base64
import uuid
from pathlib import Path
import functools
import hashlib
import check_consistency
import check_coverage
from design_capture import png_size
import glob
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from html import escape
from html.parser import HTMLParser

# (키, 산출물, 웨이브, 다시 쓰면 이 문서도 다시 써야 하는 근거 문서)
# 00은 모든 문서가 읽지만 근거로 넣지 않는다. 09는 값을 그대로 가져다 쓰는 문서에만 넣는다.
DOCS = [
    ("00", "문서 맵", 1, []),
    ("09", "저장소와 릴리스 태그", 2, []),
    ("01", "서비스 기획서", 2, []),
    ("06", "아키텍처 설계서", 3, []),
    ("07", "테이블 정의서와 ERD", 3, []),
    ("08", "API 명세서", 3, []),
    ("10", "결함 및 변경 이력", 3, ["09"]),
    ("11", "PR과 CI 기록", 3, ["09"]),
    ("12", "환경 구성 정보", 3, []),
    ("13", "배포 절차서", 3, []),
    ("15", "PRD", 3, ["01"]),
    ("02", "기능 정의서", 4, ["01", "15"]),
    ("18", "시스템 플로우와 시퀀스", 4, ["06", "08"]),
    ("20", "외부 인터페이스 명세", 4, ["01", "06"]),
    ("21", "비기능 요구사항", 4, ["01", "15", "06", "12"]),
    ("23", "배치 작업 명세", 4, ["06", "12"]),
    ("24", "데이터 이관 계획", 4, ["07"]),
    ("25", "릴리스 노트", 4, ["09", "10"]),
    ("03", "정책 정의서", 5, ["01", "02"]),
    ("16", "IA 정보구조도", 5, ["01", "02"]),
    ("22", "개발 테스트 계획과 결과", 5, ["02", "08", "11"]),
    ("04", "스토리보드", 6, ["01", "02", "03", "16"]),
    ("14", "시스템 관리 SOP", 6, ["01", "03", "12", "13"]),
    ("17", "유저 플로우", 6, ["01", "02", "16"]),
    ("19", "상태 전이도", 6, ["02", "03", "07"]),
    ("05", "UI 디자인 시안", 7, ["04"]),
    ("V01", "밸리데이션 계획서", 7, ["01", "11", "10"]),
    ("V02", "사용자 요구사항", 7, ["01", "02", "03"]),
    ("V06", "설치 적격성 평가 계획", 7, ["09", "12", "13"]),
    ("V03", "기능 위험 평가", 8, ["02", "V02", "03"]),
    ("V04", "기능 명세", 8, ["02", "03", "04", "07", "08", "V02", "01"]),
    ("V07", "설치 적격성 평가 보고", 8, ["V01", "V06"]),
    ("V10", "성능 적격성 평가 계획", 8, ["01", "V02"]),
    ("V05-DS", "설계 명세", 9, ["06", "07", "08", "12", "V04"]),
    ("V08", "운영 적격성 평가 계획", 9, ["03", "04", "08", "14", "V03", "V04", "V02"]),
    ("V11", "성능 적격성 평가 보고", 9, ["V01", "V10"]),
    ("V05-DR", "설계 검토 기록", 10, ["V02", "V04", "V05-DS", "10"]),
    ("V09", "운영 적격성 평가 보고", 10, ["10", "V01", "V08"]),
    ("V12", "추적표", 11, ["V02", "V03", "V04", "V05-DS", "V05-DR", "V06", "V07", "V08", "V09", "V10", "V11"]),
    ("V13", "밸리데이션 요약 보고서", 12, ["V01", "V05-DR", "V07", "V09", "V11", "V12", "V03"]),
    ("V15-CHG", "변경", 12, ["10", "13", "V12", "11"]),
    ("V14", "밸리데이션 인증서", 13, ["09", "01", "V01", "V13"]),
    ("V15-REV", "정기 검토", 13, ["03", "07", "10", "14", "V15-CHG"]),
]
KEYS = [d[0] for d in DOCS]
ORDER = sorted(KEYS, key=lambda k: (k[0] == "V", k[:3], k.endswith(("DR", "REV")))) + ["needs"]  # 문서 번호 순서
NEEDS = "needs"  # "제공받아야 하는 정보" 페이지. 문서가 아니라 계획과 근거 관계에는 들어가지 않는다
DONE = {"자체 승인", "기존"}
HISTORY = "docs/history/changes.md"  # change-history 스킬의 기록. 10과 25의 기본 근거
HISTORY_DOCS = {"10", "25"}  # 이 상태가 아니면 다음 실행에서 다시 쓴다
GAP = 80
VERSION_DOCS = {"00", "09", "10", "11", "25"}  # 새 버전을 시작하면 다시 쓰는 문서. 이력 문서는 새 버전 시작 이후 기록만 쓴다

# 문서가 정의하는 ID의 형식. references/docs.md "ID 소유 규칙" 표와 같은 값이다(test_docs_state.py가 맞는지 본다).
# RAW: 릴리스 태그, 커밋, 이슈 번호, PR 번호처럼 원본 번호를 그대로 쓰는 문서라 형식이 다른 id를 허용한다.
RAW = {"09", "10", "11", "25", "needs"}
N3 = r"\d{3}"
ID_FMT = {
    "00": [r"[A-Z][A-Z0-9]*-(?:\d{2}|V\d{2}(?:-(?:DS|DR|CHG|REV))?)"],
    "01": [f"ROLE-{N3}", f"FLOW-{N3}", f"SYS-{N3}", f"REG-{N3}", f"TERM-{N3}"],
    "02": [f"FN-{N3}", f"FN-{N3}-AC\\d{{2}}"],
    "03": [f"POL-{N3}"], "04": [f"SCR-{N3}"], "05": [f"CMP-{N3}"], "06": [f"ARC-{N3}"], "07": [f"TBL-{N3}"],
    "08": [f"API-{N3}", f"ERR-{N3}"], "09": [], "10": [], "11": [f"DOD-{N3}"],
    "12": [r"ENV-[A-Z][A-Z0-9]*"], "13": [r"DEP-[BDRV]\d{2}"], "14": [f"SOP-{N3}", f"SOP-{N3}-\\d{{2}}"],
    "15": [f"GOAL-{N3}", f"KPI-{N3}"], "16": [f"NAV-{N3}"], "17": [f"UF-{N3}"], "18": [f"SEQ-{N3}"], "19": [f"STM-{N3}"],
    "20": [f"IF-{N3}"], "21": [f"NFR-{N3}"], "22": [f"DT-{N3}"], "23": [f"JOB-{N3}"], "24": [f"MIG-{N3}"], "25": [],
    "V01": [], "V02": [f"URS-{N3}"], "V03": [f"RISK-{N3}"], "V04": [f"FRS-{N3}"], "V05-DS": [f"DS-{N3}"],
    "V05-DR": [f"DR-{N3}"], "V06": [f"IQ-{N3}"], "V07": [f"IQ-DEV-{N3}"], "V08": [f"OQ-{N3}"], "V09": [f"OQ-DEV-{N3}"],
    "V10": [f"PQ-{N3}"], "V11": [f"PQ-DEV-{N3}"], "V12": [], "V13": [], "V14": [], "V15-CHG": [f"CHG-{N3}"],
    "V15-REV": [r"REV-\d{4}-\d{2}"],
}
# 문서에 쓰지 않는 코드 위치 표기. 운영 문서는 점검 대상인 파일 위치를 쓰므로 소스 경로만 본다.
CODE_PATH_RE = re.compile(r"(?<![\w/.])(?:apps|packages)/[^\s,<]+|(?<![\w/.])(?:src|modules|common)/[\w\-./\[\]()*]+"
                          r"|[A-Za-z0-9_\-.]+\.(?:tsx?|mts|py|java|kt)(?::\d+)?(?![A-Za-z0-9])")
REF_LABELS = {"근거 코드", "출처", "구현 위치", "코드 위치", "권한 체크 위치", "참조됨", "정의 위치", "코드 함수"}
OPS_DOCS = {"12", "13", "14", "22", "23", "V06", "V07"}
# 사람이 읽어도 알 수 없는 개발 내부 매핑 칸. 이슈와 PR 칸은 그 기록이 목적인 문서에서만 쓴다.
NOISE_LABELS = {"수행자", "시행자", "수행 역할", "담당 역할", "수행자 서명", "역할별 수행자", "요청자", "요청일", "쓰는 API", "담당 API 경로", "담당 테이블", "배포 단위", "사용 컴포넌트", "호출 구성 요소",
                "스키마 변경 이력", "마이그레이션", "엔티티", "엔티티 주석", "컨트롤러", "검증 위치"}
EXEC_DOCS = {"V07", "V09", "V11"}  # 시험 실행 기록. 누가 수행했는지 남아야 해서 빈 "수행자" 칸을 둔다
ISSUE_LABELS = {"관련 이슈와 PR", "관련 이슈", "연결 이슈", "모듈을 바꾼 이슈"}
PROCESS_RE = re.compile(r"(?:작성자|검토자|근거|출처|현 코드|원본).{0,30}(?:확인 필요|찾지 못|알 수 없)"
                        r"|(?:확인 필요|찾지 못|알 수 없).{0,30}(?:추후 (?:조사|검토)|추정함)"
                        r"|확인 필요(?![로가이와]| (?:표시|상태|중인|건|대기|이슈))|조회하지 못|확인하지 못|판정 못"
                        r"|찾지 못(?!한\s|하고\s)|알 수 없(?!는\s|으면\s|음이)")
ISSUE_DOCS = {"09", "10", "11", "V05-DR", "V07", "V09", "V11", "V15-CHG", "V15-REV"}
SECRET_RE = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}"
                       r"|(?i:(?:password|passwd|secret|token|api[_-]?key)\s*[=:]\s*[\"']?[^\s\"'<]{8,})")


def page_id(key):
    return key if key == NEEDS else ("d" + key if key[0].isdigit() else key.lower())


def page_name(key):
    if key == NEEDS:
        return "제공받아야 하는 정보"
    return f"{key.replace('-DS', '').replace('-DR', '').replace('-CHG', '').replace('-REV', '')} {dict((d[0], d[1]) for d in DOCS)[key]}"


class Fail(Exception):
    pass


def state_path(out):
    return os.path.join(out, "docs-state.json")


def load(out):
    try:
        with open(state_path(out), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise Fail("상태 파일 없음. init --scope dev|all 먼저")


def live(out):
    """고칠 상태. 동결본이면 거부한다."""
    state = load(out)
    if state.get("frozen"):
        raise Fail("동결된 버전은 고치지 않는다")
    return state


def cur_version(state):
    v = state.get("version")
    return v if isinstance(v, str) else None  # 예전 상태 파일의 "version": 1은 스키마 번호였다. 버전 관리 안 함으로 본다


def save(out, state):
    with open(state_path(out), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")


def project_dir(out):
    return os.path.join(out, "project")


def in_scope(state, key):
    return state.get("scope") == "all" or not key.startswith("V")


def sources(root, key, st):
    """기록된 근거 경로. 10과 25는 작성자가 빠뜨려도 변경 기록 파일을 본다."""
    src = list(st.get("sources") or [])
    if key in HISTORY_DOCS and HISTORY not in src:  # 삭제도 변경이므로 현재 파일 유무와 무관하게 본다
        src.append(HISTORY)
    return src


def changed(root, base, paths=()):
    """base 커밋 뒤 작업 트리에서 바뀐 경로. 커밋 전 변경과 untracked 파일도 넣는다. base를 못 찾으면 None."""
    spec = ["--", *paths] if paths else []
    diff = git(root, "diff", "--name-only", "--no-renames", base, *spec)
    if diff is None:
        return None
    new = git(root, "ls-files", "--others", "--exclude-standard", *spec) or ""
    return sorted((set(diff.splitlines()) | set(new.splitlines())) - {""})


def git(root, *args):
    r = subprocess.run(["git", "-C", root, "-c", "core.quotePath=false", *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def target_commit(root):
    """대상 릴리스 커밋. 태그가 있으면 가장 가까운 태그의 커밋, 없으면 HEAD."""
    tag = git(root, "describe", "--tags", "--abbrev=0")
    return (git(root, "rev-list", "-n1", tag) if tag else git(root, "rev-parse", "HEAD")), tag


def source_changes(root, proj, base, src):
    paths = changed(root, base, src)
    out = os.path.relpath(os.path.dirname(proj), root) + "/"
    return None if paths is None else [p for p in paths if not p.startswith(out)]


def snapshot(root, paths):
    """이미 문서에 반영한 미커밋 변경만 기록한다. 삭제된 파일의 값은 None이다."""
    return {p: git(root, "hash-object", "--", p) for p in paths}


def reason(root, proj, key, st, target, tag, since, release=False):
    if since and not (st and st.get("boards")):
        return None
    if st is None or st.get("status") not in DONE:
        return "없음" if st is None else f"상태 {st.get('status')}"
    if any(not os.path.isfile(os.path.join(proj, b["file"])) for b in st.get("boards", [])) or not st.get("boards"):
        return "보드 파일 없음"
    if key == "09":
        if since and (not tag or git(root, "merge-base", "--is-ancestor", target, since) is not None):
            return None
        if not tag and not release:  # 태그 없는 저장소는 커밋마다 HEAD가 바뀐다. 커밋 수 같은 집계는 릴리스 갱신에서만 다시 센다
            return None
        if st.get("commit") != target or st.get("release_tag", tag) != tag:
            return "대상 릴리스 변경"
        return None
    src = sources(root, key, st)
    base = since or st.get("commit")
    if src and base:
        ch = source_changes(root, proj, base, src)
        if ch is None:
            return "기준 커밋을 찾지 못함"
        if not since and st.get("worktree"):
            previous, current = st["worktree"], snapshot(root, ch)
            ch = sorted(p for p in previous.keys() | current.keys()
                        if p not in previous or p not in current or previous[p] != current[p])
        if ch:
            return "근거 경로 변경: " + ", ".join(ch[:3])
    return None


def affected(keys):
    """근거가 바뀐 경우 부분 세트에서도 간접 사용처까지 찾는다."""
    result = set(keys)
    for key, _, _, deps in DOCS:
        if result.intersection(deps):
            result.add(key)
    return result


def review_round(st):
    # 회차 도입 전에 남은 미해결 지적도 새 양식으로만 해제한다.
    return st.get("review_round") or ("pending" if st.get("status") in ("수정 중", "검토 실패", "작성 실패") else None)


def cmd_begin(args):
    state = live(args.out)
    if args.new or not state.get("run"):
        repairs = {k: n for k, n in state.get("run", {}).get("repairs", {}).items()
                   if review_round(state["docs"].get(k, {}))}
        state["run"] = {"id": uuid.uuid4().hex, "repairs": repairs, "closed": []}
        save(args.out, state)
    print(json.dumps({k: state["run"][k] for k in ("id", "repairs", "closed")}, ensure_ascii=False))


def blocked_docs(state):
    return affected(state.get("run", {}).get("closed", []))


def board_digest(proj, file):
    path = Path(proj) / file
    if not path.is_file():
        return None
    # stamp가 바꾸는 메타데이터만 제외한다.
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'<tr><th>문서 버전</th><td data-doc-version>[^<]*</td></tr>', '', text)
    text = re.sub(r'(<td\b[^>]*\bdata-doc-(?:version|status|base)\b[^>]*>)[^<]*(</td>)', r'\1\2', text)
    return hashlib.sha256(text.encode()).hexdigest()


def body_digest(proj, boards):
    fingerprints = [(b["file"], board_digest(proj, b["file"])) for b in boards]
    return hashlib.sha256(json.dumps(fingerprints).encode()).hexdigest()


def source_digest(root, source):
    path, _, location = source.partition(":")
    if path == "기록":
        if not location.strip() or location.strip() in check_consistency.NO_EVIDENCE:
            raise Fail("정확성 원기록 식별자 누락")
        return None
    if path == "git":
        return git(root, "rev-parse", "--verify", "-q", "--end-of-options", location + "^{commit}") or ""
    file = Path(root) / path
    if Path(path).is_absolute() or not file.resolve().is_relative_to(Path(root).resolve()) or not file.is_file():
        return ""
    digest = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def review_record(root, proj, boards, raw):
    try:
        entries = json.loads(raw)
    except (ValueError, TypeError) as e:
        raise Fail("--reviewed에는 보드별 독립 검토 결과 --evidence JSON이 필요하다") from e
    if not isinstance(entries, dict) or set(entries) != {b["file"] for b in boards}:
        raise Fail("--evidence는 해당 문서의 전체 보드와 일치해야 한다")
    for file, row in entries.items():
        if not isinstance(row, dict) or row.get("result") not in ("일치", "미확인 명시"):
            raise Fail(f"정확성 {file} 불일치 또는 판정 누락")
        for field in ("source", "checked"):
            value = row.get(field)
            if not isinstance(value, str) or value.strip() in check_consistency.NO_EVIDENCE or SECRET_RE.search(value):
                raise Fail(f"정확성 {file} {field}에 비밀값 없이 원본과 대조 내용을 적는다")
        digest = board_digest(proj, file)
        if not digest:
            raise Fail(f"정확성 {file} 보드 파일 없음")
        entries[file] = {k: row[k] for k in ("source", "checked", "result")}
        entries[file]["digest"] = digest
        origin = source_digest(root, row["source"])
        if origin == "":
            raise Fail(f"정확성 {file} 근거 파일 또는 Git 기준이 없다")
        entries[file]["origin"] = origin
        if "inputs" in row:
            inputs = row["inputs"]
            if not isinstance(inputs, list) or any(not isinstance(x, str) or not x.strip()
                                                   or SECRET_RE.search(x) for x in inputs):
                raise Fail(f"정확성 {file} inputs는 추가 원본 위치의 배열이어야 한다")
            extra = {x: source_digest(root, x) for x in inputs}
            if "" in extra.values():
                raise Fail(f"정확성 {file} 추가 원본이 없다")
            entries[file]["extra"] = extra
    return entries


def pending_reviews(state, proj, root):
    pending = {}
    origin = functools.lru_cache(None)(source_digest)
    for key, st in state["docs"].items():
        evidence = st.get("evidence", {})
        if (st.get("status") not in DONE or not st.get("reviewed") or not st.get("boards")
                or set(evidence) != {b["file"] for b in st["boards"]}
                or any(r.get("result") not in ("일치", "미확인 명시") or not r.get("source") or not r.get("checked")
                       for r in evidence.values())):
            pending[key] = "독립 검토 미완료"
        elif any(not evidence.get(b["file"], {}).get("digest") or
                 evidence[b["file"]]["digest"] != board_digest(proj, b["file"]) for b in st["boards"]):
            pending[key] = "검토 후 보드 변경"
        elif not state.get("frozen") and any(
                row.get("origin") != origin(root, row["source"]) or
                any(saved != origin(root, name) for name, saved in row.get("extra", {}).items())
                for row in evidence.values()):
            pending[key] = "검토 후 원본 변경"
    if state.get("md_format") and not state.get("frozen"):
        import md_review
        out = Path(proj).parent
        pending.update(md_review.check_many(root, out, state["docs"]))
        for key, st in state["docs"].items():
            path = md_review.source(out, key)
            if key not in pending and (
                    st.get("md_sha") != hashlib.sha256(path.read_bytes()).hexdigest() or
                    st.get("review_sha") != hashlib.sha256((out / "md/reviews" / path.name).read_bytes()).hexdigest()):
                pending[key] = "검토한 Markdown 미발행"
    return pending


def unmapped(root, out, state, base):
    """등록한 근거와 출력 폴더를 제외한 변경. 미커밋 변경의 취소도 비교한다."""
    known = {p for k, st in state["docs"].items() for p in sources(root, k, st)}
    paths = source_changes(root, project_dir(out), base, [])
    if paths is None:
        raise Fail("변경 목록 조회 실패. 기준 커밋 확인 필요")
    # 검사 전용 복사본에서도 저장소 안의 원래 문서 폴더는 변경 대상에서 제외한다.
    original = state["dir"].rstrip("/") + "/"
    return {p: source_digest(root, p) for p in paths if p not in known and not p.startswith(original)}


def screening(root, out, state):
    if not state.get("md_format") and not (state.get("screen_base") and (Path(out) / "md").is_dir()):
        return None
    base = state.get("screen_base") or oldest(root, [s["commit"] for s in state["docs"].values() if s.get("commit")])
    previous = state.get("screen_dirty", {})
    current = unmapped(root, out, state, base)
    files = sorted(p for p in current.keys() | previous.keys()
                   if p not in current or p not in previous or current[p] != previous[p])
    if files:
        digest = hashlib.sha256(json.dumps([base, previous, current], sort_keys=True).encode()).hexdigest()
        return {"files": files, "digest": digest}


def cmd_plan(args):
    state = live(args.out)
    proj = project_dir(args.out)
    target, tag = target_commit(args.root)
    docs = [d for d in DOCS if in_scope(state, d[0]) and (not args.existing or d[0] in state["docs"])]
    ver = cur_version(state)
    why = {}
    if args.only:
        for k in (x.strip() for x in args.only.split(",")):
            if k not in KEYS:
                raise Fail(f"모르는 문서 키: {k}. 가능한 값: {' '.join(KEYS)}")
            if not in_scope(state, k):
                raise Fail(f"범위 밖 문서: {k}. scope가 {state.get('scope')}다")
            why[k] = "지정"
    else:
        if args.since and git(args.root, "rev-parse", "--verify", "-q", args.since + "^{commit}") is None:
            raise Fail(f"커밋을 찾지 못함: {args.since}")
        for k, _, _, deps in docs:  # 웨이브 순서라 근거 문서가 먼저 판정된다
            st = state["docs"].get(k)
            r = "전체 재작성" if args.all else reason(args.root, proj, k, st, target, tag, args.since, args.release)
            up = [d for d in deps if d in why and why[d] != "버전 시작"]
            if up and not r and not state.get("md_format"):
                r = "근거 문서 재작성: " + ", ".join(up)
            if ver and k in VERSION_DOCS and st and st.get("version") != ver:
                # 버전만 바뀌면 전파하지 않는다. 릴리스나 근거 변경이 겹치면 사용처도 갱신한다.
                r = "버전 시작" + (", " + r if r else "")
            if r:
                why[k] = r
    if state.get("md_format") and not args.all:
        # 근거 파일이 바뀌어도 승인이 그대로 검증되는 문서는 다시 쓰지 않는다. 주석만 바뀐 경우 등이다
        import md_review
        moved = [k for k, r in why.items() if r.startswith("근거 경로 변경")]
        valid = set(moved) - md_review.check_many(args.root, args.out, moved).keys()
        why = {k: r for k, r in why.items() if k not in valid}
    blocked = blocked_docs(state)
    why = {k: reason_ for k, reason_ in why.items() if k not in blocked}
    run = state.get("run", {})
    resume = [k for k in why if k in run.get("submitted", {})
              and state["docs"][k].get("status") == "검토 중" and state["docs"][k].get("boards")]
    if state.get("md_format"):
        # 상위 승인 전에는 사용처의 검토를 예약하지 않는다. 재승인 후 실제로 달라진 입력만 대조한다.
        import md_review
        issues = md_review.check_many(args.root, args.out, state["docs"])
        pending = {k for k in issues if not set(md_review.DEPS[k]).intersection(issues)}
        if issues.keys() - {NEEDS}:
            pending.discard(NEEDS)
        recheck = pending
    else:
        pending = pending_reviews(state, proj, args.root)
        recheck = affected(why if args.only else pending)
    second = set(why) | {k for k, _, _, _ in docs if k in recheck and state["docs"].get(k, {}).get("boards")}
    written = set(why) | {k for k, s in state["docs"].items() if s.get("boards")}  # 한 번도 안 쓴 문서는 2차에 넣지 않는다
    if why and not state.get("md_format"):
        second |= {"00"} & written  # ID 형식 예시와 작성 상태가 바뀐다
    second -= blocked
    for k in resume:
        del why[k]
    waves = lambda keys: [[w, [k for k, _, ww, _ in DOCS if ww == w and k in keys]] for w in range(1, 14)]
    base = args.since or oldest(args.root, [s["commit"] for k, s in state["docs"].items() if s.get("commit") and in_scope(state, k)])
    outdir = os.path.relpath(args.out, args.root).replace(os.sep, "/") + "/"
    files = [f for f in (changed(args.root, base) or []) if not f.startswith(outdir)] if base else []  # 산출물 자신은 뺀다
    if not args.since:  # 이미 반영했던 변경을 되돌렸으면 git diff에서 사라져도 다시 확인한다.
        files = sorted(set(files).union(*(state["docs"].get(k, {}).get("worktree", {}) for k in why)))
    out = {"target_commit": target, "target_tag": tag, "head": git(args.root, "rev-parse", "HEAD"), "scope": state.get("scope"),
           "version": ver, "since": state.get("since"), "since_tag": state.get("since_tag"),
           "pass1": [w for w in waves(why) if w[1]], "pass2": [w for w in waves(second) if w[1]], "why": why,
           "resume": resume, "blocked": sorted(blocked.intersection({d[0] for d in docs} | state["docs"].keys())),
           "needs": not blocked and (NEEDS in pending or needs_pending(state, proj) or ("00" in why and "00" not in state["docs"])),
           "base_commit": base, "changed_files": files}
    screen = screening(args.root, args.out, state)
    if screen:
        out["screen"] = screen
        if args.files_out:
            first = screen.pop("files")
            screen["first_count"] = len(first)
            files = first + sorted(set(files) - set(first))
            out["changed_files"] = files
    if args.files_out:
        try:
            Path(args.files_out).write_text(json.dumps(out.pop("changed_files"), ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            raise Fail(f"변경 목록을 쓸 수 없다: {e}") from e
        out["changed_count"] = len(files)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"PLAN {len(why)} pass2={len(second)}")


def needs_pending(state, proj):
    docs = state["docs"]
    if "00" not in docs and NEEDS not in docs:
        return False
    info = docs.get(NEEDS, {})
    return (info.get("status") not in DONE or info.get("pending", False) or not info.get("boards")
            or any(not os.path.isfile(os.path.join(proj, b["file"])) for b in info["boards"]))


def oldest(root, commits):
    """기준 커밋 가운데 HEAD에서 가장 먼 것. 찾지 못하는 커밋은 뺀다."""
    dist = {c: git(root, "rev-list", "--count", f"{c}..HEAD") for c in set(commits)}
    dist = {c: int(n) for c, n in dist.items() if n is not None}
    return max(dist, key=dist.get) if dist else None


def read_result(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Fail(f"결과 파일을 읽을 수 없다: {e}") from e
    if not isinstance(data, dict):
        raise Fail("결과는 JSON 객체여야 한다")
    return data


def cmd_record(args):
    state = live(args.out)
    if state.get("md_format") and (args.reviewed or args.boards or args.writer_result):
        raise Fail("Markdown 세트는 PD approve와 PD build로만 승인하고 발행한다")
    if args.doc not in KEYS + [NEEDS]:
        raise Fail(f"모르는 문서 키: {args.doc}")
    run = state.get("run")
    blocked = blocked_docs(state)
    if args.doc in blocked or (blocked and args.doc == NEEDS):
        raise Fail(f"{args.doc} 이번 실행에서 실패 또는 상위 문서 대기")
    exhausted = False
    if run and args.status == "수정 중":
        if not args.note or not args.note.strip() or args.writer_result or args.boards or args.reviewed:
            raise Fail("수정 전에 --note로 남은 지적을 기록한다")
        count = run["repairs"].get(args.doc, 0)
        if count >= 2:
            args.status = "검토 실패"
            exhausted = True
        else:
            run["repairs"][args.doc] = count + 1
    if run and args.status in ("검토 실패", "작성 실패"):
        run["closed"].append(args.doc)
    st = state["docs"].setdefault(args.doc, {"boards": [], "sources": []})
    if args.status in ("수정 중", "검토 실패", "작성 실패"):
        st["review_round"] = uuid.uuid4().hex
    if args.writer_result:
        result = read_result(args.writer_result)
        if (args.boards is not None or args.sources is not None or result.get("doc") != args.doc
                or result.get("error") or result.get("unchanged")):
            raise Fail("작성 결과의 문서 번호, 상태와 중복 인자를 확인한다")
        boards = result.get("boards")
        if not isinstance(boards, list) or not boards or any(
                not isinstance(b, dict) or not isinstance(b.get("file"), str) or not b.get("title") for b in boards):
            raise Fail("작성 결과에 전체 보드와 제목이 필요하다")
        names = {b["file"] for b in boards}
        if len(names) != len(boards) or any(b["file"] not in names for b in st["boards"]):
            raise Fail("중복 또는 빠진 보드가 있다. 의도한 삭제는 목록 확인 후 --boards로 기록한다")
        if any(b["file"] in names for k, d in state["docs"].items() if k != args.doc for b in d["boards"]):
            raise Fail("다른 문서의 보드를 등록할 수 없다")
        if any(not (Path(project_dir(args.out)) / name).is_file() for name in names):
            raise Fail("작성 결과의 보드 파일이 없다")
        args.boards = json.dumps(boards)
        if args.doc != NEEDS:
            if not isinstance(result.get("sources"), list):
                raise Fail("작성 결과에 sources 배열이 필요하다")
            args.sources = json.dumps(result["sources"])
    current_list = args.boards == "current"
    if current_list:
        if not st["boards"]:
            raise Fail("기존 보드 목록이 없다")
        args.boards = json.dumps(st["boards"])
    if args.evidence_file:
        if args.evidence is not None:
            raise Fail("--evidence와 --evidence-file은 함께 쓸 수 없다")
        args.evidence = json.dumps(read_result(args.evidence_file))
    previous = st.copy()
    proj = project_dir(args.out)
    was_adopted = st.get("status") == "기존"
    st["page"] = args.page or (st.get("page") if was_adopted else None) or page_id(args.doc)
    st["status"] = args.status
    if args.commit:
        if st.get("commit") and st.get("boards"):  # written이 없던 상태 파일의 작성 기준을 보존한다
            st.setdefault("written", st["commit"])
        st["commit"] = args.commit
        if args.doc == "09":
            st["release_tag"] = target_commit(args.root)[1]
    if args.sources is not None:
        st["sources"] = parse_sources(args.sources)
    if args.commit and args.doc not in ("09", NEEDS):
        src = sources(args.root, args.doc, st)
        paths = source_changes(args.root, project_dir(args.out), args.commit, src) if src else []
        if paths:
            st["worktree"] = snapshot(args.root, paths)
        else:
            st.pop("worktree", None)
    new = json.loads(args.boards) if args.boards is not None else st["boards"]
    if args.evidence is not None and not args.reviewed:
        raise Fail("--evidence는 --reviewed와 함께 쓴다")
    if args.reviewed and (not new or args.status not in DONE):
        raise Fail("--reviewed는 보드가 있고 검토에 통과한 문서에만 쓴다")
    if args.boards is not None:
        for b in new:
            if not re.match(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*\.dc\.html$", b["file"]):
                raise Fail(f"보드 파일 이름 규칙 위반: {b['file']}")
    if run and new and args.status not in ("수정 중", "검토 실패", "작성 실패"):
        submitted = run.setdefault("submitted", {})
        bodies = run.setdefault("bodies", {})
        attempt = run["repairs"].get(args.doc, 0)
        digest = body_digest(proj, new)
        if (args.boards is not None and not current_list) or bodies.get(args.doc) != digest:
            if submitted.get(args.doc) == attempt:
                raise Fail(f"{args.doc} 결과가 이미 등록됐다. 재수정 전에 수정 중으로 기록한다")
            submitted[args.doc] = attempt
            bodies[args.doc] = digest
    evidence = None
    if args.reviewed:
        blocked = [k for k in pending_reviews(state, proj, args.root) if k != args.doc and args.doc in affected([k])]
        if blocked:
            raise Fail("상위 문서부터 검토한다: " + ", ".join(blocked))
        evidence = review_record(args.root, proj, new, args.evidence)
    basis_changed = any(previous.get(k) != st.get(k) for k in ("commit", "worktree", "sources", "release_tag"))
    prior = previous.get("evidence", {})
    same_review = evidence == prior
    if args.same_facts:
        if not args.reviewed:
            raise Fail("--same-facts는 독립 검토 후에만 쓴다")
        # 추가 근거 목록이 없거나 외부 기록이면 문구 변경도 재검토한다.
        same_review = same_review or (
            not basis_changed and set(prior) == set(evidence) and
            all("extra" in row and row["origin"] and all(row["extra"].values())
                and dict(prior[file], checked=row["checked"]) == row for file, row in evidence.items()))
    if (args.reviewed and previous.get("reviewed") and same_review and not basis_changed
            and new == previous["boards"] and previous.get("page") == st["page"]
            and (not args.commit or args.commit == previous.get("written"))
            and (not cur_version(state) or previous.get("version") == cur_version(state))):
        args.boards = None
    invalidate = args.boards is not None or args.status not in DONE or (basis_changed and not args.reviewed)
    if invalidate or (args.reviewed and not same_review):
        for k in affected([args.doc]) & state["docs"].keys():
            item = state["docs"][k]
            item["reviewed"] = False
            if not state.get("md_format"):
                item.pop("evidence", None)
    if args.boards is not None:
        for old in st.get("boards", []):  # 다시 쓰면서 줄어든 보드는 파일도 지운다. canvas가 목록에서 뺀다
            p = os.path.join(proj, old["file"])
            if not was_adopted and old["file"] not in {b["file"] for b in new} and os.path.isfile(p):  # 사람이 만든 보드는 지우지 않는다
                os.remove(p)
        st["boards"] = new
        if args.doc == NEEDS:
            st.pop("pending", None)
        elif NEEDS in state["docs"]:
            state["docs"][NEEDS]["pending"] = True
    if args.reviewed:
        st["reviewed"] = True
        st.pop("review_round", None)
        st["evidence"] = evidence
        st.pop("note", None)
    if args.note is not None:  # --note 없이 기록하면 남은 지적 요약을 지우지 않는다
        st["note"] = args.note
    if args.boards is not None and args.commit:
        st["written"] = args.commit
    # 버전은 내용을 쓸 때만 오른다. 영향 없음으로 기준 커밋만 올리는 기록은 문서 버전을 바꾸지 않는다
    if args.version or (args.boards is not None and cur_version(state)):
        st["version"] = args.version or cur_version(state)
    save(args.out, state)
    if exhausted:
        raise Fail(f"{args.doc} 수정 2회 소진, 검토 실패로 종료")
    print(f"RECORD OK {args.doc} {args.status}")


def parse_sources(raw):
    """JSON 배열이면 그대로, 아니면 쉼표 목록. "git log (a..b, v1.2.0)"처럼 쉼표가 든 근거는 JSON 배열로 넘긴다."""
    raw = raw.strip()
    if raw.startswith("["):
        try:
            val = json.loads(raw)
        except json.JSONDecodeError as e:
            raise Fail("--sources JSON 배열 형식 오류: " + e.msg) from e
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            raise Fail("--sources JSON은 문자열 배열이어야 한다")
        return [x.strip() for x in val if x.strip()]
    parts = [x.strip() for x in raw.split(",") if x.strip()]
    if any(x.count("(") != x.count(")") for x in parts):
        raise Fail("--sources의 괄호 안에 쉼표가 있다. JSON 배열로 넘긴다")
    return parts


def base_label(root, sha):
    """그 커밋을 가리키는 태그, 없으면 커밋 7자리."""
    if not sha:
        return "기록 없음"
    return git(root, "describe", "--tags", "--exact-match", sha) or sha[:7]


def cmd_canvas(args, created=None):
    state = live(args.out)
    proj = project_dir(args.out)
    path = os.path.join(proj, "canvas.json")
    try:
        with open(path, encoding="utf-8") as f:
            canvas = json.load(f)
    except FileNotFoundError:
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        canvas = {"v": 3, "createdOnFiles": created or {"v": 1, "at": now}, "title": args.title or "프로젝트 문서",
                  "launch": {"view": "canvas", "page": page_id("00")}, "pages": [], "boards": {}, "order": [],
                  "notes": {}, "designSystems": []}
    boards, order = canvas.setdefault("boards", {}), canvas.setdefault("order", [])
    have = {p["id"] for p in canvas.setdefault("pages", [])}
    for key in KEYS + [NEEDS]:
        st = state["docs"].get(key)
        if not st or st.get("status") == "기존" or not st.get("boards"):
            continue  # "기존"은 사람이 만든 페이지를 그대로 쓰는 문서라 자리를 건드리지 않는다
        pid = st["page"]
        if pid not in have:
            canvas["pages"].append({"id": pid, "name": page_name(key)})
            have.add(pid)
        keep = {b["file"] for b in st["boards"]}
        for f in [f for f, e in boards.items() if e.get("page") == pid and f not in keep and not e.get("locked")]:
            del boards[f]
            if f in order:
                order.remove(f)
        x = 0
        for b in st["boards"]:
            e = boards.setdefault(b["file"], {})
            if not e.get("locked"):
                e.update({"x": x, "y": 0, "w": b.get("w", 1280), "h": b["h"], "title": b["title"], "page": pid})
            if b["file"] not in order:
                order.append(b["file"])
            x += b.get("w", 1280) + GAP
    rank = {page_id(k): i for i, k in enumerate(ORDER)}  # 우리 페이지는 문서 번호 순서, 사람이 만든 페이지는 그 앞에 그대로
    canvas["pages"].sort(key=lambda p: rank.get(p["id"], -1))
    if canvas["pages"] and canvas.get("launch", {}).get("page") not in have:
        canvas.setdefault("launch", {})["page"] = canvas["pages"][0]["id"]
    if len(canvas["pages"]) > 40:  # 로컬 파일은 그대로 쓰고, 캔버스에 올릴 때 막히는 것만 알린다
        print(f"WARN 캔버스 페이지가 40개를 넘는다: {len(canvas['pages'])}. Design 캔버스에 올리려면 페이지를 줄인다")
    os.makedirs(proj, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(canvas, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"CANVAS OK boards={len(boards)} pages={len(canvas['pages'])}")


def add_version_row(text):
    """버전 없이 쓰던 첫 보드의 표준 머리 표에만 문서 버전 행을 넣는다."""
    table = re.search(r"<table\b[^>]*>(.*?)</table>", text, re.S)
    if not table:
        return text
    rows = list(re.finditer(r"<tr\b[^>]*>\s*<t[hd]\b[^>]*>\s*([^<]+?)\s*</t[hd]>", table.group(1)))
    if rows and rows[0].group(1) == "항목":
        rows = rows[1:]
    labels = [r.group(1) for r in rows]
    # 09는 릴리스 정보 자체가 본문이라 머리 표에 문서 번호만 있다.
    if labels not in (["문서 번호"], ["문서 번호", "기준 릴리스 태그", "기준 커밋", "근거 문서", "사용처"]):
        return text
    end = table.group(1).find("</tr>", rows[0].end())
    if end < 0:
        return text
    pos = table.start(1) + end + len("</tr>")
    return text[:pos] + "<tr><th>문서 버전</th><td data-doc-version></td></tr>" + text[pos:]


def cmd_stamp(args):
    state = live(args.out)
    proj = project_dir(args.out)
    ver = cur_version(state)
    pending = affected(pending_reviews(state, proj, args.root))
    map_files = {b["file"] for b in state["docs"].get("00", {}).get("boards", [])}
    owner = {b["file"]: d for d in state["docs"].values() for b in d.get("boards", [])}  # 보드 파일 -> 그 문서 기록
    files = set(owner) if ver else map_files
    n = nv = 0
    labels = {}

    def put_base(m):
        st = state["docs"].get(m.group(2), {})
        sha = st.get("written") or st.get("commit")
        if sha not in labels:
            labels[sha] = base_label(args.root, sha)
        return m.group(1) + labels[sha] + m.group(4)

    for file in sorted(files):
        p = os.path.join(proj, file)
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8") as f:
            text = f.read()

        def put(m):
            nonlocal n
            n += 1
            st = state["docs"].get(m.group(2), {})
            status = st.get("status", "미작성")
            label = "자동 검토 통과" if status == "자체 승인" else status
            if status in DONE and m.group(2) in pending:
                label = "2차 검토 대기"
            if st.get("note"):
                label += f": {st['note']}"
            return m.group(1) + label + m.group(4)

        def put_ver(m):
            nonlocal nv
            nv += 1
            return m.group(1) + (owner.get(file, {}).get("version") or ver) + m.group(3)

        new = text
        if file in map_files:
            new = re.sub(r'(<td\b[^>]*\bdata-doc-status="([^"]+)"[^>]*>)(.*?)(</td>)', put, new, flags=re.S)
            new = re.sub(r'(<td\b[^>]*\bdata-doc-base="([^"]+)"[^>]*>)(.*?)(</td>)', put_base, new, flags=re.S)
        if ver:
            if file == owner[file]["boards"][0]["file"] and "data-doc-version" not in new:
                new = add_version_row(new)
            new = re.sub(r'(<td\b[^>]*\bdata-doc-version\b[^>]*>)(.*?)(</td>)', put_ver, new, flags=re.S)
        if new != text:
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
    if map_files and not n:
        raise Fail("00 문서 맵에 data-doc-status 칸이 없다")
    print((f"STAMP OK cells={n}" if map_files else "STAMP SKIP 00 없음") + (f" versions={nv}" if ver else ""))


def id_owner(text):
    """ID 형식에 맞으면 그 소유 문서 키."""
    # 문서 번호(00) 형식은 접두어가 자유라 DEP-V01 같은 다른 형식과도 맞는다. 다른 문서 형식을 먼저 본다
    for k, pats in sorted(ID_FMT.items(), key=lambda kv: kv[0] == "00"):
        if pats and any(re.fullmatch(p, text) for p in pats):
            return k
    return None


class Node:
    def __init__(self, tag, attrs):
        self.tag, self.attrs, self.kids = tag, attrs, []  # kids: Node 또는 글자가 있는 텍스트 자리 "text"


class Scan(HTMLParser):
    SKIP = {"code", "script", "style", "helmet"}  # <code>는 코드 문구를 그대로 옮긴 곳이라 괄호와 문장 검사에서 뺀다
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__()
        self.ids, self.links, self.texts, self.n, self.desc, self.screens = [], [], [], [], [], set()
        self.link, self.skip = None, 0
        self.unowned = set()
        self.unlinked = set()
        self.titles, self.heading = [], None
        self.json_examples, self.example = [], None
        self.term_labels = set()
        self.diagrams = []
        self.captures, self.redirects = set(), set()
        self.tree = Node("#root", {})
        self.stack = [self.tree]

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.handle_endtag(tag)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        node = Node(tag, a)
        self.stack[-1].kids.append(node)
        if tag not in self.VOID:
            self.stack.append(node)
        if a.get("id") and tag != "marker":  # 화살촉 ID는 아래에서 같은 SVG 안의 참조와만 대조한다
            self.ids.append(a["id"])
        if tag == "span" and a.get("data-unowned") and a.get("data-ref") and not self.skip:
            self.unlinked.add((a["data-unowned"], a["data-ref"]))
        if tag == "code" and "data-json" in a:
            self.example = []
        if tag == "h1":
            self.heading = []
        if tag == "svg":
            self.diagrams.append({"markers": set(), "refs": set(), "nodes": 0,
                                  "overview": a.get("data-erd-overview") == "07"})
        if self.diagrams and tag in ("path", "line", "polyline", "marker", "rect", "ellipse", "circle", "polygon"):
            diagram = self.diagrams[-1]
            if tag == "marker" and a.get("id"):
                diagram["markers"].add(a["id"])
            if "data-node" in a:
                diagram["nodes"] += 1
            for attr in ("marker-start", "marker-end"):
                m = re.fullmatch(r"url\(#([^)]+)\)", a.get(attr) or "")
                if m:
                    diagram["refs"].add(m[1])
        if a.get("data-n"):
            self.n.append(a["data-n"])
        if a.get("data-desc"):
            self.desc.append(a["data-desc"])
        if a.get("data-screen"):
            self.screens.add(a["data-screen"])
        if tag == "img" and a.get("data-screen") and (a.get("src") or "").startswith("data:image/png;base64,"):
            self.captures.add(a["data-screen"])
        if a.get("data-redirect"):
            self.redirects.add(a["data-redirect"])
        if tag == "a":
            self.link = [a.get("href") or "", ""]
        if tag in self.SKIP:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag == "code" and self.example is not None:
            self.json_examples.append("".join(self.example))
            self.example = None
        if tag == "h1" and self.heading is not None:
            self.titles.append(" ".join("".join(self.heading).split()))
            self.heading = None
        if tag == "a" and self.link is not None:
            self.links.append(tuple(self.link))
            self.link = None
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        for i in range(len(self.stack) - 1, 0, -1):  # 닫는 태그가 빠진 요소가 있어도 짝이 맞는 곳까지 닫는다
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, d):
        if self.example is not None:
            self.example.append(d)
        if self.heading is not None:
            self.heading.append(d)
        if d.strip():
            if self.stack[-1].attrs.get("data-unowned"):
                self.unowned.add(d.strip())
            self.stack[-1].kids.append("text")
        if self.link is not None:
            self.link[1] += d
        if not self.skip and d.strip():
            # 04의 화면 문구는 와이어프레임과 설명의 레이블에 반복된다.
            ui = any(node.attrs.get("class") == "sb-wire" or
                     (node.attrs.get("class") == "sb-notes" and self.stack[-1].tag == "strong")
                     for node in self.stack)
            if self.stack[-1].tag == "td" and len(self.stack[-2].kids) == 2:
                first = self.stack[-2].kids[0]
                if isinstance(first, Node) and any(isinstance(n, Node) and n.attrs.get("id", "").startswith("TERM-")
                                                   for n in first.kids):
                    self.term_labels.add(len(self.texts))
            self.texts.append((d.strip(), ui))


def loose_p(node):
    return isinstance(node, Node) and node.tag == "p" and "data-note" not in node.attrs


def is_svg(node):
    """다이어그램 svg, 또는 svg 하나만 감싼 요소."""
    if not isinstance(node, Node):
        return False
    return node.tag == "svg" or (len(node.kids) == 1 and isinstance(node.kids[0], Node) and node.kids[0].tag == "svg")


def captions(tree):
    """제목 바로 뒤의 부제 단락과 다이어그램 앞뒤 설명 단락. data-note가 있는 p는 각주라 뺀다."""
    out, todo = [], [tree]
    while todo:
        kids = todo.pop().kids
        for i, k in enumerate(kids):
            if not isinstance(k, Node):
                continue
            todo.append(k)
            nxt = kids[i + 1] if i + 1 < len(kids) else None
            prv = kids[i - 1] if i else None
            if k.tag in ("h1", "h2") and loose_p(nxt):
                out.append(("부제", k.tag))
            if is_svg(k) and loose_p(prv):
                out.append(("그림설명", "앞"))
            if is_svg(k) and loose_p(nxt):
                out.append(("그림설명", "뒤"))
    return out


def scan(path):
    sc = Scan()
    with open(path, encoding="utf-8") as f:
        raw = f.read()
    sc.feed(raw)
    return sc, raw


def env_secrets(root):
    """레포의 실제 .env 값. 이 값이 보드에 나오면 시크릿 유출이다."""
    vals = set()
    for p in glob.glob(os.path.join(root, ".env*")) + glob.glob(os.path.join(root, "*", ".env*")):
        if re.search(r"\.(example|sample|template|dist)$", p) or not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = re.match(r"\s*(?:export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=\s*[\"']?([^\"'\n#]+)", line)
                if m and len(m.group(1).strip()) >= 8:
                    vals.add(m.group(1).strip())
    return vals


def secret_scan_text(raw):
    """검증된 PNG는 Base64로 인한 오탐을 피하고 원본 바이트에서 비밀값을 찾는다."""
    def decode(match):
        try:
            data = base64.b64decode(match[1], validate=True)
            png_size(data)
        except ValueError:
            return match[0]
        return 'src="' + data.decode("utf-8", errors="replace") + '"'

    return re.sub(r'src="data:image/png;base64,([A-Za-z0-9+/=]+)"', decode, raw)


def cmd_check(args):
    return check_doc(args, live(args.out), scan, final=False)


def reject_json_constant(value):
    raise ValueError(f"JSON에 쓸 수 없는 값 {value}")


def board_problems(key, file, sc, raw, secrets):
    """작성 중인 문서와 최종 발행본에 동일하게 적용하는 보드 내부 검사."""
    probs = []
    scan_text = secret_scan_text(raw) if key == "05" else raw
    # HTML에서 예시 값 <...>의 시작 기호만 복원한다. 실제 키 패턴과 .env 대조는 유지한다.
    example = re.sub(r"""([=:]\s*["']?)&lt;(?=[^<>&\n]+&gt;(?:[\s"',;<]|$))""", r"\1<", scan_text)
    if SECRET_RE.search(example):
        probs.append(f"FAIL 시크릿 {file} 시크릿처럼 보이는 값")
    if any(v in raw for v in secrets | {escape(v) for v in secrets}) or (
            scan_text is not raw and any(v in scan_text for v in secrets)):
        probs.append(f"FAIL 시크릿 {file} .env의 실제 값이 들어 있다")
    sensitive = bool(probs)

    def bad(rule, detail):
        if sensitive:
            detail = "시크릿 제거 후 세부 내용 확인"
        probs.append(f"FAIL {rule} {file} {detail[:160]}")

    for index, example in enumerate(sc.json_examples, 1):
        try:
            json.loads(example, parse_constant=reject_json_constant)
        except ValueError as e:
            bad("JSON예시", f"{index}번째 JSON 본문을 해석할 수 없다. {e}")
    for diagram in sc.diagrams:
        for name in sorted(diagram["refs"] - diagram["markers"]):
            bad("화살촉", f"{name} 정의가 같은 SVG에 없다")
        if diagram["nodes"] > 12 and not (key == "07" and diagram["overview"]):
            bad("도식", "노드가 12개를 넘는다. 흐름을 나눈다")
    for index, (t, literal) in enumerate(sc.texts):
        ui = key == "04" and literal
        if t in REF_LABELS and not (ui and t == "출처"):
            bad("코드위치", f"\"{t}\" 칸이나 행을 쓰지 않는다. 코드는 내용을 확인하는 근거로만 쓴다")
        if not ui and key not in ("00", "needs") and "미작성" in t:
            bad("공식문서", f"'미작성' 글자를 칸에 적지 않는다. 아직 없는 소유 문서의 항목은 이름을 <span data-unowned=\"키\">로 감싼다: {t[:60]}")
        term = key == "01" and index in sc.term_labels and t == "확인 필요"
        if not ui and not term and key != "needs" and PROCESS_RE.search(t):
            bad("공식문서", f"작성 과정의 사정을 적지 않는다. 값이 없으면 기록 없음, 해당 없음, 미정 중 하나로: {t[:60]}")
        if not ui and ((t in NOISE_LABELS and not (t == "수행자" and key in EXEC_DOCS))
                       or (t in ISSUE_LABELS and key not in ISSUE_DOCS)):
            bad("가독성", f"\"{t}\" 칸은 사람이 읽어도 알 수 없는 내부 매핑이라 쓰지 않는다")
        for m in CODE_PATH_RE.finditer(t):
            if key not in OPS_DOCS or "src/" in m.group(0):
                bad("코드위치", f"코드 경로나 파일 이름 {m.group(0)}을 쓰지 않는다")
        m = re.search(r"\([^()]*[가-힣][^()]*\)", t)
        if m:
            bad("괄호", f"괄호 부연: {m.group(0)}. 코드 문구를 그대로 옮긴 것이면 <code>로 감싼다")
        if len(re.findall(r"[가-힣][.!?](?=\s|$)", t)) >= 2:
            bad("서술형", f"한 칸에 문장이 둘 이상이다. 한 줄에 한 가지만 쓰거나 행과 목록으로 나눈다: {t}")
    for rule, where_ in captions(sc.tree):
        if rule == "부제":
            bad("부제", f"{where_} 바로 뒤에 설명 단락 <p>를 두지 않는다. 각주가 꼭 필요하면 data-note를 붙인다")
        else:
            bad("그림설명", f"다이어그램 {where_}에 설명 단락 <p>를 두지 않는다. 꼭 필요한 설명은 아래 짧은 표로 뺀다")
    if key == "04" and sorted(sc.n) != sorted(sc.desc):
        bad("번호짝", f"와이어프레임 번호 data-n {sorted(sc.n)}와 화면 설명 번호 data-desc {sorted(sc.desc)}가 다르다")
    return probs


def check_doc(args, state, read, final):
    proj = project_dir(args.out)
    key = args.doc
    st = dict(state["docs"].get(key) or {})
    if args.files:  # 작성 서브에이전트가 상태에 기록되기 전에 자기 보드를 검사할 때
        st["boards"] = [{"file": f.strip()} for f in args.files.split(",") if f.strip()]
    if not st.get("boards"):
        raise Fail(f"상태 파일에 {key}의 보드가 없다. record --boards 먼저, 또는 --files")
    slug = {re.sub(r"[^A-Za-z0-9_-]", "-", b["file"][: -len(".dc.html")]): b["file"]
            for d in list(state["docs"].values()) + [st] for b in d.get("boards", [])}
    pages = {d["page"] for d in state["docs"].values() if d.get("boards")}
    if not final:
        pages.add(page_id(NEEDS))  # 00을 먼저 쓰고 needs를 마지막에 쓴다
    prev = set()
    if args.prev and os.path.isfile(args.prev):
        with open(args.prev, encoding="utf-8") as f:
            prev = set(re.findall(r'id="([^"]*)"', f.read()))
    secrets = env_secrets(args.root)
    probs, mine = [], set()
    where = {}  # 모든 문서 보드의 id와 그 파일. RAW ID 링크도 대상 보드에 실제로 있는지 본다
    for d in state["docs"].values():
        for b in d.get("boards", []):
            p = os.path.join(proj, b["file"])
            if os.path.isfile(p) and b not in st["boards"]:
                for i in read(p)[0].ids:
                    where.setdefault(i, set()).add(b["file"])
    prefixes = {re.match(r"[A-Z]+", p_).group(0).lower() for k_, ps in ID_FMT.items() if k_ != "00" for p_ in ps}

    def bad(rule, file, detail):
        probs.append(f"FAIL {rule} {file} {detail[:160]}")

    for position, b in enumerate(st["boards"], 1):
        path = os.path.join(proj, b["file"])
        if not os.path.isfile(path):
            bad("파일", b["file"], "보드 파일이 없다")
            continue
        sc, raw = read(path)
        mine.update(sc.ids)
        probs.extend(board_problems(key, b["file"], sc, raw, secrets))
        if final:
            title = " ".join(b.get("title", "").split())
            number = re.search(r"\b\d+/\d+\b", title)
            if key != NEEDS and number and st.get("status") != "기존":
                if sc.titles != [title]:
                    bad("제목", b["file"], f"보드 제목과 h1이 다르다. 기준 {title}")
                if number[0] != f"{position}/{len(st['boards'])}":
                    bad("순서", b["file"], f"보드 순서와 제목 번호가 다르다. {number[0]}")
            for owner, ref in sorted(sc.unlinked):
                if (ref == "page" and state["docs"].get(owner, {}).get("boards")) or ref in where:
                    bad("링크", b["file"], f"{owner}의 {ref} 참조를 소유 문서와 대조해 연결한다")
            for text in sorted(sc.unowned.difference(where)):
                print(f"REVIEW 미연결 {b['file']} {text}")
            for ident in sorted(sc.unowned.intersection(where)):
                bad("링크", b["file"], f"{ident} 정의가 있다. 소유 보드로 연결한다")
        for i in sc.ids:
            owner = id_owner(i)
            if key == "10" and owner == "00" and i not in where:
                continue  # 이슈 번호도 SHOP-12처럼 문서 번호 형식과 겹칠 수 있다
            if owner and owner != key and i not in prev:
                bad("남의ID", b["file"], f'id="{i}"는 {owner}가 소유한 형식이다. 참조는 링크로만 한다')
            elif i[:1].islower() and i.split("-")[0] in prefixes:  # 직전 버전에 있었어도 통과시키지 않는다
                bad("남의ID", b["file"], f'id="{i}"는 다른 문서 ID를 대신하는 보조 앵커로 보인다. 소유 문서의 ID를 링크하거나 이름을 data-unowned span으로 감싼다')
            elif key not in RAW and not owner and i not in prev and not i[:1].islower():
                bad("ID형식", b["file"], f'id="{i}"가 {key}의 형식 {ID_FMT[key]}에 맞지 않는다. 보조 앵커는 소문자로 시작한다')
        for href, text in sc.links:
            frag = href.split("#", 1)[1] if "#" in href else ""
            tok = (text.split() or [""])[0]
            external = re.match(r"https?://", href)
            if not href or (external and not frag):
                continue
            if (not href.startswith("#") and not external) or (href.startswith("#") and not frag.startswith(("artboard-", "page-"))):
                bad("링크", b["file"], f"{text.strip()} 링크는 조각 링크 #artboard-<보드>나 #page-<페이지>만 쓴다: {href}")
            elif frag.startswith("artboard-"):
                target = slug.get(frag[len("artboard-"):])
                if not target or not os.path.isfile(os.path.join(proj, target)):
                    bad("링크", b["file"], f"{text.strip()} 링크의 보드가 없다: #{frag}")
                    continue
                owner = id_owner(tok)
                if owner != "00" and (owner or tok in where) and tok not in read(os.path.join(proj, target))[0].ids:
                    bad("링크", b["file"], f"{tok} 링크가 가리키는 {target}에 id=\"{tok}\"가 없다")
            elif frag.startswith("page-") and frag[len("page-"):] not in pages:
                bad("링크", b["file"], f"{text.strip()} 링크의 페이지가 아직 없다: #{frag}. 없는 문서는 링크 없이 이름을 data-unowned span으로 감싼다")
    # 체크포인트 전 이력은 동결본에서만 유지한다. 현재 버전의 기록과 DoD ID는 계속 검사한다.
    if prev - mine and key in VERSION_DOCS & RAW and state.get("versions"):
        frozen = os.path.join(args.out, state["versions"][-1]["dir"])
        for b in load(frozen)["docs"].get(key, {}).get("boards", []):
            old = os.path.join(project_dir(frozen), b["file"])
            if os.path.isfile(old):
                prev.difference_update(i for i in read(old)[0].ids if id_owner(i) != key)
    for i in sorted(prev - mine):
        if id_owner(i) in (key, None) and not i[:1].islower():
            bad("ID변경", "-", f"직전 버전의 ID {i}가 사라졌다. 코드에서 없어졌으면 ID를 남기고 상태를 삭제됨으로 적는다")
    if key == "05":
        scr = set()
        for b in state["docs"].get("04", {}).get("boards", []):
            p = os.path.join(proj, b["file"])
            if os.path.isfile(p):
                scr.update(i for i in read(p)[0].ids if id_owner(i) == "04")
        have, redirects = set(), set()
        for b in st["boards"]:
            p = os.path.join(proj, b["file"])
            if os.path.isfile(p):
                have |= read(p)[0].captures
                redirects |= read(p)[0].redirects
        for s_ in sorted(scr - have - redirects):
            bad("시안누락", "-", f"04의 화면 {s_}에 data-screen=\"{s_}\"인 시안 보드가 없다")
        print(f"시안 {len(scr & have)}/{len(scr - redirects)} 화면 없는 이동 {len(redirects)}")
    if not final:
        current = dict(state, docs={**state["docs"], key: st})
        probs.extend(check_consistency.problems(args.out, current, key))
    for line in probs:
        print(line)
    if probs or not final:
        print(f"CHECK {'FAIL' if probs else 'PASS'} {key} problems={len(probs)}")
    return 1 if probs else 0


def cmd_verify(args):
    """작성 중에는 미뤘던 검사를 실제로 발행할 세트 전체에 적용한다."""
    state = load(args.out)
    errors = []
    if not state["docs"]:
        raise Fail("검사할 문서가 없다")
    if state.get("md_format") and not state.get("frozen") and screening(args.root, args.out, state):
        errors.append("FAIL 미분류 변경. DS plan의 screen 확인 필요")
    inventory = None
    if args.complete and not args.inventory and state["docs"].keys() & check_coverage.COLUMNS.keys():
        errors.append("FAIL 조사목록 전체 검증에는 --inventory가 필요하다")
    if args.inventory:
        try:
            with open(args.inventory, encoding="utf-8") as f:
                inventory = json.load(f)
        except (ValueError, OSError) as e:
            raise Fail(f"조사 목록 읽기 실패: {e}") from e
        if not isinstance(inventory, dict):
            raise Fail("조사 목록은 문서 키와 항목 배열이 있는 객체여야 한다")
        if args.complete:
            for key in sorted(check_coverage.COLUMNS.keys() & state["docs"].keys() - inventory.keys()):
                errors.append(f"FAIL 조사목록 {key} 코드 대조 누락")
    if args.complete:
        missing = [k for k in KEYS if in_scope(state, k) and k not in state["docs"]]
        if missing:
            errors.append("FAIL 범위 누락 " + ", ".join(missing))
    if needs_pending(state, project_dir(args.out)):
        errors.append("FAIL needs 제공받아야 하는 정보 갱신 필요")
    read = functools.lru_cache(None)(scan)
    pending = pending_reviews(state, project_dir(args.out), args.root)
    target, tag = target_commit(args.root)
    for key, st in state["docs"].items():
        if key in pending:
            errors.append(f"FAIL 정확성 {key} {pending[key]}")
        if not state.get("frozen") and key != NEEDS and st.get("status") in DONE:
            stale = reason(args.root, project_dir(args.out), key, st, target, tag, None)
            if stale:
                errors.append(f"FAIL 정확성 {key} {stale}")
        if not st.get("boards"):
            continue
        check = argparse.Namespace(root=args.root, out=args.out, doc=key, files=None, prev=None)
        if check_doc(check, state, read, final=True):
            errors.append(f"FAIL 검사 {key}")
    if args.complete and "00" in state["docs"]:
        errors.extend(check_map(args.out, state))
    errors.extend(check_consistency.problems(args.out, state))
    errors.extend(check_coverage.problems(args.out, state, inventory))
    if inventory is not None:
        print("INVENTORY " + ", ".join(f"{k}={len(v)}" for k, v in inventory.items() if isinstance(v, list)))
    elif state["docs"].keys() & check_coverage.COLUMNS.keys():
        print("INVENTORY SKIP 코드 조사 목록 없음")
    for line in errors:
        print(line)
    print(f"VERIFY {'FAIL' if errors else 'OK'} docs={len(state['docs'])} problems={len(errors)}")
    return int(bool(errors))


def relations(state):
    """00 관계표와 연쇄 갱신은 같은 문서 범위와 의존 관계를 쓴다."""
    deps = {k: sources for k, _, _, sources in DOCS if in_scope(state, k)}
    for k in ORDER:
        if k in deps:
            yield page_name(k), [page_name(d) for d in deps[k]], [page_name(d) for d in deps if k in deps[d]]


def cmd_deps(args):
    state = load(args.out) if os.path.isfile(state_path(args.out)) else {"scope": "all"}
    print("| 문서 | 근거 문서 | 사용처 문서 |\n|---|---|---|")
    for name, sources, uses in relations(state):
        print(f"| {name} | {', '.join(sources) or '-'} | {', '.join(uses) or '-'} |")


def check_map(out, state):
    expected = {name: (sources, uses) for name, sources, uses in relations(state)}
    errors = []
    for board in state["docs"]["00"].get("boards", []):
        path = Path(project_dir(out)) / board["file"]
        if not path.is_file():
            continue
        for head, row, _ in check_consistency.Board(path).rows:
            if head != ["문서", "근거 문서", "사용처 문서"]:
                continue
            if len(row) != 3 or row[0] not in expected:
                errors.append(f"FAIL 관계표 {path.name} 중복 또는 잘못된 행 {row[0]}")
                continue
            for label, cell, names in zip(head[1:], row[1:], expected.pop(row[0])):
                actual = [] if cell in ("-", "해당 없음") else re.split(r",\s*", cell)
                if sorted(actual) != sorted(names):
                    errors.append(f"FAIL 관계표 {row[0]} {label} 불일치. 기준 {', '.join(names) or '-'}")
    if expected:
        errors.append("FAIL 관계표 00 행 누락 " + ", ".join(expected))
    return errors


def cmd_report(args):
    state = load(args.out)
    proj = project_dir(args.out)
    if cur_version(state):
        since = f"since {state['since'][:7]}" if state.get("since") else ""
        prev = "이전: " + ", ".join(v["version"] for v in state.get("versions", [])) if state.get("versions") else ""
        extra = ", ".join(x for x in (since, prev) if x)
        print(f"버전: {cur_version(state)}" + (f" ({extra})" if extra else ""))
    print("| 문서 | 작성 상태 | 기록 없음 | 소유 문서 미작성 | 사유 |\n|---|---|---|---|---|")
    pending = affected(pending_reviews(state, proj, args.root))
    tot = [0, 0]
    for key in (k for k in ORDER if in_scope(state, k)):
        st = state["docs"].get(key)
        if not st:
            print(f"| {page_name(key)} | 미작성 | | | |")
            continue
        text = ""
        for b in st.get("boards", []):
            try:
                with open(os.path.join(proj, b["file"]), encoding="utf-8") as f:
                    text += f.read()
            except FileNotFoundError:
                pass
        c = [0, 0] if key == NEEDS else [text.count("기록 없음") + text.count("미정"), text.count("data-unowned=") + text.count("소유 문서 미작성")]
        tot = [tot[0] + c[0], tot[1] + c[1]]
        status = st.get("status", "")
        if status in DONE and key in pending:
            status = "2차 검토 대기"
        print(f"| {page_name(key)} | {status} | {c[0]} | {c[1]} | {st.get('note', '')} |")
    print(f"REPORT 기록없음={tot[0]} 미작성참조={tot[1]}")


def show(state):
    ver = cur_version(state)
    print(f"CONFIG dir={state['dir']} scope={state['scope']} auto_update={'yes' if state['auto_update'] else 'no'}"
          + (f" version={ver}" if ver else ""))


def cmd_init(args):
    if os.path.exists(state_path(args.out)):
        state = live(args.out)  # 문서 기록은 그대로 두고 설정만 바꾼다
    else:
        state = {"version": None, "since": None, "since_tag": None, "dir": os.path.relpath(args.out, args.root).replace(os.sep, "/"),
                 "scope": args.scope, "auto_update": False, "versions": [], "docs": {}}
        head = git(args.root, "rev-parse", "HEAD")
        if head:
            state.update(screen_base=head, screen_dirty=unmapped(args.root, args.out, state, head))
    if args.version is not None and not SEG_RE.fullmatch(args.version):
        raise Fail(f"버전 이름 규칙 위반: {args.version}")
    if args.version and args.version != cur_version(state):
        if cur_version(state):
            raise Fail(f"이미 {cur_version(state)} 버전을 쓰고 있다. 새 버전은 checkpoint로 시작한다")
        head = git(args.root, "rev-parse", "HEAD")
        if head is None:
            raise Fail("HEAD 커밋을 찾지 못함")
        state.update(version=args.version, since=head, since_tag=None)
    os.makedirs(project_dir(args.out), exist_ok=True)
    return cmd_config(args, state, "INIT OK")


def cmd_config(args, state=None, head="CONFIG OK"):
    state = state or (live(args.out) if args.scope or args.auto_update else load(args.out))
    if args.scope:
        state["scope"] = args.scope
    if args.auto_update:
        if args.auto_update == "yes" and not any(k in KEYS and in_scope(state, k) and st.get("boards")
                                                 for k, st in state["docs"].items()):
            raise Fail("자동 갱신 전 문서를 먼저 발행한다")
        state["auto_update"] = args.auto_update == "yes"
    if args.scope or args.auto_update or head == "INIT OK":
        save(args.out, state)
        print(head)
    show(state)


def cmd_checkpoint(args):
    """현재 세트를 versions/<버전>/에 복사해 동결하고, 현재 상태를 새 버전으로 잇는다."""
    state = live(args.out)
    frozen = cur_version(state) or "v1"
    m = re.fullmatch(r"v(\d+)", frozen)
    new = args.version or (f"v{int(m.group(1)) + 1}" if m else None)
    if not new:
        raise Fail(f"다음 버전 이름을 정하지 못함: {frozen}. --version으로 준다")
    for name in (frozen, new):
        if not SEG_RE.fullmatch(name):
            raise Fail(f"버전 이름 규칙 위반: {name}")
    if new == frozen or new in {v["version"] for v in state.get("versions", [])}:
        raise Fail(f"이미 쓴 버전 이름: {new}")
    at = args.at or "HEAD"
    until = git(args.root, "rev-parse", "--verify", "-q", at + "^{commit}")
    if until is None:
        raise Fail(f"커밋을 찾지 못함: {at}")
    tag = args.at if args.at and git(args.root, "rev-parse", "--verify", "-q", "refs/tags/" + args.at) else None
    if git(args.root, "merge-base", "--is-ancestor", until, "HEAD") is None:
        raise Fail(f"체크포인트가 현재 이력에 없다: {at}")
    if state.get("since") and git(args.root, "merge-base", "--is-ancestor", state["since"], until) is None:
        raise Fail(f"체크포인트 이력에 현재 버전 시작 커밋이 없다: {at}")
    # 작성된 내용만 검사한다. 영향 없음으로 검토 기준만 옮긴 문서는 그대로 동결할 수 있다.
    written = {k: d.get("written") or d.get("commit") for k, d in state["docs"].items() if d.get("boards")}
    later = {sha for sha in set(written.values()) if sha and sha != until
             and git(args.root, "merge-base", "--is-ancestor", sha, until) is None}
    if later:
        raise Fail(f"체크포인트 {at} 이후 또는 다른 이력에서 작성한 문서: " +
                   ", ".join(k for k, sha in written.items() if sha in later))
    pending = [k for k, d in state["docs"].items() if any(
        git(args.root, "rev-parse", "--verify", "-q", f"{until}:{path}") != blob
        for path, blob in d.get("worktree", {}).items())]
    if pending:
        raise Fail(f"체크포인트 {at}에 포함되지 않은 작업 트리 변경이 반영된 문서: " + ", ".join(pending))
    rel = f"versions/{frozen}"
    dest = os.path.join(args.out, rel)
    if os.path.exists(dest):
        raise Fail(f"{rel}가 이미 있다. 덮어쓰지 않는다")
    reviews = pending_reviews(state, project_dir(args.out), args.root)
    if state["docs"].get(NEEDS, {}).get("pending"):
        reviews[NEEDS] = "정보 갱신 필요"
    if not state["docs"] or reviews:
        raise Fail("동결 전 정확성 검토 필요: " + ", ".join(reviews))
    if state.get("md_format"):
        from pipeline import stale_outputs
        if until == git(args.root, "rev-parse", "HEAD") and screening(args.root, args.out, state):
            raise Fail("동결 전 미분류 변경 확인 필요")
        if stale_outputs(Path(args.out), state):
            raise Fail("동결 전 재발행 필요")
    for st in state["docs"].values():
        if st.get("boards") and not st.get("version"):
            st["version"] = frozen
    try:
        with tempfile.TemporaryDirectory(dir=args.out) as tmp:
            snapshot = Path(tmp) / "snapshot"
            snapshot.mkdir()
            if (Path(args.out) / "INDEX.md").is_file():
                shutil.copy2(Path(args.out) / "INDEX.md", snapshot)
            for d in ("project", "html", "md", "pdf"):
                src = Path(args.out) / d
                if src.is_dir():
                    shutil.copytree(src, snapshot / d)
            save(snapshot, dict(state, version=frozen, frozen=True))
            state.setdefault("versions", []).append({"version": frozen, "since": state.get("since"), "until": until,
                                                     "until_tag": tag, "date": datetime.date.today().isoformat(), "dir": rel})
            state.update(version=new, since=until, since_tag=tag)
            save(tmp, state)
            Path(dest).parent.mkdir(exist_ok=True)
            snapshot.rename(dest)
            try:
                os.replace(state_path(tmp), state_path(args.out))
            except BaseException:
                os.rename(dest, snapshot)
                raise
    except OSError as error:
        raise Fail(f"동결 실패: {error}") from error
    print(f"CHECKPOINT OK frozen={frozen} dir={rel} current={new} since={until[:7]}")


SEG_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")


def cmd_lint(args):
    """artifact-sync의 lint와 같은 형식 규칙. 캔버스에 올릴 수 있는 모양인지 본다."""
    project = project_dir(args.out)
    problems = []
    try:
        with open(os.path.join(project, "canvas.json"), encoding="utf-8") as f:
            canvas = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"LINT FAIL canvas.json: {e}")
        return 1
    boards, order = canvas.get("boards", {}), canvas.get("order", [])
    local = []
    for base, dirs, files in os.walk(project):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        local += sorted(os.path.relpath(os.path.join(base, n), project).replace(os.sep, "/") for n in files if not n.startswith("."))
    for b in boards:
        if b not in local:
            problems.append(f"canvas.json boards에 있는데 파일이 없다: {b}")
    if set(order) != set(boards):
        problems.append("canvas.json order와 boards의 보드 목록이 다르다")
    for rel in local:
        if any(not SEG_RE.match(seg) for seg in rel.split("/")):
            problems.append(f"경로 규칙 위반 (영문, 숫자, _ . - 만): {rel}")
        if rel.endswith(".dc.html") and not rel.startswith("ds/"):
            if rel not in boards:
                problems.append(f"canvas.json boards에 없는 보드 파일 (캔버스에 뜨지만 위치가 없다): {rel}")
            with open(os.path.join(project, rel), encoding="utf-8", errors="replace") as f:
                text = f.read()
            for needle, why in (('<script src="./support.js"></script>', "support.js 줄"),
                                ("<x-dc>", "<x-dc> 블록"), ("data-dc-script", "data-dc-script 스크립트")):
                if needle not in text:
                    problems.append(f"{rel}: {why} 없음")
    for x in problems:
        print(f"  {x}")
    print(f"LINT {'OK' if not problems else 'FAIL'} problems={len(problems)}")
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="docs/project-docs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "config"):
        i = sub.add_parser(name)
        i.add_argument("--scope", choices=["dev", "all"], required=name == "init")
        i.add_argument("--auto-update", choices=["yes", "no"])
        if name == "init":
            i.add_argument("--version")
    sub.add_parser("begin").add_argument("--new", action="store_true")
    p = sub.add_parser("plan")
    p.add_argument("--files-out")
    p.add_argument("--existing", action="store_true")
    p.add_argument("--release", action="store_true", help="태그 없는 저장소에서 09의 대상 커밋과 집계를 HEAD로 옮긴다")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--only")
    g.add_argument("--all", action="store_true")
    g.add_argument("--since")
    r = sub.add_parser("record")
    r.add_argument("--doc", required=True)
    r.add_argument("--status", required=True)
    r.add_argument("--reviewed", action="store_true")
    r.add_argument("--evidence")
    r.add_argument("--evidence-file")
    r.add_argument("--writer-result")
    r.add_argument("--same-facts", action="store_true")
    for opt in ("--commit", "--sources", "--boards", "--note", "--page", "--version"):
        r.add_argument(opt)
    sub.add_parser("canvas").add_argument("--title")
    cp = sub.add_parser("checkpoint")
    cp.add_argument("--version")
    cp.add_argument("--at")
    sub.add_parser("stamp")
    sub.add_parser("report")
    sub.add_parser("deps")
    sub.add_parser("lint")
    verify = sub.add_parser("verify")
    verify.add_argument("--complete", action="store_true")
    verify.add_argument("--inventory")
    c = sub.add_parser("check")
    c.add_argument("--doc", required=True)
    c.add_argument("--prev")
    c.add_argument("--files")
    args = ap.parse_args(argv)
    args.root = os.path.abspath(args.root)
    args.out = os.path.join(args.root, args.out)  # 절대 경로면 그대로다
    try:
        return globals()["cmd_" + args.cmd](args) or 0
    except Fail as e:
        print(f"ERROR: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
