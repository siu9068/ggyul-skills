"""Regression checks for short atlases, verification labels and selective screenshots."""
import copy, json, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import build
from legacy import audit

base = json.loads((HERE / "evals/legacy/example.atlas.json").read_text(encoding="utf-8"))


def validate(d):
    build.errors.clear()
    build.warns.clear()
    build.validate(d, "/nonexistent")
    return [e for e in build.errors if "path not in repo" not in e]


small = copy.deepcopy(base)
for name in ("quiz", "glossary", "flows"):
    small[name]["items"] = small[name]["items"][:1]
small["codemap"]["tasks"] = small["codemap"]["tasks"][:1]
assert not any(e.startswith("quiz") for e in validate(small)), build.errors
assert not any(w.startswith(("quiz:", "glossary:", "flows:", "codemap.tasks:")) for w in build.warns)
small["quiz"]["items"] *= 4
assert not any(e.startswith("quiz") for e in validate(small))
assert not any("same position" in w for w in build.warns)
small["quiz"]["items"] = [dict(small["quiz"]["items"][0], answer=True)]
assert any("answer must be an index" in e for e in validate(small))
small["quiz"]["items"] = []
assert any(e.startswith("quiz") for e in validate(small))

for status in ("ran", "failed"):
    small["runbook"]["local"] = [{"cmd": "run", "status": status}]
    assert any(e.startswith("runbook.local") for e in validate(small))

for fields in ({"inferred": True, "checked": "read"}, {"evidence": ["file.py:1"]}):
    small["pitfalls"]["items"] = [dict(title="Check", what="A claim", **fields)]
    assert any(e.startswith("pitfalls[0]") for e in validate(small))

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "code.py").write_text("x = 1\n")
    (root / "src").mkdir()
    for path in ("../code.py", str(root / "code.py"), "src:1", "code.py:1-abc"):
        build.errors.clear()
        build.check_evidence("claim", {"evidence": [path]}, str(root))
        assert build.errors, path

assert not audit.needs_review({"severity": "medium", "grade": "WRONG"})
assert audit.needs_review({"severity": "medium", "grade": "PARTIAL", "needs_review": True})
assert audit.needs_review({"severity": "high", "grade": "MISSING"})
assert not audit.needs_review({"severity": "low", "grade": "PARTIAL"})

with tempfile.TemporaryDirectory() as tmp:
    from argparse import Namespace
    root = Path(tmp)
    batch = root / "batch"
    repo = root / "repo"
    repo.mkdir()
    batch.mkdir()
    atlas = root / "atlas.json"
    audit.dump(base, atlas)
    ids = [u["uid"] for u in audit.units(base)[:3]]
    audit.dump({"slices": {"slice-01": ids}, "source": audit.source_id(base, repo)}, batch / "manifest.json")
    audit.dump({"slice": "slice-01", "checked": "read", "checked_uids": ids, "not_checked_uids": [],
                "findings": [{"uid": uid, "grade": "WRONG", "severity": severity, "needs_review": i == 2}
                             for i, (uid, severity) in enumerate(zip(ids, ["medium", "high", "medium"]))]},
               batch / "res-slice-01.json")
    args = Namespace(dir=str(batch), repo=str(repo), atlas=str(atlas), per=12)
    audit.cmd_blocking(args)
    assert [f["uid"] for f in audit.load(batch / "verify-01.json")] == ids[1:]
    try:
        audit.cmd_tally(args)
    except SystemExit as ex:
        assert "Missing independent verification" in str(ex)
    else:
        raise AssertionError("No verifier read the high-risk findings")
    assert audit.load(atlas) == base

sections = ["process", "api", "states"]
assert list(build.shot_plan(sections, {"process": 2}, ["process"])) == [
    ("01-process-tab1.png", "only=process&tab=0"), ("01-process-tab2.png", "only=process&tab=1")]
assert len(list(build.shot_plan(sections, {"process": 2}, None))) == 5
assert list(build.shot_plan(sections, {}, ["top", "states"])) == [
    ("00-top.png", "only=top"), ("03-states.png", "only=states&tab=0")]
print("review checks ok")
