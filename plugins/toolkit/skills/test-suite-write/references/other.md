# Other stacks

The same four steps work for any language.

1. Find the runner the project already uses, in the manifest, the CI workflow and the existing
   tests. If there is none, use the language's standard one: `go test`, JUnit 5 with Gradle or
   Maven, `dotnet test` with xUnit, PHPUnit or Pest, RSpec or Minitest, XCTest, `flutter test`,
   ExUnit.
2. Find how it writes JUnit XML, because `suite.py ingest` reads that format: `gotestsum
   --junitfile`, Gradle and Maven write it by default under `build/test-results` and
   `target/surefire-reports`, `dotnet test --logger "junit"` or `trx` converted, `phpunit
   --log-junit`, `rspec --format RspecJunitFormatter`. When the runner cannot write JUnit XML, add
   the small reporter or converter that can, and list it in the plan as a tool to install. The gate
   reads results only from JUnit XML and `cargo test` output.
3. Find the in-process way to call an entry point: `httptest` in Go, MockMvc or `@SpringBootTest`
   with a random port, `WebApplicationFactory` in ASP.NET, Laravel HTTP tests, Rails request specs,
   Phoenix `ConnCase`.
4. Follow levels.md for what is real and what is replaced.

Mobile and desktop apps: unit and integration tests run in the platform's test runner. UI flows are
e2e with the platform tool (XCUITest, Espresso or Compose UI tests, Maestro when the project has
it). When no simulator or device is available in this environment, write the tests and say in the
output that they could not be run here. The run stage records them as failures of class `env`.
