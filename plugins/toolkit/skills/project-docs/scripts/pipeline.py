#!/usr/bin/env python3
"""project-docs의 Markdown 작성, 독립 검토, 검증 후 발행."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import build_html
import check_consistency
import check_coverage
import docs_state as ds
import md_data
import md_render
import md_review
import measure_heights
import print_docs


def load_docs(out, keys, secrets=()):
    docs = {}
    for key in keys:
        text = md_review.source(out, key).read_text(encoding="utf-8")
        if any(value in text for value in secrets):
            raise ValueError(f"{key} 시크릿 .env의 실제 값이 들어 있다")
        docs[key] = md_data.parse(key, text)
    return docs


def survey(out):
    path = out / "md/inventory.md"
    return md_data.inventory(path) if path.is_file() else {}


def seed(root, out, key):
    path = md_review.source(out, key)
    if path.exists():
        raise ValueError(f"{path.name} 이미 존재. 기존 MD를 갱신한다")
    if key.startswith("V"):
        problems = md_review.check_many(root, out, md_review.DEPS[key])
        if problems:
            raise ValueError(str(problems))
    template = (md_data.TEMPLATES / "documents" / path.name).read_text(encoding="utf-8")
    if key in check_consistency.PAIRS:
        plan, _ = check_consistency.PAIRS[key]
        rows = md_data.execution_rows(key, load_docs(out, [plan])[plan])
        template = re.sub(r"(### 실행 기록\n\n)(?:\|.*\n){2}", lambda m: m[1] + rows + "\n", template)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(template)
    print(path)


def validate_input(out, key, root, secrets, cache=None, hints=False):
    keys = [key]
    if key.startswith("V"):
        keys += md_review.DEPS[key]
    elif key in ("02", "05", "15"):
        keys += [k for k in md_review.DEPS[key] if md_review.source(out, k).is_file()]
    elif key == "04" and md_review.source(out, "02").is_file():
        keys.append("02")
    if cache is None:
        cache = {}
    cache.update(load_docs(out, [k for k in keys if k not in cache], secrets))
    docs = {k: cache[k] for k in keys}
    md_data.validate(docs, survey(out), key, root, hints=hints)
    if key in ds.EXEC_DOCS:
        md_data.execution_history(out, key, docs[key], ds.load(out)["docs"].get(key, {}))
    return docs


def measure(root, work, files):
    args = ["--root", str(root), "--out", str(work), "--files", ",".join(files)]
    if not shutil.which("ego-browser") or measure_heights.main(args):
        raise ValueError("브라우저 실측 미완료")


def check_input(out, key, root, layout=False, state=None):
    secrets = ds.env_secrets(root)
    # 05는 렌더링할 때 capture_html이 원본을 읽어 크기와 SHA256까지 검사한다.
    docs = validate_input(out, key, None if key == "05" else root, secrets, hints=True)
    state = state or ds.live(out)
    old = state["docs"].get(key, {})
    entry = {"written": old.get("written", ""), "release_tag": old.get("release_tag")}
    if layout and not entry["written"]:
        entry["written"] = ds.git(root, "rev-parse", "HEAD") or ""
    preview = dict(state, docs={key: entry})
    errors, boards = [], {}
    for _, board, raw in md_render.render(docs, preview, state.get("prefix") or "DOC", root, only=key):
        sc = ds.Scan()
        sc.feed(raw)
        errors.extend(ds.board_problems(key, board["file"], sc, raw, secrets))
        if layout:
            boards[board["file"]] = raw
    if errors:
        raise ValueError("\n".join(errors))
    if layout:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            project.mkdir()
            for name, raw in boards.items():
                (project / name).write_text(raw, encoding="utf-8")
            measure(root, tmp, boards)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def outputs(state):
    yield "INDEX.md"
    yield "html/index.html"
    yield "project/canvas.json"
    for key, st in state["docs"].items():
        for board in st["boards"]:
            yield "project/" + board["file"]
        name = build_html.page_filename({"id": ds.page_id(key), "name": ds.page_name(key)})
        yield "html/" + name
        if state.get("pdf"):
            yield "pdf/" + name[:-5] + ".pdf"


def stale_outputs(out, state):
    if not state.get("md_format"):
        return []
    saved = state.get("outputs", {})
    return [name for name in outputs(state) if not (out / name).is_file()
            or name in saved and fingerprint(out / name) != saved[name]]


def build(root, out, state, complete, prefix, pdf=False, screened=None):
    active = [k for k in ds.ORDER if ds.in_scope(state, k) and md_review.source(out, k).exists()]
    required = set(state["docs"])
    if complete:
        required.update(k for k in ds.ORDER if ds.in_scope(state, k))
    if "00" in active:
        required.add("needs")
    if not active or required - set(active):
        raise ValueError("원본 누락 또는 범위 변경 " + ", ".join(sorted(required - set(active))))
    if ds.blocked_docs(state):
        raise ValueError("검토 실패가 남은 실행. 재계획 필요")
    screen = ds.screening(root, out, state)
    if screen and screened != screen["digest"]:
        raise ValueError("미분류 변경. DS plan의 screen을 대조한 뒤 --screened <digest> 필요")
    head = ds.git(root, "rev-parse", "HEAD")
    if not head:
        raise ValueError("기준 커밋 없음")
    target, tag = ds.target_commit(root)
    problems = md_review.check_many(root, out, active)
    if problems:
        raise ValueError("\n".join(f"{k} {e}" for k, e in problems.items()))
    inventory = survey(out)
    docs = load_docs(out, active, ds.env_secrets(root))
    md_data.validate(docs, inventory, root=root)
    prefix = prefix or state.get("prefix") or re.sub("[^A-Z0-9]", "", root.name.upper()) or "DOC"
    if not re.fullmatch(r"[A-Z][A-Z0-9]*", prefix) or state.get("prefix", prefix) != prefix:
        raise ValueError("문서 번호 접두어는 영문 대문자로 시작하고 기존 번호를 유지한다")
    if any(ds.id_owner(prefix + "-" + k) != "00" for k in ds.KEYS):
        raise ValueError("문서 번호가 다른 ID와 충돌한다. --prefix 지정 필요")
    staged = dict(state, docs={}, prefix=prefix, screen_base=head)
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+\.dc\.html", b["file"])
           for st in state["docs"].values() for b in st["boards"]):
        raise ValueError("등록된 보드 이름 오류")
    staged.pop("run", None)
    staged.pop("md_format", None)
    for key in active:
        old = state["docs"].get(key, {})
        sha = fingerprint(md_review.source(out, key))
        changed = old.get("md_sha") != sha or (key in ds.VERSION_DOCS and old.get("version") != ds.cur_version(state))
        commit = head
        if key == "09":  # 태그 없는 저장소는 09를 다시 쓴 릴리스 갱신에서만 대상 커밋을 옮긴다
            commit = target if tag or changed or not old.get("commit") else old["commit"]
        st = {"page": ds.page_id(key), "boards": [], "status": "자체 승인", "reviewed": True,
              "md_sha": sha, "commit": commit, "written": commit if changed else old["written"],
              "release_tag": tag if changed else old.get("release_tag"), "version": ds.cur_version(state) if changed else old.get("version")}
        if key in ds.EXEC_DOCS:
            st["executions"] = md_data.execution_history(out, key, docs[key], old)
        staged["docs"][key] = st
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        project = work / "project"
        project.mkdir()
        origins = {}
        for key, board, raw in md_render.render(docs, staged, prefix, root):
            origins[board["file"]] = board.pop("source")
            staged["docs"][key]["boards"].append(board)
            (project / board["file"]).write_text(raw, encoding="utf-8")
        upgrades = {}
        proofs = md_review.records(root, out, {k: [{"file": b.name} for b in group] for k, group in docs.items()}, upgrades)
        for key, (paths, evidence) in proofs.items():
            st = staged["docs"][key]
            st["sources"] = paths
            st["review_sha"] = fingerprint(out / "md/reviews" / md_review.source(out, key).name)
            pages = {b["file"]: evidence[origins[b["file"]]] for b in st["boards"]}
            st["evidence"] = ds.review_record(root, project, st["boards"], json.dumps(pages))
            tracked = ds.sources(root, key, st)
            if tracked and key != "09":
                changes = ds.source_changes(root, project, st["commit"], tracked)
                if changes:
                    st["worktree"] = ds.snapshot(root, changes)
            previous = state["docs"].get(key, {}).get("boards", [])
            if previous and key not in ds.RAW:
                prior = {ident for b in previous if (out / "project" / b["file"]).exists()
                         for ident in ds.scan(out / "project" / b["file"])[0].ids if ds.id_owner(ident) == key}
                missing = prior - {i for b in docs[key] for i in b.ids}
                if missing and key != "00":
                    raise ValueError(f"{key} 기존 ID 누락 {sorted(missing)}")
        ds.save(work, staged)
        args = argparse.Namespace(root=str(root), out=str(work), title=root.name + " 프로젝트 문서",
                                  complete=complete, inventory=None)
        if inventory:
            args.inventory = str(work / "inventory.json")
            Path(args.inventory).write_text(json.dumps({k: v for k, v in inventory.items() if k in active}))
        canvas = out / "project/canvas.json"
        try:
            metadata = json.loads(canvas.read_text(encoding="utf-8")) if canvas.is_file() else {}
        except ValueError:
            metadata = {}
        created = metadata.get("createdOnFiles") if isinstance(metadata, dict) else None
        ds.cmd_canvas(args, created)
        ds.cmd_stamp(args)
        if ds.cmd_verify(args) or ds.cmd_lint(args):
            raise ValueError("최종 검증 실패")
        old_heights = {b["file"]: b["h"] for st in state["docs"].values() for b in st["boards"]}
        changed_files = []
        for st in staged["docs"].values():
            for b in st["boards"]:
                name = b["file"]
                old = out / "project" / name
                if 0 < old_heights.get(name, 0) <= measure_heights.MAX_H and old.is_file() and old.read_bytes() == (project / name).read_bytes():
                    b["h"] = old_heights[name]
                else:
                    changed_files.append(name)
        if old_heights:
            ds.save(work, staged)
            ds.cmd_canvas(args)
        if changed_files:
            measure(root, work, changed_files)
        if build_html.main(["--out", str(work)]):
            raise ValueError("HTML 빌드 실패")
        if pdf or state.get("pdf"):
            print_docs.export(work)
        index = ["# " + root.name + " 프로젝트 문서", "", "[프로젝트 문서 열기](html/index.html)", ""]
        index.extend(f"- [{ds.page_name(k)}]({md_review.source(out, k).relative_to(out)})" for k in active)
        (work / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
        staged = ds.load(work)
        staged["md_format"] = 1
        staged["pdf"] = pdf or state.get("pdf", False)
        staged["outputs"] = {name: fingerprint(work / name) for name in outputs(staged)}
        staged["screen_dirty"] = ds.unmapped(root, out, staged, head)
        if (ds.live(out) != state or ds.screening(root, out, state) != screen
                or md_review.check_many(root, out, active) or inventory != survey(out) or any(
                fingerprint(md_review.source(out, k)) != st["md_sha"] or
                fingerprint(out / "md/reviews" / md_review.source(out, k).name) != st["review_sha"]
                for k, st in staged["docs"].items())):
            raise ValueError("빌드 도중 입력 변경")
        # 검증을 마친 구형 승인만 본문을 보존한 채 발행과 함께 교체한다.
        for key, upgraded in upgrades.items():
            path = work / "md/reviews" / md_review.source(out, key).name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(upgraded, encoding="utf-8")
            staged["docs"][key]["review_sha"] = fingerprint(path)
        ds.save(work, staged)
        if ds.git(root, "rev-parse", "HEAD") != head or ds.target_commit(root) != (target, tag):
            raise ValueError("빌드 도중 기준 커밋 또는 릴리스 태그 변경. DS plan으로 영향 범위를 다시 확인한다")
        publish(work, out, state)


def publish(work, out, state):
    """검사가 모두 끝난 후 관리하는 파일만 교체한다. 실패하면 기존 파일을 복원한다."""
    files = [f.relative_to(work) for d in ("project", "html") for f in (work / d).iterdir()]
    files += [f.relative_to(work) for f in (work / "pdf").glob("*.pdf")]
    files += [f.relative_to(work) for f in (work / "md/reviews").glob("*.md")]
    files += [Path("INDEX.md"), Path("docs-state.json")]
    removed = {Path("project") / b["file"] for st in state["docs"].values() for b in st["boards"]} - set(files)
    backup = work / "previous"
    done = []
    try:
        for rel in [*removed, *files]:
            dest = out / rel
            if dest.is_symlink() or dest.parent.is_symlink() or dest.is_dir():
                raise ValueError(f"출력 파일 경로 오류 {rel}")
            if dest.exists() and rel not in removed and dest.read_bytes() == (work / rel).read_bytes():
                continue
            if dest.exists():
                (backup / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, backup / rel)
            done.append(rel)
            if rel in removed:
                dest.unlink()
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                (work / rel).replace(dest)
    except BaseException:
        for rel in reversed(done):
            if (backup / rel).exists():
                (backup / rel).replace(out / rel)
            else:
                (out / rel).unlink(missing_ok=True)
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--out", type=Path, default=Path("docs/project-docs"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("seed", "form", "approve", "packet", "check"):
        p = sub.add_parser(cmd)
        p.add_argument("key", choices=ds.ORDER)
        if cmd in ("form", "approve", "packet"):
            p.add_argument("path", type=Path)
        if cmd in ("check", "form"):
            p.add_argument("--layout", action="store_true", help="임시 보드의 높이와 배치를 브라우저로 실측")
        if cmd == "form":
            p.add_argument("--fresh", action="store_true", help="이전 승인 항목을 채우지 않은 빈 양식")
    p = sub.add_parser("build")
    p.add_argument("--complete", action="store_true")
    p.add_argument("--prefix")
    p.add_argument("--pdf", action="store_true")
    p.add_argument("--screened", help="근거로 등록되지 않은 변경을 확인한 DS plan의 screen.digest")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    root = a.root.resolve()
    out = (root / a.out).resolve()
    try:
        state = ds.live(out)
        if not state.get("md_format") and any(st.get("boards") for st in state["docs"].values()):
            raise ValueError("이전 보드 원본 세트. 별도 출력 폴더에서 Markdown 검토 후 전환한다")
        if a.cmd == "build":
            build(root, out, state, a.complete, a.prefix, a.pdf, a.screened)
            print("PUBLISH OK", out / "html/index.html")
        elif a.cmd == "status":
            keys = [k for k in ds.ORDER if ds.in_scope(state, k) and md_review.source(out, k).exists()]
            missing = [k for k in ds.ORDER if ds.in_scope(state, k) and k not in keys and k not in state["docs"]]
            if missing:
                print("미작성", *missing)
            issues = md_review.check_many(root, out, keys)
            for k in ds.blocked_docs(state).intersection(keys):
                issues[k] = "검토 실패 또는 상위 문서 대기"
            stale = stale_outputs(out, state)
            if stale:
                print("재발행 필요", len(stale), *stale[:3])
            elif state.get("md_format") and "outputs" not in state:
                print("재발행 필요 기존 승인과 파생물 지문 전환")
            for k in state["docs"].keys() - set(keys):
                issues[k] = "기존 문서 원본 누락 또는 범위 변경"
                print(k, issues[k])
            for k in keys:
                st = state["docs"].get(k, {})
                changed = k not in issues and (st.get("md_sha") != fingerprint(md_review.source(out, k)) or
                    st.get("review_sha") != fingerprint(out / "md/reviews" / md_review.source(out, k).name))
                print(k, issues.get(k, "발행 대기" if changed else "검토 완료"))
            return int(bool(issues))
        elif not ds.in_scope(state, a.key) or a.key in ds.blocked_docs(state):
            raise ValueError(f"{a.key} 범위 밖 또는 보류")
        elif a.cmd == "seed":
            seed(root, out, a.key)
        elif a.cmd == "packet":
            secrets = ds.env_secrets(root)
            cache = {}
            for k in md_review.DEPS[a.key]:
                validate_input(out, k, root, secrets, cache)
            md_review.packet(root, out, a.key, a.path)
        else:
            if a.cmd == "approve":
                validate_input(out, a.key, root, ds.env_secrets(root))
                md_review.approve(root, out, a.key, a.path)
            else:
                check_input(out, a.key, root, a.layout, state)
            if a.cmd == "form":
                text = md_review.form(root, out, a.key, not a.fresh)
                with a.path.open("x", encoding="utf-8") as f:
                    f.write(text)
                reused = len(re.findall(r"^- 판정: \S", text, re.M))
                print("FORM OK", a.key, f"재사용 {reused}/{text.count(chr(10) + '## ')}")
            else:
                print(a.cmd.upper(), "OK", a.key)
        return 0
    except (OSError, ValueError, ds.Fail) as error:
        print(str(error) if str(error).startswith("FAIL ") else f"FAIL {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
