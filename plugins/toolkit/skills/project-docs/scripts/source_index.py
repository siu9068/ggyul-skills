"""실행별 작업 폴더에 탐색 위치를 모으고 현재 문서와 직접 상위 문서의 위치를 찾는다."""
import argparse
import functools
import hashlib
import json
import re
from pathlib import Path

import docs_state as ds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--tmp", required=True, type=Path)
    parser.add_argument("--doc", required=True, choices=[k for k in ds.KEYS if not k.startswith("V")])
    parser.add_argument("--add", action="append", nargs=3, metavar=("ID", "PATH", "LINE"))
    args = parser.parse_args()
    root = args.root.resolve()

    @functools.lru_cache(None)
    def inspect(name):
        path = root / name
        if (Path(name).is_absolute() or ".." in path.parts or path.resolve() != path
                or any(part.startswith(".") and part != ".github" for part in Path(name).parts)
                or re.search(r"secret|credential|password|private[-_]?key|id_(rsa|ed25519)|\.(key|pem|p12|pfx|jks)$", name, re.I)
                or ds.SECRET_RE.search(name) or not path.is_file()):
            return None, 0
        data = path.read_bytes()
        return hashlib.sha256(data).hexdigest(), len(data.splitlines())

    locations = {}
    deps = next(deps for k, _, _, deps in ds.DOCS if k == args.doc)
    for key in [args.doc] + ([] if args.add else deps):
        index = args.tmp / f"sources-{key}.json"
        if index.is_symlink():
            parser.error("탐색 목록 경로에 심볼릭 링크를 쓸 수 없다")
        if index.exists():
            for label, name, line, digest in json.loads(index.read_text(encoding="utf-8")):
                if digest and inspect(name)[0] == digest:
                    locations[key, label, name, line] = digest
    if not args.add:
        print(json.dumps(list(locations), ensure_ascii=False, separators=(",", ":")))
        return
    for label, name, line in args.add:
        name = str(Path(name))
        digest, count = inspect(name)
        if (not line.isdecimal() or not 1 <= int(line) <= count
                or not re.fullmatch(r"[\w.$-]{1,100}", label) or ds.SECRET_RE.search(label)):
            parser.error("저장 가능한 식별자, 소스 파일 상대 경로와 실제 줄 번호가 필요하다")
        locations[args.doc, label, name, int(line)] = digest
    rows = [[*key[1:], digest] for key, digest in locations.items()]
    (args.tmp / f"sources-{args.doc}.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
