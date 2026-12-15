"""Check literal source discoveries independently of rendered coverage."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

from fixtures import STAYHUB, LEDGER

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from surfaces import scan


class Surfaces(unittest.TestCase):
    def discover(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for name, content in files.items():
                file = repo / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(content, encoding="utf-8")
            found = scan(repo)
            for items in found.values():
                for refs in items.values():
                    self.assertTrue(refs)
                    for ref in refs:
                        path, line = ref.rsplit(":", 1)
                        self.assertTrue(1 <= int(line) <= len(files[path].splitlines()))
            return found

    def test_stayhub(self):
        found = self.discover(STAYHUB)
        expected = json.loads((HERE / "keys/stayhub.json").read_text())
        self.assertEqual(set(found["endpoints"]), set(expected["endpoints"]))
        self.assertEqual(len(found["screens"]), 10)
        self.assertIn("/listings/[id]", found["screens"])

    def test_ledger(self):
        found = self.discover(LEDGER)
        self.assertEqual(found["endpoints"], {})
        self.assertEqual(set(found["screens"]), {
            "ledger import", "ledger categorize", "ledger report",
            "ledger doctor", "ledger rule add", "ledger rule list",
        })

    def test_nest_registration_and_uri(self):
        found = self.discover({
            "src/main.ts": """
                app.setGlobalPrefix('api', {
                  exclude: [{ path: '/ping', method: RequestMethod.GET }],
                });
                app.enableVersioning({ type: VersioningType.URI });
            """,
            "src/app.module.ts": "@Module({controllers: [Live, Status]}) export class AppModule {}",
            "src/status.controller.ts": """
                @Controller()
                export class Status {
                  @Get('ping') ping() {}
                  @Post('ping') post() {}
                  @Get('health') health() {}
                  @Head('health') head() {}
                  @Options('health') options() {}
                  @All('proxy') proxy() {}
                }
            """,
            "src/live.controller.ts": """
                @Controller({ path: 'studies/:id', version: '1' })
                export class Live {
                  @Get() list() {}
                  @Put('title') update() {}
                  @Post(DYNAMIC) dynamic() {}
                  // @Delete() gone() {}
                  /* @Patch() gone() {} */
                }
                @Controller('unused')
                export class Unregistered {
                  @Get() hidden() {}
                }
            """,
        })
        self.assertEqual(set(found["endpoints"]), {
            "GET /ping", "POST /api/ping", "GET /api/health",
            "HEAD /api/health", "OPTIONS /api/health", "ALL /api/proxy",
            "GET /api/v1/studies/:id", "PUT /api/v1/studies/:id/title",
        })

    def test_private_pages_and_unsupported_sources(self):
        page = "export default function Page() {}"
        found = self.discover({
            "src/app/(main)/users/[id]/page.tsx": page,
            "src/app/_internal/page.js": page,
            "src/app/@slot/page.jsx": page,
            "src/app/draft/page.js": "// " + page,
            "node_modules/example/app/page.tsx": page,
            "src/main.ts": "app.setGlobalPrefix(config.prefix);",
            "src/a.ts": "@Controller() export class A { @Get() list() {} }",
        })
        self.assertEqual(found, {"endpoints": {}, "screens": {
            "/users/[id]": ["src/app/(main)/users/[id]/page.tsx:1"],
        }})


if __name__ == "__main__":
    unittest.main()
