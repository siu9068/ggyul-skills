#!/usr/bin/env python3
"""project-docs의 실행 계획, 상태 기록, 캔버스 배치, 집계, 검사. 표준 라이브러리만 쓴다.

공통 옵션: --root <레포> (기본 .), --out <출력 폴더> (기본 <root>/docs/project-docs, 상대 경로는 root 기준)
상태 파일: <out>/docs-state.json
  {"version": null|"v1", "since": SHA|null, "since_tag": 태그|null, "dir": "docs/project-docs", "scope": "dev"|"all",
   "auto_update": bool, "versions": [{"version", "since", "until", "until_tag", "date", "dir"}],
   "docs": {"<문서 키>": {"page", "status", "commit", "sources", "boards", "note", "version"}}}
  version이 null이면 버전 관리를 하지 않는다. <out>/versions/<버전>/은 동결본이고 그 상태 파일에는 "frozen": true가 있다.
보드 파일: <out>/project/<file>
변경 감지는 작업 트리 기준이다: git diff <기준 커밋> (HEAD 인자 없이) + untracked 파일.

명령
  init   --scope dev|all [--auto-update yes|no] [--version v1]  상태 파일과 project/를 만든다 (있으면 scope와 auto_update만 바꾼다)
                                 --version을 주면 버전 관리를 켜고 since=HEAD
  config [--scope dev|all] [--auto-update yes|no] 값을 바꾸고 현재 값을 출력한다
  checkpoint [--version v2] [--at 커밋|태그]  현재 세트를 versions/<버전>/에 동결하고 새 버전으로 잇는다
  plan   [--only K,K | --all | --since SHA]  이번에 쓸 문서를 웨이브별로 낸다. 1차와 2차 목록, 문서별 이유, changed_files.
                                 scope가 dev면 V 문서를 뺀다. --since는 그 커밋 뒤 바뀐 경로와 sources가 겹치는 문서만 낸다
  record --doc K --status S [--commit SHA] [--sources a,b] [--boards JSON] [--note T] [--page ID] [--version V]
  canvas [--title T]             상태의 보드 목록으로 project/canvas.json의 페이지와 보드 자리를 맞춘다
  stamp                          00 문서 맵의 data-doc-status 칸에 작성 상태를, 버전 관리 중이면 모든 보드의 data-doc-version 칸에 현재 버전을 적는다
  deps                           00 문서 맵에 넣을 근거와 사용처 관계 표
  report                         문서별 작성 상태, "기록 없음" 수, "소유 문서 미작성" 수 표
  check  --doc K [--prev F] [--files a,b]  검토 기준 가운데 기계로 볼 수 있는 것: ID 형식, 남의 ID 정의, 기존 ID 유지, 링크 대상,
                                 괄호 부연, 서술형, 시크릿, 04 번호 짝, 05 시안 누락, 부제와 그림 설명 단락
  lint                           project/의 형식: support.js 줄, x-dc, data-dc-script, canvas.json boards와 order, 파일 이름
"""
import argparse
import glob
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser

# (키, 산출물, 웨이브, 다시 쓰면 이 문서도 다시 써야 하는 근거 문서)
# 00은 모든 문서가 읽지만 근거로 넣지 않는다. 09는 값을 그대로 가져다 쓰는 문서에만 넣는다.
DOCS = [
    ("00", "문서 맵", 1, []),
    ("09", "저장소와 릴리스 태그", 2, []),
    ("01", "서비스 기획서", 3, []),
    ("06", "아키텍처 설계서", 3, []),
    ("07", "테이블 정의서와 ERD", 3, []),
    ("08", "API 명세서", 3, []),
    ("10", "결함 및 변경 이력", 3, ["09"]),
    ("11", "PR과 CI 기록", 3, ["09"]),
    ("12", "환경 구성 정보", 3, []),
    ("13", "배포 절차서", 3, []),
    ("15", "PRD", 3, []),
    ("02", "기능 정의서", 4, ["01"]),
    ("18", "시스템 플로우와 시퀀스", 4, ["06", "08"]),
    ("20", "외부 인터페이스 명세", 4, ["01", "06"]),
    ("21", "비기능 요구사항", 4, ["01", "06", "12"]),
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
    ("V01", "밸리데이션 계획서", 7, ["01", "11"]),
    ("V02", "사용자 요구사항", 7, ["01", "02", "03"]),
    ("V06", "설치 적격성 평가 계획", 7, ["09", "12", "13"]),
    ("V03", "기능 위험 평가", 8, ["02", "V02"]),
    ("V04", "기능 명세", 8, ["02", "03", "04"]),
    ("V07", "설치 적격성 평가 보고", 8, ["V01", "V06"]),
    ("V10", "성능 적격성 평가 계획", 8, ["01", "V02"]),
    ("V05-DS", "설계 명세", 9, ["06", "07", "08", "12", "V04"]),
    ("V08", "운영 적격성 평가 계획", 9, ["04", "14", "V03", "V04"]),
    ("V11", "성능 적격성 평가 보고", 9, ["V01", "V10"]),
    ("V05-DR", "설계 검토 기록", 10, ["V02", "V04", "V05-DS"]),
    ("V09", "운영 적격성 평가 보고", 10, ["10", "V01", "V08"]),
    ("V12", "추적표", 11, ["V02", "V03", "V04", "V05-DS", "V05-DR", "V06", "V07", "V08", "V09", "V10", "V11"]),
    ("V13", "밸리데이션 요약 보고서", 12, ["V01", "V05-DR", "V07", "V09", "V11", "V12"]),
    ("V15-CHG", "변경", 12, ["10", "13", "V12"]),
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
ISSUE_LABELS = {"관련 이슈와 PR", "관련 이슈", "연결 이슈", "모듈을 바꾼 이슈"}
PROCESS_RE = re.compile(r"확인 필요|조회하지 못|찾지 못|확인하지 못|판정 못|알 수 없")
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
    if key in HISTORY_DOCS and HISTORY not in src and os.path.isfile(os.path.join(root, HISTORY)):
        src.append(HISTORY)
    return src


def changed(root, base, paths=()):
    """base 커밋 뒤 작업 트리에서 바뀐 경로. 커밋 전 변경과 untracked 파일도 넣는다. base를 못 찾으면 None."""
    spec = ["--", *paths] if paths else []
    diff = git(root, "diff", "--name-only", base, *spec)
    if diff is None:
        return None
    new = git(root, "ls-files", "--others", "--exclude-standard", *spec) or ""
    return sorted((set(diff.splitlines()) | set(new.splitlines())) - {""})


def git(root, *args):
    r = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def target_commit(root):
    """대상 릴리스 커밋. 태그가 있으면 가장 가까운 태그의 커밋, 없으면 HEAD."""
    tag = git(root, "describe", "--tags", "--abbrev=0")
    return (git(root, "rev-list", "-n1", tag) if tag else git(root, "rev-parse", "HEAD")), tag


def reason(root, proj, key, st, target):
    if st is None or st.get("status") not in DONE:
        return "없음" if st is None else f"상태 {st.get('status')}"
    if any(not os.path.isfile(os.path.join(proj, b["file"])) for b in st.get("boards", [])) or not st.get("boards"):
        return "보드 파일 없음"
    if key == "09":
        return None if st.get("commit") == target else "대상 릴리스 변경"
    src = sources(root, key, st)
    if src and st.get("commit"):
        ch = changed(root, st["commit"], src)
        if ch is None:
            return "기준 커밋을 찾지 못함"
        if ch:
            return "근거 경로 변경: " + ", ".join(ch[:3])
    return None


def cmd_plan(args):
    state = live(args.out)
    proj = project_dir(args.out)
    target, tag = target_commit(args.root)
    docs = [d for d in DOCS if in_scope(state, d[0])]
    ver = cur_version(state)
    why, vstart = {}, set()
    if args.only:
        for k in (x.strip() for x in args.only.split(",")):
            if k not in KEYS:
                raise Fail(f"모르는 문서 키: {k}. 가능한 값: {' '.join(KEYS)}")
            if not in_scope(state, k):
                raise Fail(f"범위 밖 문서: {k}. scope가 {state.get('scope')}다")
            why[k] = "지정"
    elif args.since:
        if git(args.root, "rev-parse", "--verify", "-q", args.since + "^{commit}") is None:
            raise Fail(f"커밋을 찾지 못함: {args.since}")
        for k, _, _, _ in docs:  # 갱신은 근거 경로가 겹치는 문서만. 근거 문서 연쇄는 넣지 않는다
            st = state["docs"].get(k)
            src = sources(args.root, k, st) if st and st.get("boards") else []
            ch = changed(args.root, args.since, src) if src else []
            if ch:
                why[k] = "근거 경로 변경: " + ", ".join(ch[:3])
    else:
        for k, _, _, deps in docs:  # 웨이브 순서라 근거 문서가 먼저 판정된다
            st = state["docs"].get(k)
            r = "전체 재작성" if args.all else reason(args.root, proj, k, st, target)
            if ver and k in VERSION_DOCS and st and st.get("version") != ver:
                # 다른 이유가 있어도 버전 시작을 앞에 붙인다. 작성자가 이전 버전 기록을 빼야 하는지 이 글자로 안다
                r = "버전 시작" + (", " + r if r else "")
                vstart.add(k)
            up = [d for d in deps if d in why and d not in vstart]  # 버전 시작은 사용처로 번지지 않는다
            if r or up:
                why[k] = r or "근거 문서 재작성: " + ", ".join(up)
    second = set(why)
    written = set(why) | {k for k, s in state["docs"].items() if s.get("boards")}  # 한 번도 안 쓴 문서는 2차에 넣지 않는다
    if why:
        second |= {"00"} & written  # ID 형식 예시와 작성 상태가 바뀐다
    waves = lambda keys: [[w, [k for k, _, ww, _ in DOCS if ww == w and k in keys]] for w in range(1, 14)]
    base = args.since or oldest(args.root, [s["commit"] for k, s in state["docs"].items() if s.get("commit") and in_scope(state, k)])
    outdir = os.path.relpath(args.out, args.root).replace(os.sep, "/") + "/"
    files = [f for f in (changed(args.root, base) or []) if not f.startswith(outdir)] if base else []  # 산출물 자신은 뺀다
    out = {"target_commit": target, "target_tag": tag, "head": git(args.root, "rev-parse", "HEAD"), "scope": state.get("scope"),
           "version": ver, "since": state.get("since"), "since_tag": state.get("since_tag"),
           "pass1": [w for w in waves(why) if w[1]], "pass2": [w for w in waves(second) if w[1]], "why": why,
           "base_commit": base, "changed_files": files[:200]}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"PLAN {len(why)} pass2={len(second)}")


def oldest(root, commits):
    """기준 커밋 가운데 HEAD에서 가장 먼 것. 찾지 못하는 커밋은 뺀다."""
    dist = {c: git(root, "rev-list", "--count", f"{c}..HEAD") for c in set(commits)}
    dist = {c: int(n) for c, n in dist.items() if n is not None}
    return max(dist, key=dist.get) if dist else None


def cmd_record(args):
    state = live(args.out)
    if args.doc not in KEYS + [NEEDS]:
        raise Fail(f"모르는 문서 키: {args.doc}")
    st = state["docs"].setdefault(args.doc, {"boards": [], "sources": []})
    was_adopted = st.get("status") == "기존"
    st["page"] = args.page or (st.get("page") if was_adopted else None) or page_id(args.doc)
    st["status"] = args.status
    if args.commit:
        st["commit"] = args.commit
    if args.sources is not None:
        st["sources"] = [s for s in args.sources.split(",") if s]
    if args.boards is not None:
        new = json.loads(args.boards)
        for b in new:
            if not re.match(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*\.dc\.html$", b["file"]):
                raise Fail(f"보드 파일 이름 규칙 위반: {b['file']}")
        proj = project_dir(args.out)
        for old in st.get("boards", []):  # 다시 쓰면서 줄어든 보드는 파일도 지운다. canvas가 목록에서 뺀다
            p = os.path.join(proj, old["file"])
            if not was_adopted and old["file"] not in {b["file"] for b in new} and os.path.isfile(p):  # 사람이 만든 보드는 지우지 않는다
                os.remove(p)
        st["boards"] = new
    if args.note is not None:  # --note 없이 기록하면 남은 지적 요약을 지우지 않는다
        st["note"] = args.note
    if args.version or cur_version(state):
        st["version"] = args.version or cur_version(state)
    save(args.out, state)
    print(f"RECORD OK {args.doc} {args.status}")


def cmd_canvas(args):
    state = live(args.out)
    proj = project_dir(args.out)
    path = os.path.join(proj, "canvas.json")
    try:
        with open(path, encoding="utf-8") as f:
            canvas = json.load(f)
    except FileNotFoundError:
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        canvas = {"v": 3, "createdOnFiles": {"v": 1, "at": now}, "title": args.title or "프로젝트 문서",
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
    if len(canvas["pages"]) > 40:  # 로컬 파일은 그대로 쓰고, 캔버스에 올릴 때 막히는 것만 알린다
        print(f"WARN 캔버스 페이지가 40개를 넘는다: {len(canvas['pages'])}. Design 캔버스에 올리려면 페이지를 줄인다")
    os.makedirs(proj, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(canvas, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"CANVAS OK boards={len(boards)} pages={len(canvas['pages'])}")


def cmd_stamp(args):
    state = live(args.out)
    proj = project_dir(args.out)
    ver = cur_version(state)
    map_files = {b["file"] for b in state["docs"].get("00", {}).get("boards", [])}
    files = {b["file"] for d in state["docs"].values() for b in d.get("boards", [])} if ver else map_files
    n = nv = 0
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
            label = st.get("status", "미작성") + (f": {st['note']}" if st.get("note") else "")
            return m.group(1) + label + m.group(4)

        def put_ver(m):
            nonlocal nv
            nv += 1
            return m.group(1) + ver + m.group(3)

        new = text
        if file in map_files:
            new = re.sub(r'(<td\b[^>]*\bdata-doc-status="([^"]+)"[^>]*>)(.*?)(</td>)', put, new, flags=re.S)
        if ver:
            new = re.sub(r'(<td\b[^>]*\bdata-doc-version\b[^>]*>)(.*?)(</td>)', put_ver, new, flags=re.S)
        if new != text:
            with open(p, "w", encoding="utf-8") as f:
                f.write(new)
    print(f"STAMP OK cells={n}" + (f" versions={nv}" if ver else ""))
    return 0 if n else 1  # 0칸이면 00 문서 맵에 data-doc-status 칸이 없다는 뜻이다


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
        if a.get("id"):
            self.ids.append(a["id"])
        if a.get("data-n"):
            self.n.append(a["data-n"])
        if a.get("data-desc"):
            self.desc.append(a["data-desc"])
        if a.get("data-screen"):
            self.screens.add(a["data-screen"])
        if tag == "a":
            self.link = [a.get("href") or "", ""]
        if tag in self.SKIP:
            self.skip += 1

    def handle_endtag(self, tag):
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
        if d.strip():
            self.stack[-1].kids.append("text")
        if self.link is not None:
            self.link[1] += d
        if not self.skip and d.strip():
            self.texts.append(d.strip())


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


def cmd_check(args):
    state = live(args.out)
    proj = project_dir(args.out)
    key = args.doc
    st = dict(state["docs"].get(key) or {})
    if args.files:  # 작성 서브에이전트가 상태에 기록되기 전에 자기 보드를 검사할 때
        st["boards"] = [{"file": f.strip()} for f in args.files.split(",") if f.strip()]
    if not st.get("boards"):
        raise Fail(f"상태 파일에 {key}의 보드가 없다. record --boards 먼저, 또는 --files")
    slug = {re.sub(r"[^A-Za-z0-9_-]", "-", b["file"][: -len(".dc.html")]): b["file"]
            for d in list(state["docs"].values()) + [st] for b in d.get("boards", [])}
    pages = {d["page"] for d in state["docs"].values() if d.get("boards")} | {page_id(NEEDS)}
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
                for i in scan(p)[0].ids:
                    where.setdefault(i, set()).add(b["file"])
    prefixes = {re.match(r"[A-Z]+", p_).group(0).lower() for k_, ps in ID_FMT.items() if k_ != "00" for p_ in ps}

    def bad(rule, file, detail):
        probs.append(f"FAIL {rule} {file} {detail[:160]}")

    for b in st["boards"]:
        path = os.path.join(proj, b["file"])
        if not os.path.isfile(path):
            bad("파일", b["file"], "보드 파일이 없다")
            continue
        sc, raw = scan(path)
        mine.update(sc.ids)
        for i in sc.ids:
            owner = id_owner(i)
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
                if owner != "00" and (owner or tok in where) and f'id="{tok}"' not in open(os.path.join(proj, target), encoding="utf-8").read():
                    bad("링크", b["file"], f"{tok} 링크가 가리키는 {target}에 id=\"{tok}\"가 없다")
            elif frag.startswith("page-") and frag[len("page-"):] not in pages:
                bad("링크", b["file"], f"{text.strip()} 링크의 페이지가 아직 없다: #{frag}. 없는 문서는 링크 없이 이름을 data-unowned span으로 감싼다")
        for t in sc.texts:
            if t in REF_LABELS:
                bad("코드위치", b["file"], f"\"{t}\" 칸이나 행을 쓰지 않는다. 코드는 내용을 확인하는 근거로만 쓴다")
            if key not in ("00", "needs") and "미작성" in t:
                bad("공식문서", b["file"], f"'미작성' 글자를 칸에 적지 않는다. 아직 없는 소유 문서의 항목은 이름을 <span data-unowned=\"키\">로 감싼다: {t[:60]}")
            if key != "needs" and PROCESS_RE.search(t):
                bad("공식문서", b["file"], f"작성 과정의 사정을 적지 않는다. 값이 없으면 기록 없음, 해당 없음, 미정 중 하나로: {t[:60]}")
            if t in NOISE_LABELS or (t in ISSUE_LABELS and key not in ISSUE_DOCS):
                bad("가독성", b["file"], f"\"{t}\" 칸은 사람이 읽어도 알 수 없는 내부 매핑이라 쓰지 않는다")
            for m in CODE_PATH_RE.finditer(t):
                if key not in OPS_DOCS or "src/" in m.group(0):
                    bad("코드위치", b["file"], f"코드 경로나 파일 이름 {m.group(0)}을 쓰지 않는다")
            m = re.search(r"\([^()]*[가-힣][^()]*\)", t)
            if m:
                bad("괄호", b["file"], f"괄호 부연: {m.group(0)}. 코드 문구를 그대로 옮긴 것이면 <code>로 감싼다")
            if len(re.findall(r"[가-힣][.!?](?=\s|$)", t)) >= 2:
                bad("서술형", b["file"], f"한 칸에 문장이 둘 이상이다. 한 줄에 한 가지만 쓰거나 행과 목록으로 나눈다: {t}")
        for m in SECRET_RE.finditer(raw):
            bad("시크릿", b["file"], f"시크릿처럼 보이는 값: {m.group(0)[:12]}...")
        for v in secrets:
            if v in raw:
                bad("시크릿", b["file"], f".env의 실제 값이 들어 있다: {v[:4]}...")
        for rule, where_ in captions(sc.tree):
            if rule == "부제":
                bad("부제", b["file"], f"{where_} 바로 뒤에 설명 단락 <p>를 두지 않는다. 각주가 꼭 필요하면 data-note를 붙인다")
            else:
                bad("그림설명", b["file"], f"다이어그램 {where_}에 설명 단락 <p>를 두지 않는다. 꼭 필요한 설명은 아래 짧은 표로 뺀다")
        if key == "04" and sorted(sc.n) != sorted(sc.desc):
            bad("번호짝", b["file"], f"와이어프레임 번호 data-n {sorted(sc.n)}와 화면 설명 번호 data-desc {sorted(sc.desc)}가 다르다")
    for i in sorted(prev - mine):
        if id_owner(i) in (key, None) and not i[:1].islower():
            bad("ID변경", "-", f"직전 버전의 ID {i}가 사라졌다. 코드에서 없어졌으면 ID를 남기고 상태를 삭제됨으로 적는다")
    if key == "05":
        scr = set()
        for b in state["docs"].get("04", {}).get("boards", []):
            p = os.path.join(proj, b["file"])
            if os.path.isfile(p):
                scr.update(i for i in scan(p)[0].ids if id_owner(i) == "04")
        have = set()
        for b in st["boards"]:
            p = os.path.join(proj, b["file"])
            if os.path.isfile(p):
                have |= scan(p)[0].screens
        for s_ in sorted(scr - have):
            bad("시안누락", "-", f"04의 화면 {s_}에 data-screen=\"{s_}\"인 시안 보드가 없다")
        print(f"시안 {len(scr & have)}/{len(scr)}")
    for line in probs:
        print(line)
    print(f"CHECK {'FAIL' if probs else 'PASS'} {key} problems={len(probs)}")
    return 1 if probs else 0


def cmd_deps(args):
    """00 문서 맵의 근거와 사용처 관계 표. 계획의 연쇄 갱신과 같은 그래프다."""
    use = {k: [u for u, _, _, deps in DOCS if k in deps] for k in KEYS}
    print("| 문서 | 근거 문서 | 사용처 문서 |\n|---|---|---|")
    for k in ORDER[:-1]:
        deps = dict((d[0], d[3]) for d in DOCS)[k]
        print(f"| {page_name(k)} | {', '.join(page_name(d) for d in deps) or '-'} | {', '.join(page_name(u) for u in use[k]) or '-'} |")


def cmd_report(args):
    state = load(args.out)
    proj = project_dir(args.out)
    if cur_version(state):
        since = f"since {state['since'][:7]}" if state.get("since") else ""
        prev = "이전: " + ", ".join(v["version"] for v in state.get("versions", [])) if state.get("versions") else ""
        extra = ", ".join(x for x in (since, prev) if x)
        print(f"버전: {cur_version(state)}" + (f" ({extra})" if extra else ""))
    print("| 문서 | 작성 상태 | 기록 없음 | 소유 문서 미작성 | 사유 |\n|---|---|---|---|---|")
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
        print(f"| {page_name(key)} | {st.get('status', '')} | {c[0]} | {c[1]} | {st.get('note', '')} |")
    print(f"REPORT 기록없음={tot[0]} 미작성참조={tot[1]}")


def show(state):
    ver = cur_version(state)
    print(f"CONFIG dir={state['dir']} scope={state['scope']} auto_update={'yes' if state['auto_update'] else 'no'}"
          + (f" version={ver}" if ver else ""))


def cmd_init(args):
    if os.path.exists(state_path(args.out)):
        state = load(args.out)  # 문서 기록은 그대로 두고 설정만 바꾼다
    else:
        state = {"version": None, "since": None, "since_tag": None, "dir": os.path.relpath(args.out, args.root).replace(os.sep, "/"),
                 "scope": args.scope, "auto_update": False, "versions": [], "docs": {}}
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
    state = state or load(args.out)
    if args.scope:
        state["scope"] = args.scope
    if args.auto_update:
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
    if new == frozen or new in {v["version"] for v in state.get("versions", [])}:
        raise Fail(f"이미 쓴 버전 이름: {new}")
    at = args.at or "HEAD"
    until = git(args.root, "rev-parse", "--verify", "-q", at + "^{commit}")
    if until is None:
        raise Fail(f"커밋을 찾지 못함: {at}")
    tag = args.at if args.at and git(args.root, "rev-parse", "--verify", "-q", "refs/tags/" + args.at) else None
    rel = f"versions/{frozen}"
    dest = os.path.join(args.out, rel)
    if os.path.exists(dest):
        raise Fail(f"{rel}가 이미 있다. 덮어쓰지 않는다")
    os.makedirs(dest)
    for d in ("project", "html", "md"):
        if os.path.isdir(os.path.join(args.out, d)):
            shutil.copytree(os.path.join(args.out, d), os.path.join(dest, d))
    save(dest, dict(state, frozen=True))
    state.setdefault("versions", []).append({"version": frozen, "since": state.get("since"), "until": until, "until_tag": tag,
                                             "date": datetime.date.today().isoformat(), "dir": rel})
    state.update(version=new, since=until, since_tag=tag)
    save(args.out, state)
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
    p = sub.add_parser("plan")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--only")
    g.add_argument("--all", action="store_true")
    g.add_argument("--since")
    r = sub.add_parser("record")
    r.add_argument("--doc", required=True)
    r.add_argument("--status", required=True)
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
