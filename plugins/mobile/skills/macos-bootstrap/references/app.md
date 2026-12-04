# Phase 1: Swift package + seed slice

All paths are relative to `MACOS_ROOT`. Run `swift` commands with `DEVELOPER_DIR` set when
xcode-select points at CommandLineTools and Xcode is installed (`references/dependencies.md`).

One local package, `Packages/`, holds everything that is not the app shell. The app target
stays thin (entry point, config, assets, entitlements), so most code builds and tests with
`swift test` in seconds. On a Mac that is the real target platform, not a stand-in.

```
Packages/
  Package.swift
  Sources/Core/ServerStatusClient.swift          # networking, no UI, nonisolated
  Sources/AppFeature/SidebarItem.swift           # one case per sidebar destination
  Sources/AppFeature/RootView.swift              # NavigationSplitView: sidebar + detail
  Sources/AppFeature/ServerStatusModel.swift     # @Observable, MainActor by default
  Sources/AppFeature/ServerStatusView.swift
  Tests/AppFeatureTests/ServerStatusModelTests.swift
```

## Packages/Package.swift

```swift
// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "Packages",
    platforms: [.macOS(.v15)],
    products: [
        .library(name: "Core", targets: ["Core"]),
        .library(name: "AppFeature", targets: ["AppFeature"]),
    ],
    targets: [
        .target(name: "Core"),
        .target(
            name: "AppFeature",
            dependencies: ["Core"],
            swiftSettings: [.defaultIsolation(MainActor.self)]
        ),
        .testTarget(name: "AppFeatureTests", dependencies: ["AppFeature", "Core"]),
    ]
)
```

macOS only. Do not add `.iOS(...)` "for later": an iOS app is `ios-bootstrap`'s own
package, and listing iOS here would make every Mac-only API (`NSWorkspace`, `.commands`,
`Settings`) need an `#if os(macOS)` guard for a platform nothing builds.

`Core` has no default isolation on purpose: networking and models there should be callable
from any actor. UI targets get `MainActor`, which is what the Xcode 26 template does for the
app target.

## Packages/Sources/Core/ServerStatusClient.swift

```swift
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
```

`/ping` sits outside the backends' `/api` prefix in both house stacks (`nestjs-bootstrap`,
`fastapi-bootstrap`), so the seed needs no auth and no contract the backend lacks. Do not
seed a login screen: the backend scaffolds deliberately leave auth out.

## Packages/Sources/AppFeature/SidebarItem.swift

```swift
/// The sidebar's destinations. A new top-level screen is a new case here plus its branch
/// in `RootView`'s detail switch; the compiler then points at every place that must handle it.
public enum SidebarItem: String, CaseIterable, Identifiable, Hashable, Sendable {
    case serverStatus

    public var id: Self { self }

    var title: String {
        switch self {
        case .serverStatus: "Server status"
        }
    }

    var systemImage: String {
        switch self {
        case .serverStatus: "server.rack"
        }
    }
}
```

## Packages/Sources/AppFeature/RootView.swift

```swift
import SwiftUI

public struct RootView: View {
    let serverStatus: ServerStatusModel
    @State private var selection: SidebarItem? = .serverStatus

    public init(serverStatus: ServerStatusModel) {
        self.serverStatus = serverStatus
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
            case nil:
                ContentUnavailableView("Select an item", systemImage: "sidebar.left")
            }
        }
    }
}
```

A sidebar and a detail column is the Mac's default window shape, and the one an iPhone
`NavigationStack` translates into badly: a pushed stack on a wide window leaves most of it
empty and gives the user no persistent navigation.

## Packages/Sources/AppFeature/ServerStatusModel.swift

```swift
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
```

## Packages/Sources/AppFeature/ServerStatusView.swift

```swift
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
```

The refresh is a toolbar button with Command-R and a `.help` tooltip (a toolbar shows the icon
alone), not `.refreshable`: a Mac has no
pull-to-refresh gesture, so `.refreshable` alone leaves the user no way to retry. A view
holding an `@Observable` model as a plain `let` still re-renders on change; only the owner
(the `App`, phase 2) needs `@State`.

## Packages/Tests/AppFeatureTests/ServerStatusModelTests.swift

```swift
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
```

Swift Testing runs tests in parallel and off the main actor by default. The suite is
`@MainActor` because the model is.

## Gate

```bash
mkdir -p .build && (cd Packages && swift test) > .build/swift-test.log 2>&1; echo "rc=$?"
tail -3 .build/swift-test.log   # "Test run with 3 tests in 1 suite passed"
```

Without Xcode this fails with `no such module 'Testing'`; use the reduced ladder's
`swift test` line in `references/testing.md`, which adds the Command Line Tools' Testing paths.

## Idempotency

Write a file only if it is absent. If `Packages/Package.swift` exists and differs, leave it
as it is and report which of `Core`, `AppFeature`, `AppFeatureTests` it lacks. If any is
missing, stop after phase 1 (SKILL.md): the user decides whether to merge them in.
