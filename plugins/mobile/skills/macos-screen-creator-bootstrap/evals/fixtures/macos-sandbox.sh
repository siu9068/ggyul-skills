#!/usr/bin/env bash
#
# Builds a file-level fixture: what macos-bootstrap leaves at apps/desktop/macos inside a nest-like pnpm
# monorepo, plus one extra feature target (OrdersFeature) with drift planted on purpose. The bootstrap
# runs against it; evals/check.sh grades the result.
#
# Usage:  bash evals/fixtures/macos-sandbox.sh <dest-dir>      (dest must not exist)
# Then:   cd <dest-dir> && run macos-screen-creator-bootstrap, then bash evals/check.sh <dest-dir>
# Swift:  the package and the app sources compile with the Command Line Tools alone:
#         (cd <dest>/apps/desktop/macos/Packages && swift build)
#         then, from apps/desktop/macos, the reduced ladder's `xcrun swiftc -typecheck ... App/*.swift`.
#         With Xcode: scripts/sync-env.sh, xcodegen generate, and the signed build of the full ladder.
#
# Planted, each one something discovery, the harvest or the drift scan must find:
#   * Color(red: 0.95, green: 0.96, blue: 0.98) in 2 files     harvestable (2-file bar), raw-color
#   * Color(red: 0.15, green: 0.39, blue: 0.92) in 1 file      a one-off, must not be promoted to a token
#   * .padding(13) in 2 files                                  off the 4pt grid, raw-spacing
#   * .font(.system(size: 15))                                 font-size (text never takes a fixed size)
#   * SummaryCard defined in AppFeature AND OrdersFeature       the duplicated card (same role, same body)
#   * an icon-only toolbar Button with no label and no .help    icon-button-unlabeled, icon-button-no-help
#   * a toolbar Button("Filter", systemImage:) with no .help      icon-button-no-help
#   * PrimaryButton: View wrapping Button                       button-wrapper (a ButtonStyle is the house shape)
#   * .foregroundColor(.white) inside PrimaryButton             foreground-color
#   * OrdersView refreshes with .refreshable only               refreshable-only (no pull to refresh on a Mac)
#   * a second WindowGroup whose root is a NavigationStack      stack-window-root (the iPhone shape on a window)
#   * SidebarItem.reports with no detail branch (RootView      a half-filled paired convention the compiler
#     switches with default:)                                   cannot see: a Finding, never a rule
#   * NSSavePanel in OrdersView, no files.user-selected        a sandbox entitlement the feature needs and
#     entitlement in Config/AcmeDesk.entitlements                the signature lacks: a Finding
#   * OrdersFeatureTests in Package.swift but NOT in the        a half-filled paired convention: a Finding,
#     project.yml scheme test list                               never a rule in Appendix A
#   * a doc comment naming navigationDestination(for:) and a   comments: the snapshot counts neither
#     commented-out Route enum, above OrdersView                 as navigation
# Deliberately clean: no ObservableObject, no NavigationView, no AnyView, no tap gesture, no
# DesignSystem target, no String Catalog. AppFeature imports OrdersFeature on purpose: RootView composes
# the sidebar there, so AppFeature is a root target, not a cross-feature import. macos-bootstrap's own
# seed uses .foregroundStyle(.green/.red/.orange); with no DS color tokens those are the platform
# palette, so the scan must NOT report them.

set -euo pipefail
D="${1:-}"
[ -n "$D" ] || { echo "usage: macos-sandbox.sh <dest-dir>" >&2; exit 2; }
[ -e "$D" ] && { echo "refusing to overwrite existing path: $D" >&2; exit 2; }
mkdir -p "$D" && cd "$D"

# ---- monorepo shell (what nestjs-bootstrap leaves) --------------------------------------------
mkdir -p apps/api/src/orders packages/contracts
printf 'packages:\n  - "apps/*"\n  - "packages/*"\n' > pnpm-workspace.yaml
echo '{"name":"acme","private":true,"packageManager":"pnpm@11.21.0"}' > package.json
echo '{"name":"api","private":true,"dependencies":{"@nestjs/core":"^12.0.0"}}' > apps/api/package.json
echo '{"name":"@app/contracts","private":true}' > packages/contracts/package.json
printf 'API_PORT=9999\n' > .env.example
printf '.env*\n!.env.example\nnode_modules/\n' > .gitignore
cat > apps/api/src/orders/orders.controller.ts <<'TS'
import { Controller, Get } from '@nestjs/common';

// GET /api/orders: { items: { id: string; title: string; total: number; status: 'paid' | 'pending' }[] }
@Controller('orders')
export class OrdersController {
  @Get()
  list() {
    return { items: [] };
  }
}
TS

# ---- apps/desktop/macos: macos-bootstrap output (PRODUCT=AcmeDesk) ----------------------------
M=apps/desktop/macos
mkdir -p "$M"/{App/Assets.xcassets/AppIcon.appiconset,AppTests,Config,scripts} \
         "$M"/Packages/Sources/{Core,AppFeature,OrdersFeature} \
         "$M"/Packages/Tests/{AppFeatureTests,OrdersFeatureTests}
cd "$M"

cat > .gitignore <<'GI'
.build/
.swiftpm/
DerivedData/
xcuserdata/
Config/Local.xcconfig
*.xcodeproj/*
GI
printf '{\n  "version": 1,\n  "lineLength": 120,\n  "indentation": { "spaces": 4 }\n}\n' > .swift-format

cat > project.yml <<'YML'
name: AcmeDesk
options:
  deploymentTarget:
    macOS: "15.0"
packages:
  Packages:
    path: Packages
settings:
  base:
    SWIFT_VERSION: "6.0"
    SWIFT_DEFAULT_ACTOR_ISOLATION: MainActor
    SWIFT_APPROACHABLE_CONCURRENCY: YES
targets:
  AcmeDesk:
    type: application
    platform: macOS
    sources:
      - path: App
        type: syncedFolder
    configFiles:
      Debug: Config/Debug.xcconfig
      Release: Config/Release.xcconfig
    dependencies:
      - package: Packages
        product: AppFeature
      - package: Packages
        product: OrdersFeature
      - package: Packages
        product: Core
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: com.acme.desk
        INFOPLIST_KEY_CFBundleDisplayName: "Acme Desk"
        INFOPLIST_KEY_LSApplicationCategoryType: public.app-category.productivity
        GENERATE_INFOPLIST_FILE: YES
        CODE_SIGN_ENTITLEMENTS: Config/AcmeDesk.entitlements
        ASSETCATALOG_COMPILER_APPICON_NAME: AppIcon
  AcmeDeskTests:
    type: bundle.unit-test
    platform: macOS
    sources:
      - path: AppTests
        type: syncedFolder
    dependencies:
      - target: AcmeDesk
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: com.acme.desk.tests
        GENERATE_INFOPLIST_FILE: YES
schemes:
  AcmeDesk:
    build:
      targets:
        AcmeDesk: all
    test:
      targets:
        - AcmeDeskTests
        - package: Packages/AppFeatureTests
YML

cat > Config/Debug.xcconfig <<'XC'
// Committed Debug defaults. Machine-local overrides (API port, signing team) live in
// Local.xcconfig, which scripts/sync-env.sh writes and git ignores.
// xcconfig treats "//" as a comment even inside a value, hence "/$()/".
API_BASE_URL = http:/$()/localhost:9999
INFOPLIST_FILE = Config/Info-Debug.plist
// "Sign to Run Locally": an ad-hoc signature that still embeds the entitlements.
CODE_SIGN_IDENTITY = -

#include? "Local.xcconfig"
XC
cat > Config/Release.xcconfig <<'XC'
// TODO before the first release build: point this at the real API host.
API_BASE_URL = https:/$()/api.example.invalid
INFOPLIST_FILE = Config/Info.plist
CODE_SIGN_IDENTITY = -
XC
cat > Config/AcmeDesk.entitlements <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>com.apple.security.app-sandbox</key>
	<true/>
	<key>com.apple.security.network.client</key>
	<true/>
</dict>
</plist>
PL
cat > Config/Info.plist <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>API_BASE_URL</key>
	<string>$(API_BASE_URL)</string>
</dict>
</plist>
PL
cat > Config/Info-Debug.plist <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>API_BASE_URL</key>
	<string>$(API_BASE_URL)</string>
	<key>NSAppTransportSecurity</key>
	<dict>
		<key>NSAllowsLocalNetworking</key>
		<true/>
	</dict>
</dict>
</plist>
PL
cat > scripts/sync-env.sh <<'SH'
#!/bin/sh
# Writes API_BASE_URL into Config/Local.xcconfig (gitignored) from API_PORT in the
# repo-root .env, falling back to .env.example, then 9999.
set -eu
MACOS_DIR=$(cd "$(dirname "$0")/.." && pwd)
REPO_ROOT=$(cd "$MACOS_DIR/../../.." && pwd)
port=""
src="default"
for f in "$REPO_ROOT/.env" "$REPO_ROOT/.env.example"; do
  [ -f "$f" ] || continue
  port=$(sed -n 's/^[[:space:]]*API_PORT[[:space:]]*=[[:space:]]*\([0-9]\{1,5\}\)[[:space:]]*$/\1/p' "$f" | tail -n 1)
  [ -n "$port" ] && { src=$(basename "$f"); break; }
done
port=${port:-9999}
out="$MACOS_DIR/Config/Local.xcconfig"
tmp="$out.tmp"
if [ -f "$out" ]; then grep -v '^API_BASE_URL[[:space:]]*=' "$out" > "$tmp" || true; fi
printf 'API_BASE_URL = http:/$()/localhost:%s\n' "$port" >> "$tmp"
mv "$tmp" "$out"
echo "Config/Local.xcconfig: API_BASE_URL = http://localhost:$port (from $src)"
SH
chmod +x scripts/sync-env.sh
echo '{ "info" : { "author" : "xcode", "version" : 1 } }' > App/Assets.xcassets/Contents.json
{
  printf '{\n  "images" : [\n'
  for s in 16 32 128 256 512; do
    printf '    { "idiom" : "mac", "scale" : "1x", "size" : "%sx%s" },\n    { "idiom" : "mac", "scale" : "2x", "size" : "%sx%s" }' "$s" "$s" "$s" "$s"
    [ "$s" = 512 ] && printf '\n' || printf ',\n'
  done
  printf '  ],\n  "info" : { "author" : "xcode", "version" : 1 }\n}\n'
} > App/Assets.xcassets/AppIcon.appiconset/Contents.json

cat > App/AcmeDeskApp.swift <<'SW'
import AppFeature
import Core
import OrdersFeature
import SwiftUI

@main
struct AcmeDeskApp: App {
    @State private var serverStatus = ServerStatusModel(
        client: LiveServerStatusClient(baseURL: AppConfig.apiBaseURL)
    )
    private let ordersClient = LiveOrdersClient(baseURL: AppConfig.apiBaseURL)

    var body: some Scene {
        WindowGroup {
            RootView(serverStatus: serverStatus, ordersClient: ordersClient)
        }
        .defaultSize(width: 800, height: 500)
        .commands { SidebarCommands() }

        WindowGroup("Orders", id: "orders") {
            NavigationStack {
                OrdersView(client: ordersClient)
            }
        }

        Settings {
            Form {
                Text("Acme Desk has no settings yet.")
            }
            .padding(20)
        }
    }
}
SW

cat > App/AppConfig.swift <<'SW'
import Foundation

/// Values the build injects through Config/*.xcconfig and Config/Info*.plist.
enum AppConfig {
    static let apiBaseURL: URL = {
        guard
            let raw = Bundle.main.object(forInfoDictionaryKey: "API_BASE_URL") as? String,
            let url = URL(string: raw), url.host() != nil
        else {
            fatalError("API_BASE_URL is missing or invalid in Info.plist; check Config/*.xcconfig")
        }
        return url
    }()
}
SW

cat > AppTests/AppConfigTests.swift <<'SW'
import Testing

@testable import AcmeDesk

struct AppConfigTests {
    @Test func apiBaseURLComesFromTheDebugXcconfig() {
        #expect(AppConfig.apiBaseURL.scheme == "http")
        #expect(AppConfig.apiBaseURL.host() == "localhost")
    }
}
SW

cat > Packages/Package.swift <<'SW'
// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "Packages",
    platforms: [.macOS(.v15)],
    products: [
        .library(name: "Core", targets: ["Core"]),
        .library(name: "AppFeature", targets: ["AppFeature"]),
        .library(name: "OrdersFeature", targets: ["OrdersFeature"]),
    ],
    targets: [
        .target(name: "Core"),
        .target(
            name: "AppFeature",
            dependencies: ["Core", "OrdersFeature"],
            swiftSettings: [.defaultIsolation(MainActor.self)]
        ),
        .target(
            name: "OrdersFeature",
            dependencies: ["Core"],
            swiftSettings: [.defaultIsolation(MainActor.self)]
        ),
        .testTarget(name: "AppFeatureTests", dependencies: ["AppFeature", "Core"]),
        .testTarget(name: "OrdersFeatureTests", dependencies: ["OrdersFeature", "Core"]),
    ]
)
SW

cat > Packages/Sources/Core/ServerStatusClient.swift <<'SW'
import Foundation

public enum ServerStatus: Equatable, Sendable {
    case online
    case offline(statusCode: Int)
    case unreachable(String)

    /// Any 2xx from `/ping` counts as online. The body is ignored: the NestJS
    /// backend answers `pong` as text, the FastAPI one as a JSON string.
    public init(statusCode: Int) {
        self = (200..<300).contains(statusCode) ? .online : .offline(statusCode: statusCode)
    }
}

public protocol ServerStatusClient: Sendable {
    func ping() async -> ServerStatus
}

public struct LiveServerStatusClient: ServerStatusClient {
    private let baseURL: URL
    private let session: URLSession

    public init(baseURL: URL, session: URLSession = .shared) {
        self.baseURL = baseURL
        self.session = session
    }

    public func ping() async -> ServerStatus {
        do {
            let (_, response) = try await session.data(from: baseURL.appending(path: "ping"))
            return ServerStatus(statusCode: (response as? HTTPURLResponse)?.statusCode ?? -1)
        } catch {
            return .unreachable(error.localizedDescription)
        }
    }
}
SW

cat > Packages/Sources/Core/OrdersClient.swift <<'SW'
import Foundation

public struct Order: Codable, Equatable, Identifiable, Sendable {
    public let id: String
    public let title: String
    public let total: Int
    public let status: String

    public init(id: String, title: String, total: Int, status: String) {
        self.id = id
        self.title = title
        self.total = total
        self.status = status
    }
}

public protocol OrdersClient: Sendable {
    func list() async throws -> [Order]
}

public struct LiveOrdersClient: OrdersClient {
    private struct Page: Decodable { let items: [Order] }
    private let baseURL: URL
    private let session: URLSession

    public init(baseURL: URL, session: URLSession = .shared) {
        self.baseURL = baseURL
        self.session = session
    }

    public func list() async throws -> [Order] {
        let (data, _) = try await session.data(from: baseURL.appending(path: "api/orders"))
        return try JSONDecoder().decode(Page.self, from: data).items
    }
}
SW

cat > Packages/Sources/AppFeature/SidebarItem.swift <<'SW'
/// The sidebar's destinations. A new top-level screen is a new case here plus its branch
/// in `RootView`'s detail switch; the compiler then points at every place that must handle it.
public enum SidebarItem: String, CaseIterable, Identifiable, Hashable, Sendable {
    case serverStatus
    case orders
    case reports

    public var id: Self { self }

    var title: String {
        switch self {
        case .serverStatus: "Server status"
        case .orders: "Orders"
        case .reports: "Reports"
        }
    }

    var systemImage: String {
        switch self {
        case .serverStatus: "server.rack"
        case .orders: "list.bullet"
        case .reports: "chart.bar"
        }
    }
}
SW

cat > Packages/Sources/AppFeature/RootView.swift <<'SW'
import Core
import OrdersFeature
import SwiftUI

public struct RootView: View {
    let serverStatus: ServerStatusModel
    let ordersClient: any OrdersClient
    @State private var selection: SidebarItem? = .serverStatus

    public init(serverStatus: ServerStatusModel, ordersClient: any OrdersClient) {
        self.serverStatus = serverStatus
        self.ordersClient = ordersClient
    }

    public var body: some View {
        NavigationSplitView {
            List(SidebarItem.allCases, selection: $selection) { item in
                Label(item.title, systemImage: item.systemImage)
            }
            .navigationSplitViewColumnWidth(min: 180, ideal: 200)
        } detail: {
            switch selection {
            case .serverStatus:
                ServerStatusView(model: serverStatus)
            case .orders:
                OrdersView(client: ordersClient)
            default:
                ContentUnavailableView("Select an item", systemImage: "sidebar.left")
            }
        }
    }
}
SW

cat > Packages/Sources/AppFeature/ServerStatusModel.swift <<'SW'
import Core
import Observation

@Observable
public final class ServerStatusModel {
    public enum State: Equatable {
        case idle
        case loading
        case loaded(ServerStatus)
    }

    public private(set) var state: State = .idle
    private let client: any ServerStatusClient

    public init(client: any ServerStatusClient) {
        self.client = client
    }

    public func refresh() async {
        state = .loading
        state = .loaded(await client.ping())
    }
}
SW

cat > Packages/Sources/AppFeature/ServerStatusView.swift <<'SW'
import Core
import SwiftUI

public struct ServerStatusView: View {
    let model: ServerStatusModel

    public init(model: ServerStatusModel) {
        self.model = model
    }

    public var body: some View {
        List {
            switch model.state {
            case .idle, .loading:
                ProgressView("Checking server")
            case .loaded(.online):
                Label("Online", systemImage: "checkmark.circle.fill")
                    .foregroundStyle(.green)
            case .loaded(.offline(let statusCode)):
                Label("Offline (HTTP \(statusCode))", systemImage: "xmark.octagon.fill")
                    .foregroundStyle(.red)
            case .loaded(.unreachable(let message)):
                Label("Unreachable: \(message)", systemImage: "wifi.exclamationmark")
                    .foregroundStyle(.orange)
            }
            SummaryCard(title: "Server", value: "localhost")
        }
        .navigationTitle("Server status")
        .toolbar {
            Button("Refresh", systemImage: "arrow.clockwise") {
                Task { await model.refresh() }
            }
            .keyboardShortcut("r")
            .help("Check the server again")
            .disabled(model.state == .loading)
        }
        .task { await model.refresh() }
    }
}
SW

# The duplicated card: same role, same body, two features. Neither can import the other's copy.
for T in AppFeature OrdersFeature; do
  cat > "Packages/Sources/$T/SummaryCard.swift" <<'SW'
import SwiftUI

struct SummaryCard: View {
    let title: String
    let value: String

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(title)
                .font(.caption)
                .foregroundStyle(.secondary)
            Text(value)
                .font(.headline)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(13)
        .background(Color(red: 0.95, green: 0.96, blue: 0.98))
        .clipShape(RoundedRectangle(cornerRadius: 12))
    }
}
SW
done

cat > Packages/Sources/OrdersFeature/PrimaryButton.swift <<'SW'
import SwiftUI

struct PrimaryButton: View {
    let title: String
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(title)
                .font(.system(size: 15))
                .frame(maxWidth: .infinity)
                .padding(.vertical, 12)
        }
        .background(Color(red: 0.15, green: 0.39, blue: 0.92))
        .foregroundColor(.white)
        .clipShape(RoundedRectangle(cornerRadius: 10))
    }
}
SW

cat > Packages/Sources/OrdersFeature/OrdersModel.swift <<'SW'
import Core
import Observation

@Observable
public final class OrdersModel {
    public enum State: Equatable {
        case idle
        case loading
        case loaded([Order])
        case failed(String)
    }

    public private(set) var state: State = .idle
    private let client: any OrdersClient

    public init(client: any OrdersClient) {
        self.client = client
    }

    public func load() async {
        state = .loading
        do {
            state = .loaded(try await client.list())
        } catch is CancellationError {
            return
        } catch {
            state = .failed(error.localizedDescription)
        }
    }
}
SW

cat > Packages/Sources/OrdersFeature/OrdersView.swift <<'SW'
import AppKit
import Core
import SwiftUI

/// Not routed yet: a later screen adds `.navigationDestination(for: OrdersRoute.self) { route in`.
// enum OrdersRoute: Hashable { case detail(id: String) }
public struct OrdersView: View {
    @State private var model: OrdersModel

    public init(client: any OrdersClient) {
        _model = State(initialValue: OrdersModel(client: client))
    }

    public var body: some View {
        Group {
            switch model.state {
            case .idle, .loading:
                ProgressView()
            case .loaded(let orders) where orders.isEmpty:
                ContentUnavailableView("No orders", systemImage: "tray")
            case .loaded(let orders):
                List(orders) { order in
                    SummaryCard(title: order.title, value: "\(order.total)")
                }
            case .failed(let message):
                VStack(spacing: 13) {
                    Text(message)
                    PrimaryButton(title: "Retry") { Task { await model.load() } }
                }
                .padding(13)
            }
        }
        .navigationTitle("Orders")
        .toolbar {
            Button {
                export()
            } label: {
                Image(systemName: "square.and.arrow.up")
            }
            Button("Filter", systemImage: "line.3.horizontal.decrease") {}
        }
        .task { await model.load() }
        .refreshable { await model.load() }
    }

    private func export() {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = "orders.csv"
        _ = panel.runModal()
    }
}

// PreviewProvider, not #Preview: the macro plugin ships with Xcode only, and this package builds on the
// Command Line Tools too.
struct OrdersView_Previews: PreviewProvider {
    static var previews: some View {
        OrdersView(client: PreviewOrdersClient())
    }
}

private struct PreviewOrdersClient: OrdersClient {
    func list() async throws -> [Order] {
        [Order(id: "1", title: "First order", total: 1200, status: "paid")]
    }
}
SW

cat > Packages/Tests/AppFeatureTests/ServerStatusModelTests.swift <<'SW'
import Core
import Testing

@testable import AppFeature

private struct FakeClient: ServerStatusClient {
    let result: ServerStatus
    func ping() async -> ServerStatus { result }
}

@MainActor
struct ServerStatusModelTests {
    @Test func refreshPublishesTheClientResult() async {
        let model = ServerStatusModel(client: FakeClient(result: .online))
        #expect(model.state == .idle)
        await model.refresh()
        #expect(model.state == .loaded(.online))
    }

    @Test(arguments: [200, 204, 299])
    func any2xxIsOnline(statusCode: Int) {
        #expect(ServerStatus(statusCode: statusCode) == .online)
    }

    @Test(arguments: [301, 404, 503])
    func anythingElseIsOffline(statusCode: Int) {
        #expect(ServerStatus(statusCode: statusCode) == .offline(statusCode: statusCode))
    }
}
SW

cat > Packages/Tests/OrdersFeatureTests/OrdersModelTests.swift <<'SW'
import Core
import Testing

@testable import OrdersFeature

private struct FakeOrdersClient: OrdersClient {
    let result: [Order]
    func list() async throws -> [Order] { result }
}

@MainActor
struct OrdersModelTests {
    @Test func loadPublishesTheOrders() async {
        let order = Order(id: "1", title: "A", total: 10, status: "paid")
        let model = OrdersModel(client: FakeOrdersClient(result: [order]))
        await model.load()
        #expect(model.state == .loaded([order]))
    }
}
SW

cd - >/dev/null
git init -q && git add -A && git -c user.email=fixture@example.com -c user.name=fixture commit -qm "fixture: macos-bootstrap output + OrdersFeature with planted drift"
echo "fixture ready: $(pwd)"
