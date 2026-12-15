"""Read-only discovery regression tests. Run with python3 -B evals/test_discover.py."""
import json, subprocess, sys, tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from discover import discover


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()

    def write(name, content=""):
        file = root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)

    write("package.json", '{"workspaces":["apps/*"]}')
    write("pnpm-lock.yaml")
    write("apps/web/package.json", json.dumps({
        "dependencies": {"next": "1", "react": "1"}, "devDependencies": {"vitest": "1"},
        "scripts": {"test": "touch BAD", "test:unit": "vitest tests/unit", "test:e2e": "playwright test",
                    "test:unit:api": "touch BAD", "prepare": "touch BAD"}}))
    write("apps/web/tsconfig.json")
    write("apps/web/tests/unit/cart.test.ts")
    write("apps/web/tests/e2e/cart.test.ts")
    write("apps/web/test-ui/Account.test.ts")
    write("apps/web/node_modules/unrelated/package.json", "{}")
    write("apps/api/pyproject.toml", '[project]\ndependencies = ["fastapi", "pytest"]')
    write("apps/api/tests/test_api.py")
    write("apps/api/tests/test_unclassified.py")
    write("apps/api/.venv/pyproject.toml")
    write("docs/tests/unit/example/package.json", "{}")
    (root / "apps/web/link").symlink_to(root / "apps/api", target_is_directory=True)

    stacks = {s["path"]: s for s in discover(root, ".", ["unit", "api"])}
    assert set(stacks) == {".", "apps/web", "apps/api"}, stacks
    web = stacks["apps/web"]
    assert web["language"] == "typescript" and "next" in web["framework"].lower()
    assert "vitest" in web["runners"] and "test" in web["scripts"]
    assert web["commands"] == {"unit": ["pnpm run test:unit"]}, web
    assert web["tests"]["unit"] == ["apps/web/tests/unit/cart.test.ts"]
    assert "e2e" not in web["tests"]
    api = stacks["apps/api"]
    assert "pytest" in api["runners"] and "fastapi" in api["framework"].lower()
    assert api["tests"]["api"] == ["apps/api/tests/test_api.py"]
    assert not api["commands"] and not list(root.rglob("BAD"))
    narrowed, = discover(root, "apps/web/tests/unit", ["unit", "e2e"])
    assert not narrowed["commands"] and narrowed["tests"]["unit"] == web["tests"]["unit"]
    assert not narrowed["tests"].get("e2e")
    for target in ("..", "missing"):
        try: discover(root, target, ["unit"])
        except ValueError: continue
        raise AssertionError(target)

    for directory, manifest, content, runner, test in [
        ("native", "Cargo.toml", "[package]", "cargo test", "tests/smoke.rs"),
        ("server", "go.mod", "module demo", "go test", "smoke_test.go"),
        ("mobile", "build.gradle.kts", 'plugins { id("com.android.application") }\ntestImplementation("junit:junit:4")', "junit", "src/test/SmokeTest.kt"),
        ("mac", "Package.swift", "// swift-tools-version:6", "swift test", "Tests/SmokeTests.swift"),
    ]:
        write(directory + "/" + manifest, content)
        write(directory + "/" + test)
        row, = discover(root, directory, ["smoke"])
        assert runner in row["runners"] and row["tests"]["smoke"] == [directory + "/" + test], row

    write("other/package.json", '{"name":"nextgen","scripts":{"test:smoke":"node --test"}}')
    write("other/tests/APIContractTest.ts")
    write("other/tests/smoke.test.ts")
    other, = discover(root, "other", ["smoke", "api"])
    assert not other["framework"] and other["language"] == "typescript", other
    assert other["runners"] == ["node:test"] and other["tests"]["api"], other
    write("other/package.json", '{"scripts":null}')
    assert discover(root, "other", ["smoke"])[0]["commands"] == {}

    cli = [sys.executable, "-B", str(SCRIPTS / "discover.py"), "--root", str(root), "--target", "apps/web", "--levels", "01", "api"]
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    for _ in range(2):
        assert json.loads(subprocess.check_output(cli, cwd=root)) == [web]
        assert before == {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
print("ok")
