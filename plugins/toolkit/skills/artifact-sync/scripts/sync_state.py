#!/usr/bin/env python3
"""Claude Design 캔버스와 로컬 사본의 동기화 상태를 판정한다. 표준 라이브러리만 쓴다.

manifest: <root>/.artifact/manifest.json
  {"version": 1, "artifacts": [{"id", "url", "title", "dir",
    "baseline": {"synced_at": str|null, "files": {"project/<path>": "<sha256>"}}}]}
로컬 원본: <root>/<dir>/project/**   기준 사본: <root>/.artifact/baseline/<id>/project/**
원격 목록: Artifact 도구 list(scope "files") 결과를 그대로 저장한 텍스트. project/ 줄의 sha256 앞부분만 쓴다.

명령
  check                                    manifest 검증
  status   [--id X] [--listing F | --remote-error MSG]
  pull     --id X --listing F --remote-dir D [--apply] [--accept-merge P ...] [--take-remote P ...]
  baseline --id X --listing F [--source DIR ...]
  lint     [--id X]                        push 전 형식 검사 (Design 타입의 조용히 실패하는 규칙)
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
URL_RE = re.compile(r"^https://claude\.ai/(artifact/[A-Za-z0-9]+|code/artifact/[0-9a-fA-F-]+)$")
LISTING_RE = re.compile(r'"(project/[^"]+)".*?sha256 ([0-9a-f]{16,64})')


class Fail(Exception):
    pass


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(project_dir):
    """project_dir 아래 파일을 {"project/<rel>": sha256}로. 점으로 시작하는 파일은 뺀다."""
    out = {}
    if not os.path.isdir(project_dir):
        return out
    for base, dirs, files in os.walk(project_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            if name.startswith("."):
                continue
            full = os.path.join(base, name)
            rel = os.path.relpath(full, project_dir).replace(os.sep, "/")
            out["project/" + rel] = sha(full)
    return out


def load_manifest(root):
    path = os.path.join(root, ".artifact", "manifest.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise Fail(f"manifest JSON 오류: {e}")
    problems = []
    arts = data.get("artifacts")
    if not isinstance(arts, list):
        raise Fail("manifest에 artifacts 배열이 없다")
    seen_id, seen_url = set(), set()
    real_root = os.path.realpath(root)
    for a in arts:
        aid, url, d = a.get("id"), a.get("url"), a.get("dir")
        if not isinstance(aid, str) or not ID_RE.match(aid):
            problems.append(f"id 형식 오류: {aid!r}")
        if not isinstance(url, str) or not URL_RE.match(url):
            problems.append(f"{aid}: url 형식 오류: {url!r}")
        if aid in seen_id:
            problems.append(f"id 중복: {aid}")
        if url in seen_url:
            problems.append(f"url 중복: {url}")
        seen_id.add(aid)
        seen_url.add(url)
        if not isinstance(d, str) or not d:
            problems.append(f"{aid}: dir 없음")
        elif not os.path.realpath(os.path.join(root, d)).startswith(real_root + os.sep):
            problems.append(f"{aid}: dir가 프로젝트 밖을 가리킨다: {d}")
        b = a.get("baseline")
        if not isinstance(b, dict) or not isinstance(b.get("files", {}), dict):
            problems.append(f"{aid}: baseline 형식 오류")
    if problems:
        raise Fail("manifest 검증 실패:\n  " + "\n  ".join(problems))
    return data


def save_manifest(root, data):
    path = os.path.join(root, ".artifact", "manifest.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def pick(data, aid):
    arts = data["artifacts"]
    if aid:
        for a in arts:
            if a["id"] == aid:
                return a
        raise Fail(f"manifest에 id {aid}가 없다. 있는 id: {', '.join(x['id'] for x in arts) or '(없음)'}")
    if len(arts) == 1:
        return arts[0]
    raise Fail(f"대상이 여러 개다. id를 지정해라: {', '.join(x['id'] for x in arts)}")


def parse_listing(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    files = {p: h for p, h in LISTING_RE.findall(text)}
    if "project/canvas.json" not in files:
        raise Fail("원격 목록에 project/canvas.json이 없다. list(scope files) 결과 전체를 저장했는지 확인해라")
    return files


def diff(base, cur, prefix=False):
    """base(전체 해시)와 cur 비교. prefix=True면 cur 값은 해시 앞부분."""
    changed = []
    for p in sorted(set(base) | set(cur)):
        b, c = base.get(p), cur.get(p)
        if b is None:
            changed.append(("added", p))
        elif c is None:
            changed.append(("deleted", p))
        elif (not b.startswith(c)) if prefix else (b != c):
            changed.append(("modified", p))
    return changed


def judge(a, root, listing=None, remote_error=None):
    project = os.path.join(root, a["dir"], "project")
    base = a.get("baseline", {}).get("files", {})
    r = {"id": a["id"], "url": a["url"], "synced_at": a.get("baseline", {}).get("synced_at"),
         "local": None, "remote": None, "notes": []}
    if not r["synced_at"] or not base:
        r["state"] = "UNKNOWN"
        r["notes"].append("동기화 기준이 없다 (첫 pull 전이거나 pull 미완료)")
        return r
    if not os.path.exists(os.path.join(project, "canvas.json")):
        r["state"] = "LOCAL_MISSING"
        r["notes"].append(f"{a['dir']}/project/canvas.json 없음")
        return r
    local = scan(project)
    snap = os.path.join(root, ".artifact", "baseline", a["id"])
    missing_snap = [p for p in base if not os.path.exists(os.path.join(snap, p))]
    if missing_snap:
        r["notes"].append(f"기준 사본 누락 {len(missing_snap)}개: 양쪽 변경 시 3-way 병합 불가")
    r["local"] = diff(base, local)
    if remote_error:
        r["state"] = "REMOTE_UNAVAILABLE"
        r["notes"].append(remote_error)
        return r
    if listing is None:
        r["state"] = "LOCAL_DIRTY" if r["local"] else "LOCAL_CLEAN"
        return r
    r["remote"] = diff(base, listing, prefix=True)
    lc, rc = bool(r["local"]), bool(r["remote"])
    r["state"] = {(False, False): "IN_SYNC", (True, False): "LOCAL_CHANGED",
                  (False, True): "REMOTE_CHANGED", (True, True): "CONFLICT"}[(lc, rc)]
    return r


NEXT = {
    "UNINITIALIZED": "/artifact-sync-init <URL>",
    "LOCAL_MISSING": "git으로 project/를 복구한 뒤 다시 status (pull로 복구하지 않는다)",
    "UNKNOWN": "/artifact-sync-pull 로 기준을 다시 잡는다",
    "LOCAL_CLEAN": "필요하면 /artifact-sync-status --remote",
    "LOCAL_DIRTY": "push 전에 /artifact-sync-status --remote",
    "IN_SYNC": "없음",
    "LOCAL_CHANGED": "/artifact-sync-push",
    "REMOTE_CHANGED": "/artifact-sync-pull",
    "CONFLICT": "/artifact-sync-pull (변경 비교와 병합 검토)",
    "REMOTE_UNAVAILABLE": "URL, 로그인, 권한 확인",
}


def fmt(changes):
    if changes is None:
        return "NOT_CHECKED"
    if not changes:
        return "none"
    return ", ".join(f"{p[len('project/'):]}({k})" for k, p in changes)


def cmd_status(args):
    try:
        data = load_manifest(args.root)
    except Fail as e:
        print(f"ERROR: {e}\nSync status: ERROR\nRecommended action: .artifact/manifest.json을 손으로 고친다 (init을 다시 돌리지 않는다)")
        print("SYNC - ERROR local=0 remote=NOT_CHECKED")
        return 2
    if data is None:
        print("Sync status: UNINITIALIZED\nRecommended action: " + NEXT["UNINITIALIZED"])
        print("SYNC - UNINITIALIZED local=0 remote=NOT_CHECKED")
        return 0
    if args.listing or args.remote_error:
        targets = [pick(data, args.id)]
    else:
        targets = [pick(data, args.id)] if args.id else data["artifacts"]
    listing = parse_listing(args.listing) if args.listing else None
    for n, a in enumerate(targets):
        if n:
            print()
        r = judge(a, args.root, listing, args.remote_error)
        print(f"Artifact: {r['id']}  {r['url']}")
        print(f"Last sync: {r['synced_at'] or '-'}")
        print(f"Local changes: {fmt(r['local'])}")
        print(f"Remote changes: {fmt(r['remote'])}")
        for n in r["notes"]:
            print(f"Note: {n}")
        print(f"Sync status: {r['state']}")
        print(f"Recommended action: {NEXT[r['state']]}")
        rn = "NOT_CHECKED" if r["remote"] is None else len(r["remote"])
        print(f"SYNC {r['id']} {r['state']} local={len(r['local'] or [])} remote={rn}")
    return 0


def cmd_check(args):
    data = load_manifest(args.root)
    if data is None:
        print("CHECK UNINITIALIZED: .artifact/manifest.json 없음")
        return 0
    for a in data["artifacts"]:
        print(f"ID {a['id']} {a['url']} {a['dir']}")
    print(f"CHECK OK artifacts={len(data['artifacts'])}")
    return 0


def merge3(local, base, remote):
    """git merge-file로 3-way 병합. (깨끗한지, 결과 bytes)"""
    p = subprocess.run(["git", "merge-file", "-p", "-L", "local", "-L", "base", "-L", "remote",
                        local, base, remote], capture_output=True)
    if p.returncode < 0 or p.returncode > 127:
        raise Fail(f"git merge-file 실패: {p.stderr.decode(errors='replace')}")
    return p.returncode == 0, p.stdout


def cmd_pull(args):
    data = load_manifest(args.root)
    if data is None:
        raise Fail("manifest 없음. /artifact-sync-init 먼저")
    a = pick(data, args.id)
    listing = parse_listing(args.listing)
    project = os.path.join(args.root, a["dir"], "project")
    snap = os.path.join(args.root, ".artifact", "baseline", a["id"])
    base = a.get("baseline", {}).get("files", {})
    local = scan(project)
    remote_dir = args.remote_dir
    lch = {p: k for k, p in diff(base, local)}
    rch = {p: k for k, p in diff(base, listing, prefix=True)}
    plan = []
    for p in sorted(set(lch) | set(rch)):
        lk, rk = lch.get(p), rch.get(p)
        rfile = os.path.join(remote_dir, p)
        lfile = os.path.join(args.root, a["dir"], p)
        bfile = os.path.join(snap, p)
        if rk and rk != "deleted":
            if not os.path.exists(rfile):
                raise Fail(f"원격 변경 파일을 받지 않았다: {p} (remote-dir 안 {p})")
            if not sha(rfile).startswith(listing[p]):
                raise Fail(f"받은 파일 해시가 원격 목록과 다르다: {p}. 원격이 그 사이 바뀌었을 수 있다. 목록부터 다시")
        if not rk:
            plan.append({"path": p, "action": "keep-local", "local": lk})
        elif not lk:
            plan.append({"path": p, "action": "take-remote", "remote": rk})
        elif (lk == rk == "deleted") or (lk != "deleted" and rk != "deleted" and sha(lfile) == sha(rfile)):
            plan.append({"path": p, "action": "converged"})
        elif lk == "modified" and rk == "modified" and os.path.exists(bfile):
            clean, merged = merge3(lfile, bfile, rfile)
            out = os.path.join(remote_dir, "_merge", p)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as f:
                f.write(merged)
            plan.append({"path": p, "action": "merge-clean" if clean else "conflict",
                         "merged": out, "local": lk, "remote": rk})
        else:
            plan.append({"path": p, "action": "conflict", "local": lk, "remote": rk,
                         "reason": "기준 사본 없음" if not os.path.exists(bfile) else "추가/삭제 충돌"})
    accepted = set(args.accept_merge or [])
    unknown = accepted - {x["path"] for x in plan if x["action"] == "merge-clean"}
    if unknown:
        raise Fail(f"merge-clean이 아닌 경로는 --accept-merge 할 수 없다: {', '.join(sorted(unknown))}")
    forced = set(args.take_remote or [])
    unknown = forced - {x["path"] for x in plan if x["action"] in ("conflict", "merge-clean")}
    if unknown:
        raise Fail(f"conflict나 merge-clean이 아닌 경로는 --take-remote 할 수 없다: {', '.join(sorted(unknown))}")
    applied = []
    if args.apply:
        for x in plan:
            p = x["path"]
            dst = os.path.join(args.root, a["dir"], p)
            if x["action"] == "take-remote" or p in forced:
                if rch.get(p) == "deleted":
                    if os.path.exists(dst):
                        os.remove(dst)
                else:
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copyfile(os.path.join(remote_dir, p), dst)
                applied.append(p)
            elif x["action"] == "merge-clean" and p in accepted:
                shutil.copyfile(x["merged"], dst)
                applied.append(p)
    counts = {}
    for x in plan:
        counts[x["action"]] = counts.get(x["action"], 0) + 1
    print(json.dumps({"id": a["id"], "plan": plan, "applied": applied, "counts": counts},
                     ensure_ascii=False, indent=1))
    return 0


def cmd_baseline(args):
    data = load_manifest(args.root)
    if data is None:
        raise Fail("manifest 없음")
    a = pick(data, args.id)
    listing = parse_listing(args.listing)
    snap = os.path.join(args.root, ".artifact", "baseline", a["id"])
    sources = list(args.source or []) + [snap]
    chosen, missing = {}, []
    for p, prefix in sorted(listing.items()):
        for s in sources:
            cand = os.path.join(s, p)
            if os.path.isfile(cand) and sha(cand).startswith(prefix):
                chosen[p] = cand
                break
        else:
            missing.append(p)
    if missing:
        print(f"BASELINE REFUSED {a['id']}: 원격과 같은 내용을 찾지 못한 파일 {len(missing)}개")
        for p in missing:
            print(f"  {p}")
        return 3
    tmp = tempfile.mkdtemp(prefix=".baseline-", dir=os.path.join(args.root, ".artifact"))
    files = {}
    for p, src in chosen.items():
        dst = os.path.join(tmp, p)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        files[p] = sha(dst)
    if os.path.exists(snap):
        shutil.rmtree(snap)
    os.makedirs(os.path.dirname(snap), exist_ok=True)
    os.replace(tmp, snap)
    a["baseline"] = {"synced_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "files": files}
    save_manifest(args.root, data)
    print(f"BASELINE OK {a['id']} files={len(files)}")
    return 0


SEG_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")


def cmd_lint(args):
    data = load_manifest(args.root)
    if data is None:
        raise Fail("manifest 없음")
    a = pick(data, args.id)
    project = os.path.join(args.root, a["dir"], "project")
    problems = []
    try:
        with open(os.path.join(project, "canvas.json"), encoding="utf-8") as f:
            canvas = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"LINT FAIL {a['id']}: canvas.json: {e}")
        return 1
    boards = canvas.get("boards", {})
    order = canvas.get("order", [])
    local = scan(project)
    for b in boards:
        if f"project/{b}" not in local:
            problems.append(f"canvas.json boards에 있는데 파일이 없다: {b}")
    if set(order) != set(boards):
        problems.append("canvas.json order와 boards의 보드 목록이 다르다")
    for p in local:
        rel = p[len("project/"):]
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
    print(f"LINT {'OK' if not problems else 'FAIL'} {a['id']} problems={len(problems)}")
    return 0 if not problems else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    st = sub.add_parser("status")
    st.add_argument("--id")
    g = st.add_mutually_exclusive_group()
    g.add_argument("--listing")
    g.add_argument("--remote-error")
    pl = sub.add_parser("pull")
    pl.add_argument("--id")
    pl.add_argument("--listing", required=True)
    pl.add_argument("--remote-dir", required=True)
    pl.add_argument("--apply", action="store_true")
    pl.add_argument("--accept-merge", nargs="*")
    pl.add_argument("--take-remote", nargs="*")
    bl = sub.add_parser("baseline")
    bl.add_argument("--id")
    bl.add_argument("--listing", required=True)
    bl.add_argument("--source", nargs="*")
    li = sub.add_parser("lint")
    li.add_argument("--id")
    args = ap.parse_args(argv)
    args.root = os.path.abspath(args.root)
    try:
        return {"check": cmd_check, "status": cmd_status, "pull": cmd_pull, "baseline": cmd_baseline,
                "lint": cmd_lint}[args.cmd](args)
    except Fail as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
