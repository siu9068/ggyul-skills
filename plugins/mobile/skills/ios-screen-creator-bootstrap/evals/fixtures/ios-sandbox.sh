#!/usr/bin/env bash
#
# Builds a file-level fixture: what ios-bootstrap leaves at apps/mobile/ios inside a nest-like pnpm
# monorepo, plus one extra feature target (OrdersFeature) with drift planted on purpose. The bootstrap
# runs against it; evals/check.sh grades the result.
#
# Usage:  bash evals/fixtures/ios-sandbox.sh <dest-dir>      (dest must not exist)
# Then:   cd <dest-dir> && run ios-screen-creator-bootstrap, then bash evals/check.sh <dest-dir>
# Swift:  the package compiles on the Mac host:
#         (cd <dest>/apps/mobile/ios/Packages && DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer swift build)
#
# Planted, each one something discovery, the harvest or the drift scan must find:
#   * Color(red: 0.95, green: 0.96, blue: 0.98) in 2 files     harvestable (2-file bar), raw-color
#   * Color(red: 0.15, green: 0.39, blue: 0.92) in 1 file      a one-off, must not be promoted to a token
#   * .padding(13) in 2 files                                  off the 4pt grid, raw-spacing
#   * .font(.system(size: 15))                                 font-size (text never takes a fixed size)
#   * SummaryCard defined in AppFeature AND OrdersFeature       the duplicated card (same role, same body)
#   * an icon-only toolbar Button with no label                 icon-button-unlabeled
#   * PrimaryButton: View wrapping Button                       button-wrapper (a ButtonStyle is the house shape)
#   * .foregroundColor(.white) inside PrimaryButton             foreground-color
#   * OrdersFeatureTests in Package.swift but NOT in the        a half-filled paired convention: a Finding,
#     project.yml scheme test list                               never a rule in Appendix A
#   * a doc comment naming navigationDestination(for:) and a   comments: the snapshot counts neither
#     commented-out Route enum, above OrdersView                 as navigation
# Deliberately clean: no ObservableObject, no NavigationView, no AnyView, no cross-feature import, no
# DesignSystem target, no String Catalog. ios-bootstrap's own seed uses .foregroundStyle(.green/.red/
# .orange); with no DS color tokens those are the platform palette, so the scan must NOT report them.

set -euo pipefail
D="${1:-}"
[ -n "$D" ] || { echo "usage: ios-sandbox.sh <dest-dir>" >&2; exit 2; }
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

// GET /api/orders -> { items: { id: string; title: string; total: number; status: 'paid' | 'pending' }[] }
@Controller('orders')
export class OrdersController {
  @Get()
  list() {
    return { items: [] };
  }
}
TS

# ---- apps/mobile/ios: ios-bootstrap output (PRODUCT=Acme) -------------------------------------
I=apps/mobile/ios
mkdir -p "$I"/{App/Assets.xcassets/AppIcon.appiconset,AppTests,Config,scripts} \
         "$I"/Packages/Sources/{Core,AppFeature,OrdersFeature} \
         "$I"/Packages/Tests/{AppFeatureTests,OrdersFeatureTests}
cd "$I"

printf '.build/\n.swiftpm/\nDerivedData/\nxcuserdata/\nConfig/Local.xcconfig\n*.xcodeproj/*\n' > .gitignore
printf '{\n  "version": 1,\n  "lineLength": 120,\n  "indentation": { "spaces": 4 }\n}\n' > .swift-format

cat > project.yml <<'YML'
name: Acme
options:
  deploymentTarget:
    iOS: "18.0"
packages:
  Packages:
    path: Packages
settings:
  base:
    SWIFT_VERSION: "6.0"
    SWIFT_DEFAULT_ACTOR_ISOLATION: MainActor
    SWIFT_APPROACHABLE_CONCURRENCY: YES
targets:
  Acme:
    type: application
    platform: iOS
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
        PRODUCT_BUNDLE_IDENTIFIER: com.acme.app
        INFOPLIST_KEY_CFBundleDisplayName: "Acme"
        GENERATE_INFOPLIST_FILE: YES
        INFOPLIST_KEY_UILaunchScreen_Generation: YES
        ASSETCATALOG_COMPILER_APPICON_NAME: AppIcon
  AcmeTests:
    type: bundle.unit-test
    platform: iOS
    sources:
      - path: AppTests
        type: syncedFolder
    dependencies:
      - target: Acme
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: com.acme.app.tests
        GENERATE_INFOPLIST_FILE: YES
schemes:
  Acme:
    build:
      targets:
        Acme: all
    test:
      targets:
        - AcmeTests
        - package: Packages/AppFeatureTests
YML

printf 'API_BASE_URL = http:/$()/localhost:9999\nINFOPLIST_FILE = Config/Info-Debug.plist\n\n#include? "Local.xcconfig"\n' > Config/Debug.xcconfig
printf 'API_BASE_URL = https:/$()/api.example.invalid\nINFOPLIST_FILE = Config/Info.plist\n' > Config/Release.xcconfig
for p in Info Info-Debug; do
  cat > "Config/$p.plist" <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>API_BASE_URL</key>
	<string>$(API_BASE_URL)</string>
</dict>
</plist>
PL
done
printf '#!/bin/sh\necho "Config/Local.xcconfig: API_BASE_URL = http://localhost:9999 (from .env.example)"\n' > scripts/sync-env.sh
chmod +x scripts/sync-env.sh
echo '{ "info" : { "author" : "xcode", "version" : 1 } }' > App/Assets.xcassets/Contents.json
echo '{ "images" : [ { "idiom" : "universal", "platform" : "ios", "size" : "1024x1024" } ], "info" : { "author" : "xcode", "version" : 1 } }' \
  > App/Assets.xcassets/AppIcon.appiconset/Contents.json

cat > App/AcmeApp.swift <<'SW'
import AppFeature
import Core
import OrdersFeature
import SwiftUI

@main
struct AcmeApp: App {
    @State private var serverStatus = ServerStatusModel(
        client: LiveServerStatusClient(baseURL: AppConfig.apiBaseURL)
    )
    @State private var orders = OrdersModel(client: LiveOrdersClient(baseURL: AppConfig.apiBaseURL))

    var body: some Scene {
        WindowGroup {
            TabView {
                NavigationStack {
                    ServerStatusView(model: serverStatus)
                }
                .tabItem { Label("Status", systemImage: "server.rack") }
                NavigationStack {
                    OrdersView(model: orders)
                }
                .tabItem { Label("Orders", systemImage: "list.bullet") }
            }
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

@testable import Acme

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
    // macOS is listed so `swift test` can run these targets on the Mac host.
    platforms: [.iOS(.v18), .macOS(.v15)],
    products: [
        .library(name: "Core", targets: ["Core"]),
        .library(name: "AppFeature", targets: ["AppFeature"]),
        .library(name: "OrdersFeature", targets: ["OrdersFeature"]),
    ],
    targets: [
        .target(name: "Core"),
        .target(
            name: "AppFeature",
            dependencies: ["Core"],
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
        .task { await model.refresh() }
        .refreshable { await model.refresh() }
    }
}
SW

# The duplicated card: same role, same body, two features. Neither can import the other.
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
import Core
import SwiftUI

/// Not routed yet: a later screen adds `.navigationDestination(for: OrdersRoute.self) { route in`.
// enum OrdersRoute: Hashable { case detail(id: String) }
public struct OrdersView: View {
    let model: OrdersModel

    public init(model: OrdersModel) {
        self.model = model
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
                Task { await model.load() }
            } label: {
                Image(systemName: "arrow.clockwise")
            }
        }
        .task { await model.load() }
    }
}

#Preview {
    NavigationStack {
        OrdersView(model: OrdersModel(client: PreviewOrdersClient()))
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
git init -q && git add -A && git -c user.email=fixture@example.com -c user.name=fixture commit -qm "fixture: ios-bootstrap output + OrdersFeature with planted drift"
echo "fixture ready: $(pwd)"
