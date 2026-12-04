#!/usr/bin/env python3
"""docs/backlog의 에픽, 스토리 파일이 형식을 지키는지 검사한다. 표준 라이브러리만 쓴다.

  python3 check_backlog.py [ROOT]                  형식 검사 (기본 ROOT: 현재 디렉터리)
  python3 check_backlog.py [ROOT] --sources        INDEX에 기록한 근거 해시와 지금 파일 비교 (보강 모드)
  python3 check_backlog.py [ROOT] --write-sources [--keep 경로 ...]
                                                   근거 해시 블록을 지금 파일 기준으로 다시 쓴다.
                                                   --keep 경로는 이전 해시를 남겨 다음 보강에도 변경으로 보이게 한다

마지막 줄: BACKLOG CHECK OK|FAIL ... / SOURCES CHANGED|SAME ...
"""
import hashlib
import os
import re
import sys

STATUS = {"todo", "in-progress", "done"}
STORY_REQ = ["사용자 스토리", "목적", "인수조건", "DoD", "출처"]
EPIC_REQ = ["목적", "종료 조건", "스토리"]


def front(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, text
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
        meta[k.strip()] = v
    return meta, text[m.end():]


def sections(body):
    out, cur = {}, None
    for line in body.splitlines():
        m = re.match(r"^## (.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


HASH_RE = re.compile(r"<!-- source-hashes\n(.*?)\n-->", re.S)


def stories(base):
    out = []
    for ed in sorted(os.listdir(base)):
        ep = os.path.join(base, ed)
        if os.path.isdir(ep):
            for fn in sorted(os.listdir(ep)):
                if re.match(r"^US-\d{2,}-.*\.md$", fn):
                    with open(os.path.join(ep, fn), encoding="utf-8") as f:
                        meta, _ = front(f.read())
                    out.append((f"{ed}/{fn}", meta or {}))
    return out


def cited(base):
    srcs = {}
    for rel, meta in stories(base):
        for s in meta.get("sources") or []:
            srcs.setdefault(s.split("#")[0], []).append(meta.get("id", rel))
    return srcs


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def sources_mode(root, write, keep=()):
    base = os.path.join(root, "docs", "backlog")
    ipath = os.path.join(base, "INDEX.md")
    if not os.path.exists(ipath):
        print("SOURCES UNKNOWN docs/backlog/INDEX.md 없음")
        return 1
    with open(ipath, encoding="utf-8") as f:
        index = f.read()
    srcs = cited(base)
    now = {s: (sha(os.path.join(root, s)) if os.path.exists(os.path.join(root, s)) else "missing") for s in sorted(srcs)}
    m = HASH_RE.search(index)
    old = dict(l.split(" ", 1) for l in m.group(1).splitlines() if " " in l) if m else {}
    if write:
        for k in keep:
            if k in old:
                now[k] = old[k]
        block = "<!-- source-hashes\n" + "\n".join(f"{s} {h}" for s, h in now.items()) + "\n-->"
        index = HASH_RE.sub(lambda m: block, index) if HASH_RE.search(index) else index.rstrip("\n") + "\n\n" + block + "\n"
        with open(ipath, "w", encoding="utf-8") as f:
            f.write(index)
        print(f"SOURCES WRITTEN files={len(now)}")
        return 0
    if not m:
        print("SOURCES UNKNOWN INDEX.md에 source-hashes 블록이 없다. 변경을 알 수 없으니 모든 스토리를 근거 변경 후보로 본다")
        return 1
    changed = [s for s in now if old.get(s) != now[s]]
    for s in changed:
        print(f"  {s} ({'없어짐' if now[s] == 'missing' else '바뀜' if s in old else '새 근거'}): {', '.join(srcs[s])}")
    print(f"SOURCES {'CHANGED' if changed else 'SAME'} files={len(now)} changed={len(changed)}")
    return 0


def main(root):
    base = os.path.join(root, "docs", "backlog")
    problems = []
    if not os.path.isdir(base):
        print(f"BACKLOG CHECK FAIL epics=0 stories=0 problems=1\n  docs/backlog 없음")
        return 1
    index = ""
    if os.path.exists(os.path.join(base, "INDEX.md")):
        with open(os.path.join(base, "INDEX.md"), encoding="utf-8") as f:
            index = f.read()
    else:
        problems.append("INDEX.md 없음")
    ids, epics, nstories, warnings = set(), 0, 0, []
    epic_story_ids, epic_listed = {}, {}
    for ed in sorted(os.listdir(base)):
        ep = os.path.join(base, ed)
        if not os.path.isdir(ep):
            continue
        em = re.match(r"^(E\d{2,})-[a-z0-9]+(-[a-z0-9]+)*$", ed)
        if not em:
            problems.append(f"{ed}: 에픽 폴더 이름은 E01-<kebab-slug>")
            continue
        eid = em.group(1)
        epics += 1
        epath = os.path.join(ep, "epic.md")
        if not os.path.exists(epath):
            problems.append(f"{ed}/epic.md 없음")
        else:
            with open(epath, encoding="utf-8") as f:
                meta, body = front(f.read())
            if not meta or meta.get("id") != eid:
                problems.append(f"{ed}/epic.md: 머리 블록의 id가 {eid}가 아니다")
            secs = sections(body)
            for s in EPIC_REQ:
                if not secs.get(s):
                    problems.append(f"{ed}/epic.md: '## {s}' 비었거나 없음")
            epic_listed[eid] = (ed, set(re.findall(r"\bUS-\d{2,}\b", secs.get("스토리", ""))))
        for fn in sorted(os.listdir(ep)):
            if fn == "epic.md" or not fn.endswith(".md"):
                continue
            rel = f"{ed}/{fn}"
            sm = re.match(r"^(US-\d{2,})-[a-z0-9]+(-[a-z0-9]+)*\.md$", fn)
            if not sm:
                problems.append(f"{rel}: 스토리 파일 이름은 US-01-<kebab-slug>.md")
                continue
            sid = sm.group(1)
            nstories += 1
            with open(os.path.join(ep, fn), encoding="utf-8") as f:
                meta, body = front(f.read())
            if not meta:
                problems.append(f"{rel}: 머리 블록(---) 없음")
                continue
            if meta.get("id") != sid:
                problems.append(f"{rel}: id가 파일 이름({sid})과 다르다")
            if sid in ids:
                problems.append(f"{rel}: id 중복 {sid}")
            ids.add(sid)
            if meta.get("epic") != eid:
                problems.append(f"{rel}: epic이 폴더({eid})와 다르다")
            if meta.get("status") not in STATUS:
                problems.append(f"{rel}: status는 todo, in-progress, done 가운데 하나")
            srcs = meta.get("sources") or []
            if not isinstance(srcs, list) or not srcs:
                problems.append(f"{rel}: sources 비었음")
            else:
                for s in srcs:
                    if not os.path.exists(os.path.join(root, s.split("#")[0])):
                        # 진행 중이거나 끝난 스토리는 이 스킬이 고치지 않으므로 경고로만 낸다
                        if meta.get("status") in ("in-progress", "done"):
                            warnings.append(f"{rel}: 근거 파일이 없어졌다 {s} (확인 필요)")
                        else:
                            problems.append(f"{rel}: sources 경로 없음 {s}")
            secs = sections(body)
            for s in STORY_REQ:
                if not secs.get(s):
                    problems.append(f"{rel}: '## {s}' 비었거나 없음")
            acs = [l for l in secs.get("인수조건", "").splitlines() if l.strip().startswith("- AC")]
            if not acs:
                problems.append(f"{rel}: 인수조건에 '- AC1 ...' 줄이 없다")
            for l in acs:
                if not all(w in l for w in ("Given", "When", "Then")):
                    problems.append(f"{rel}: Given/When/Then이 빠진 인수조건: {l.strip()[:40]}")
            if not re.search(r"\(예외\)|\(경계\)", secs.get("인수조건", "")):
                problems.append(f"{rel}: 예외나 경계 인수조건이 없다")
            if index and sid not in index:
                problems.append(f"INDEX.md에 {sid}가 없다")
            row = next((l for l in index.splitlines() if re.search(rf"\|\s*{sid}\s*\|", l)), None)
            if row and meta.get("status") in STATUS and not re.search(rf"\|\s*{meta.get('status')}\s*\|", row):
                problems.append(f"INDEX.md의 {sid} 상태가 파일({meta.get('status')})과 다르다")
            jira = meta.get("jira")
            if row and jira not in (None, "", "null") and jira not in row:
                problems.append(f"INDEX.md의 {sid} Jira 칸이 파일({jira})과 다르다")
            qtable = secs.get("미결 질문", "")
            for q in set(re.findall(r"\b(Q\d+) 결정 후 확정", secs.get("인수조건", ""))):
                if not re.search(rf"\|\s*{q}\s*\|", qtable):
                    problems.append(f"{rel}: 인수조건이 {q}를 가리키는데 미결 질문 표에 없다")
            if len(acs) > 7:
                problems.append(f"{rel}: 인수조건 {len(acs)}개, 7개를 넘으면 스토리를 나눈다")
            epic_story_ids.setdefault(eid, set()).add(sid)
    for eid, (ed, listed) in epic_listed.items():
        actual = epic_story_ids.get(eid, set())
        if listed != actual:
            problems.append(f"{ed}/epic.md 스토리 목록이 실제 파일과 다르다: 빠짐 {sorted(actual - listed)}, 없는 것 {sorted(listed - actual)}")
    nm = re.search(r"다음 번호:\s*E(\d+),\s*US-(\d+)", index)
    if index and not nm:
        problems.append("INDEX.md에 '다음 번호: Exx, US-xx' 줄이 없다")
    elif nm:
        max_e = max([int(x[1:]) for x in epic_listed] or [0])
        max_s = max([int(x[3:]) for x in ids] or [0])
        if int(nm.group(1)) <= max_e or int(nm.group(2)) <= max_s:
            problems.append(f"INDEX.md의 다음 번호가 이미 쓴 번호 이하다 (최대 E{max_e:02d}, US-{max_s:02d})")
    for w in warnings:
        print(f"  WARN {w}")
    for p in problems:
        print(f"  {p}")
    print(f"BACKLOG CHECK {'OK' if not problems else 'FAIL'} epics={epics} stories={nstories} problems={len(problems)}")
    return 0 if not problems else 1


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = os.path.abspath(args[0] if args else ".")
    if "--sources" in sys.argv or "--write-sources" in sys.argv:
        keep = sys.argv[sys.argv.index("--keep") + 1:] if "--keep" in sys.argv else []
        root = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.abspath(".")
        sys.exit(sources_mode(root, "--write-sources" in sys.argv, keep))
    sys.exit(main(root))
