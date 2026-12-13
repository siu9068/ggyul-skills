"""같은 실행에서 1차 대조를 마친 보드와 원본을 확인한다. 검토 승인은 기록하지 않는다."""
import argparse
import hashlib
import json
from pathlib import Path

import board_refs
import docs_state as ds


def fingerprint(root, out, key, evidence):
    state = ds.live(out)
    run = state.get("run", {}).get("id")
    head = ds.git(root, "rev-parse", "HEAD")
    if not run or not head or key in ds.blocked_docs(state):
        raise ds.Fail("실행과 기준 커밋, 검토 상태를 확인한다")
    proj = Path(ds.project_dir(out))
    docs = state["docs"]
    if proj.is_symlink():
        raise ds.Fail("보드 폴더를 확인한다")
    sources, upstream = set(), {}
    for doc, st in docs.items():
        if key not in ds.affected([doc]):
            continue
        if st.get("status") not in ds.DONE or not st.get("boards"):
            raise ds.Fail(f"{doc} 검토 미완료")
        sources.update(ds.sources(root, doc, st))
        boards = []
        for b in st["boards"]:
            file = b["file"]
            if Path(file).name != file or (proj / file).is_symlink() or not (proj / file).is_file():
                raise ds.Fail("보드 경로를 확인한다")
            boards.append([file, b["title"], None if doc == key else ds.board_digest(proj, file)])
        upstream[doc] = [st["page"], st.get("commit"), st.get("sources"), boards]

    proof = ds.read_result(evidence)
    rows = ds.review_record(root, proj, docs[key]["boards"], json.dumps(proof))
    hashes = {}
    for row in rows.values():
        if "extra" not in row:
            raise ds.Fail("추가 근거 목록이 없다")
        hashes.update(row["extra"])
        hashes[row["source"]] = row["origin"]

    if sources:
        paths = ds.git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard",
                       "--error-unmatch", "--", *sorted(sources))
        if not paths:
            raise ds.Fail("근거 경로의 전체 범위를 확인할 수 없다")
        for path in paths.rstrip("\0").split("\0"):
            if ":" in path:
                raise ds.Fail("근거 경로에 위치 구분자가 있다")
            if path not in hashes and not (root / path).resolve().is_relative_to(out):
                hashes[path] = ds.source_digest(root, path)
    if not all(hashes.values()):
        raise ds.Fail("확인할 수 없는 추가 근거가 있다")
    basis = [str(root), str(out), key, run, head, ds.target_commit(root), state.get("version"),
             state.get("scope"), proof, upstream, hashes]
    return {"basis": hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest(),
            "boards": {name: row["digest"] for name, row in rows.items()}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("save", "check"))
    parser.add_argument("--doc", choices=ds.KEYS, required=True)
    for opt in ("root", "out", "evidence", "snapshot"):
        parser.add_argument("--" + opt, type=Path, required=True)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    out = (root / args.out).resolve()
    proj = Path(ds.project_dir(out))
    try:
        current = fingerprint(root, out, args.doc, args.evidence)
        if args.mode == "save":
            preview = board_refs.run(out, args.doc, preview=True)
            current["links"] = {file: hashlib.sha256(text.encode()).hexdigest() for file, text in preview.items()}
            with args.snapshot.open("x", encoding="utf-8") as f:
                json.dump(current, f)
            print("SNAPSHOT OK", args.doc)
        else:
            previous = ds.read_result(args.snapshot)
            if current["basis"] != previous["basis"]:
                raise ds.Fail("실행, 근거 또는 상위 문서 변경")
            for file, digest in current["boards"].items():
                if digest == previous["boards"][file]:
                    continue
                if hashlib.sha256((proj / file).read_bytes()).hexdigest() != previous["links"].get(file):
                    raise ds.Fail(f"{file} 본문 변경")
            print("REVIEW LINKS", args.doc)
        return 0
    except (ds.Fail, OSError, ValueError, TypeError, KeyError) as e:
        print("REVIEW FULL", args.doc, e)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
