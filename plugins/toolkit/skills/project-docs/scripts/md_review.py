"""Markdown 검토 양식, 원본 지문과 승인된 문서만 담은 CSV 입력 묶음."""
import hashlib
import io
import json
import re
import tokenize
from pathlib import Path

import docs_state as ds
import md_data
import design_boards
from check_consistency import NO_EVIDENCE


DEPS = {key: deps for key, _, _, deps in ds.DOCS}
DEPS[ds.NEEDS] = []


def source(out, key):
    if key not in ds.ORDER:
        raise ValueError(f"문서 키 오류 {key}")
    folder = "" if key == ds.NEEDS else "csv" if key.startswith("V") else "dev"
    return Path(out) / "md" / folder / (ds.page_id(key) + ".md")


def _digest(*values):
    return hashlib.sha256(json.dumps(values, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _python_input(raw, last):
    """마지막 인용 뒤의 일반 주석만 지운다. 코드 위치와 지시문은 보존한다."""
    lines = raw.split(b"\n")
    try:
        for token in tokenize.tokenize(io.BytesIO(raw).readline):
            line, col = token.start
            if (token.type == tokenize.COMMENT and line > last and not token.line[:col].strip()
                    and not re.search(r"#!|coding[:=]|noqa|type:|pragma|fmt:|pylint|pyright|ruff", token.string, re.I)):
                lines[line - 1] = b""
    except (tokenize.TokenError, SyntaxError, UnicodeError):
        return hashlib.sha256(raw).hexdigest()
    return hashlib.sha256(b"\n".join(lines).rstrip(b"\r\n")).hexdigest()


def _worktree(root, out):
    """검토 중 변경을 찾는다. 승인한 뒤에는 검토자가 명시한 원본만 추적한다."""
    head = ds.git(root, "rev-parse", "HEAD")
    if head:
        changed = ds.changed(root, head)
        if changed is None:
            raise ValueError("검토 시점의 변경 목록 조회 실패")
        files = (root / p for p in changed)
    else:
        files = (p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)
    paths = (str(p.relative_to(root)) for p in files if not p.is_relative_to(out))
    return head, ds.git(root, "show-ref", "--tags"), {p: ds.source_digest(root, p) for p in paths}


def _read(path):
    if not path.is_file():
        raise ValueError(f"파일 없음 {path.name}")
    return path.read_text(encoding="utf-8")


def _sections(text):
    parts = re.split(r"^[ \t]*##[ \t]+([^\n]+)$", text, flags=re.M)
    if len(parts) == 1:
        raise ValueError("## 보드 제목 누락")
    return parts[0].strip(), [(name.strip(), body) for name, body in zip(parts[1::2], parts[2::2])]


class _Review:
    """한 작업 안에서만 같은 파일과 상위 문서의 검증 결과를 공유한다."""

    def __init__(self, root, out):
        self.root, self.out = Path(root).resolve(), Path(out).resolve()
        self.valid, self.origins = {}, {}
        self.facts, self.files = {}, {}
        self.upgrades = {}
        self.reference_ids = {}
        state = ds.load(self.out) if Path(ds.state_path(self.out)).is_file() else {}
        self.version = [ds.cur_version(state), state.get("since"), state.get("since_tag")]
        self.rounds = {k: ds.review_round(d) for k, d in state.get("docs", {}).items() if ds.review_round(d)}

    def path(self, key, review=False):
        path = source(self.out, key)
        if review:
            path = self.out / "md/reviews" / path.name
        if path.resolve() != path:
            raise ValueError(f"{key} 심볼릭 링크 경로")
        return path

    def parents(self, key):
        # 제공 정보는 전체 업무 문서의 미결 사항을 모은다. 자동 생성 목록은 제외한다.
        deps = ds.KEYS[1:] if key == ds.NEEDS else DEPS[key]
        return {k: self.verify(k)[0] for k in deps
                if key.startswith("V") or self.path(k).exists()}

    def header(self, key, text, parents):
        tree = None if key.startswith("V") else _worktree(self.root, self.out)
        version = self.version if key in ds.VERSION_DOCS else None
        suffix = " " + self.rounds[key] if key in self.rounds else ""
        return f"# 검토 {key} {_digest(text, parents, tree, version)}" + suffix

    def current(self, key, proof):
        return key not in self.rounds or proof.partition("\n")[0].endswith(" " + self.rounds[key])

    def has_reference(self, owner, location):
        text = self.valid[owner][1]
        if not re.fullmatch(r"[A-Z]+-[A-Z0-9-]+", location):
            return location in text
        if owner not in self.reference_ids:
            self.reference_ids[owner] = set(re.findall(r"[A-Za-z0-9_-]+", text))
        return location in self.reference_ids[owner]

    def evidence(self, key, title, body, parents):
        refs, fields, omissions = [], {}, []
        for line in body.strip().splitlines():
            if not line.strip():
                continue
            label, _, value = line.strip().partition(":")
            value = value.strip()
            if value in NO_EVIDENCE or ds.SECRET_RE.search(value):
                raise ValueError(f"{key} {title} 검토 값 누락 또는 비밀값")
            if label == "- 근거":
                refs.append(value)
            elif label == "- 제외":
                omissions.append("제외 " + value)
            elif label in ("- 대조", "- 판정") and label not in fields:
                fields[label] = value
            else:
                raise ValueError(f"{key} {title} 검토 보류 또는 형식 오류 {label}")
        if not refs or "- 대조" not in fields or fields.get("- 판정") not in ("일치", "미확인 명시"):
            raise ValueError(f"{key} {title} 독립 검토 미완료")
        approved = []
        for ref in refs:
            owner, _, location = ref.partition(":")
            if location.strip() in NO_EVIDENCE:
                raise ValueError(f"{key} {title} 근거 위치 누락")
            if owner in parents:
                if not self.has_reference(owner, location):
                    raise ValueError(f"{key} {title} 상위 문서에 근거 없음 {ref}")
                ref = "기록:" + ref
            elif key.startswith("V") and (owner != "기록" or not re.fullmatch(r"[\w.-]+", location)):
                raise ValueError(f"{key} CSV 근거는 상위 문서와 원기록만 허용")
            approved.append(ref)
        if key.startswith("V") and not any(r.partition(":")[0] in parents for r in refs):
            raise ValueError(f"{key} {title} 상위 문서 근거 누락")
        return {"source": approved[0], "inputs": approved[1:], "result": fields["- 판정"],
                "checked": ", ".join([fields["- 대조"], *omissions])}

    def input_origins(self, key, origins, locations):
        basis = dict(origins)
        for path, refs in locations.items():
            numbers = [re.fullmatch(r"L?(\d+)(?:[-~]L?(\d+))?(?::\d+)?", loc.strip()) for loc in refs]
            if any(numbers):
                if path not in self.files:
                    raw = (self.root / path).read_bytes()
                    if hashlib.sha256(raw).hexdigest() != origins[path]:
                        raise ValueError(f"{key} 검토 중 근거 변경 {path}")
                    self.files[path] = len(raw.splitlines()), raw if path.endswith(".py") else None
                count, python = self.files[path]
                end = 0
                for match in filter(None, numbers):
                    first, last = int(match[1]), int(match[2] or match[1])
                    if not 1 <= first <= last <= count:
                        raise ValueError(f"{key} 근거 줄 범위 오류 {path}:{match[0]}")
                    end = max(end, last)
                if python and all(numbers):
                    basis[path] = _python_input(python, end)
            if key in ds.HISTORY_DOCS and path == ds.HISTORY:
                basis.pop(path)
        return basis

    def validate(self, key, proof, issuing, previous=None):
        text = _read(self.path(key))
        parents = self.parents(key)
        header, rows = _sections(proof)
        titles = [name for name, _ in _sections(text)[1]]
        if titles != [name for name, _ in rows]:
            raise ValueError(f"{key} 검토 범위와 보드 제목 또는 순서 불일치")
        evidence = [self.evidence(key, title, body, parents) for title, body in rows]
        if key == "V14":
            md_data.check_template(key, md_data.parse(key, text))
        if key in ds.EXEC_DOCS:
            for board, row in zip(md_data.parse(key, text), evidence):
                records = {ref[3:] for ref in [row["source"], *row["inputs"]]
                           if re.fullmatch(r"기록:[\w.-]+", ref)}
                for head, data, _ in board.rows:
                    fields = dict(zip(head, data))
                    if "증적" in fields and fields.get("판정") not in (None, "", "미수행"):
                        if fields["증적"] not in records:
                            raise ValueError(f"{key} {data[0]} 수행 증적과 일치하는 기록:식별자 필요")
        origins, locations = {}, {}
        for row in evidence:
            for ref in [row["source"], *row["inputs"]]:
                owner, _, location = ref.partition(":")
                if owner == "기록":
                    continue
                if owner != "git":
                    locations.setdefault(owner, []).append(location)
                path = ref if owner == "git" else owner
                if path not in self.origins:
                    if owner != "git":
                        file = (self.root / path).resolve()
                        if (file in (self.out / "docs-state.json", self.out / "INDEX.md", self.out / "project/canvas.json")
                                or file.is_relative_to(self.out / "md") and file.suffix == ".md"
                                or file.parent == self.out / "project" and file.name.endswith(".dc.html")
                                or file.parent == self.out / "html" and file.suffix == ".html"
                                or file.parent == self.out / "pdf" and file.suffix == ".pdf"):
                            raise ValueError(f"{key} 발행 산출물은 근거로 사용할 수 없음 {ref}")
                    self.origins[path] = ds.source_digest(self.root, path)
                if not self.origins[path]:
                    raise ValueError(f"{key} 근거 파일 또는 Git 기준 없음 {ref}")
                origins[path] = self.origins[path]
        if key in ds.HISTORY_DOCS and (self.root / ds.HISTORY).is_file():
            origins[ds.HISTORY] = ds.source_digest(self.root, ds.HISTORY)
            locations.setdefault(ds.HISTORY, [])
        if key == "05":
            for board, row in zip(md_data.parse(key, text), evidence):
                paths = {ref.partition(":")[0] for ref in [row["source"], *row["inputs"]]}
                for capture in design_boards.originals(board):
                    if capture[5] not in paths or origins.get(capture[5]) != capture[6]:
                        raise ValueError(f"05 {board.title} 검토 근거에 원본 PNG와 같은 파일 필요")
        if issuing and header != self.header(key, text, parents):
            raise ValueError(f"{key} 검토 양식 발행 후 입력 변경")
        # 자체 승인은 검토표와 원본 전체를 봉인한다. 사용처에는 검증된 사실만 전파한다.
        inputs = []
        if key in ds.VERSION_DOCS:
            inputs.append(self.version)
        if key in {"01", "05", "15"} or key in md_data.OVERVIEWS:
            inputs.append((md_data.TEMPLATES / "documents" / self.path(key).name).read_text(encoding="utf-8"))
        inherited = {k: self.facts[k] for k in parents}
        basis = self.input_origins(key, origins, locations)
        facts = [[line.strip() for line in body.splitlines() if line.strip().startswith(("- 근거:", "- 판정:", "- 제외:"))]
                 for _, body in rows]
        self.facts[key] = _digest(text, inherited, facts, basis, *inputs)
        stamp = _digest(text, inherited, proof, origins, *inputs)
        # 기존 승인은 저장 당시 사용한 상위 승인 전체와도 대조한다.
        if previous and previous != "# 승인 " + stamp and parents:
            legacy = _digest(text, parents, proof, origins, *inputs)
            if previous == "# 승인 " + legacy:
                self.upgrades[key] = "# 승인 " + stamp + "\n" + proof
            stamp = legacy
        return stamp, text, evidence, list(origins)

    def verify(self, key):
        if key not in self.valid:
            stamp, _, proof = _read(self.path(key, review=True)).partition("\n")
            if not stamp.startswith("# 승인 ") or not self.current(key, proof):
                raise ValueError(f"{key} 재검토 필요")
            result = self.validate(key, proof, False, stamp)
            if stamp != "# 승인 " + result[0]:
                raise ValueError(f"{key} 검토 후 본문, 근거 또는 상위 문서 변경")
            self.valid[key] = result
        return self.valid[key]


def form(root, out, key):
    review = _Review(root, out)
    text = _read(review.path(key))
    header = review.header(key, text, review.parents(key))
    return header + "".join(f"\n\n## {title}\n- 근거:\n- 대조:\n- 판정:" for title, _ in _sections(text)[1]) + "\n"


def approve(root, out, key, review_path):
    if Path(ds.state_path(out)).exists() and ds.load(out).get("frozen"):
        raise ValueError("동결된 버전은 고치지 않는다")
    review = _Review(root, out)
    proof = _read(Path(review_path))
    path = review.path(key, review=True)
    try:
        stamp = review.validate(key, proof, True)[0]
    except ValueError:
        # 최신 양식의 재검토에 실패하면 이전 승인으로 발행하지 않는다.
        if path.is_file() and proof.partition("\n")[0] == form(root, out, key).partition("\n")[0]:
            path.write_text("# 재검토 필요\n" + _read(path).partition("\n")[2], encoding="utf-8")
        raise
    if path.is_file():
        # 발급 시점만 달라진 유효한 승인본은 보존해 사용처의 재검토를 피한다.
        previous, _, saved = _read(path).partition("\n")
        if (previous.startswith("# 승인 ") and saved.startswith(f"# 검토 {key} ") and review.current(key, saved)
                and saved.partition("\n")[2] == proof.partition("\n")[2]
                and previous == "# 승인 " + review.validate(key, saved, False, previous)[0]):
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# 승인 {stamp}\n" + proof, encoding="utf-8")


def check(root, out, key):
    _Review(root, out).verify(key)


def check_many(root, out, keys):
    review, issues = _Review(root, out), {}
    for key in keys:
        try:
            review.verify(key)
        except (ValueError, OSError) as e:
            issues[key] = str(e)
    return issues


def packet(root, out, key, dest):
    review = _Review(root, out)
    source(out, key)
    parents = review.parents(key)
    folder = Path(dest)
    if folder.is_symlink() or folder.exists() and not folder.is_dir():
        raise ValueError("자료 전달용 빈 폴더 필요")
    folder.mkdir(parents=True, exist_ok=True)
    files = {folder / source(out, k).name: review.valid[k][1].encode() for k in parents}
    existing = set(folder.iterdir())
    if existing:
        if existing != files.keys() or any(p.is_symlink() or not p.is_file() or p.stat().st_nlink != 1
                                           or p.read_bytes() != files[p] for p in existing):
            raise ValueError("기존 입력이 달라 새 빈 폴더 필요")
        return
    for path, content in files.items():
        with path.open("xb") as handle:
            handle.write(content)


def records(root, out, boards_by_key, upgrades=None):
    review, result = _Review(root, out), {}
    for key, boards in boards_by_key.items():
        _, _, rows, paths = review.verify(key)
        if len(rows) != len(boards):
            raise ValueError(f"{key} 검토 보드 수 불일치")
        result[key] = ([p for p in paths if not p.startswith("git:")],
                       {b["file"]: row for b, row in zip(boards, rows)})
    if upgrades is not None:
        upgrades.update(review.upgrades)
    return result


def record(root, out, key, boards):
    return records(root, out, {key: boards})[key]
