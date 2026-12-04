# Phase 1: Swift package + seed slice

All paths are relative to `IOS_ROOT`. Run `swift` commands with `DEVELOPER_DIR` set when xcode-select
points at CommandLineTools (`references/dependencies.md`).

One local package, `Packages/`, holds everything that is not the app shell. The app target
stays thin (entry point, config, assets), so most code builds and tests with `swift test`
in seconds, without a simulator. Add targets to this package as features grow; split into a
second package only when build times say so.

```
Packages/
  Package.swift
  Sources/Core/ServerStatusClient.swift          # networking, no UI, nonisolated
  Sources/Core/StatusCheck.swift                 # SwiftData @Model, one row per check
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
    // macOS is listed so `swift test` can run these targets on the Mac host.
    platforms: [.iOS(.v18), .macOS(.v15)],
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

Two consequences of `swift test` running on the macOS host:

- `.macOS(.v15)` must stay in `platforms`, or `swift test` refuses to build the targets.
- Package code must compile for macOS too. iOS-only SwiftUI API
  (`.navigationBarTitleDisplayMode`, `UIApplication`, `UIKit` imports) goes in the app
  target or behind `#if os(iOS)`. The simulator build in phase 4 still covers the iOS side.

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
`fastapi-bootstrap`), so the seed needs no auth and no contract the backend lacks. When the
repo has a backend, confirm it rather than trusting this line: NestJS lists `/ping` in the
`exclude` of `setGlobalPrefix` in `main.ts`; FastAPI mounts the ping route on the app, not on
the `/api` router. If it cannot be confirmed (a partial backend with no `main.ts`, say), it
counts as unconfirmed, not as passed, and the report's "Not verified" line says so. Do not
seed a login screen: the backend scaffolds deliberately leave auth out, and a mobile login
seed would call routes that do not exist.

## Packages/Sources/Core/StatusCheck.swift

```swift
import Foundation
import SwiftData

/// One `/ping` result, stored on device. The app keeps a single `ModelContainer` (phase 2).
@Model
public final class StatusCheck {
    public var checkedAt: Date
    public var online: Bool

    public init(checkedAt: Date, online: Bool) {
        self.checkedAt = checkedAt
        self.online = online
    }
}
```

SwiftData is the house database and needs no package (`references/dependencies.md`). The model
sits in `Core` with the other non-UI code. Isolation does not force that: measured 2026-10-21
on Xcode 27.1, `@Model` also compiles warning-free under `.defaultIsolation(MainActor.self)`,
because the macro declares its `PersistentModel` and `Observable` conformances `nonisolated`
and default isolation then leaves the class nonisolated.

## Packages/Sources/AppFeature/ServerStatusModel.swift

```swift
import Core
import Observation
import SwiftData

@Observable
public final class ServerStatusModel {
    public enum State: Equatable {
        case idle
        case loading
        case loaded(ServerStatus)
    }

    public private(set) var state: State = .idle
    private let client: any ServerStatusClient
    private let context: ModelContext

    public init(client: any ServerStatusClient, context: ModelContext) {
        self.client = client
        self.context = context
    }

    public func refresh() async {
        state = .loading
        let result = await client.ping()
        state = .loaded(result)
        context.insert(StatusCheck(checkedAt: .now, online: result == .online))
    }
}
```

No explicit `save()`: the app passes `container.mainContext`, which autosaves. Measured
2026-10-21 on the iOS 27.1 simulator: each launch's row was in `default.store` seconds later.

## Packages/Sources/AppFeature/ServerStatusView.swift

```swift
import Core
import SwiftData
import SwiftUI

public struct ServerStatusView: View {
    let model: ServerStatusModel
    @Query(Self.latestChecks) private var recentChecks: [StatusCheck]

    public init(model: ServerStatusModel) {
        self.model = model
    }

    private static var latestChecks: FetchDescriptor<StatusCheck> {
        var descriptor = FetchDescriptor<StatusCheck>(sortBy: [SortDescriptor(\.checkedAt, order: .reverse)])
        descriptor.fetchLimit = 5
        return descriptor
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
            Section("Recent checks") {
                ForEach(recentChecks) { check in
                    LabeledContent(
                        check.checkedAt.formatted(date: .omitted, time: .standard),
                        value: check.online ? "Online" : "Offline"
                    )
                }
            }
        }
        .navigationTitle("Server status")
        .task { await model.refresh() }
        .refreshable { await model.refresh() }
    }
}
```

A view holding an `@Observable` model as a plain `let` still re-renders on change; only the
owner (the `App`, phase 2) needs `@State`. `@Query` reads from the container the app attaches
with `.modelContainer`, and updates when `refresh()` inserts a row.

## Packages/Tests/AppFeatureTests/ServerStatusModelTests.swift

```swift
import Core
import SwiftData
import Testing

@testable import AppFeature

private struct FakeClient: ServerStatusClient {
    let result: ServerStatus
    func ping() async -> ServerStatus { result }
}

@MainActor
struct ServerStatusModelTests {
    /// Swift Testing makes a fresh suite value per test, so each test gets its own empty store.
    let container: ModelContainer

    init() throws {
        container = try ModelContainer(
            for: StatusCheck.self,
            configurations: ModelConfiguration(isStoredInMemoryOnly: true)
        )
    }

    @Test func refreshPublishesTheClientResult() async {
        let model = ServerStatusModel(client: FakeClient(result: .online), context: container.mainContext)
        #expect(model.state == .idle)
        await model.refresh()
        #expect(model.state == .loaded(.online))
    }

    @Test func refreshRecordsTheCheck() async throws {
        let model = ServerStatusModel(
            client: FakeClient(result: .offline(statusCode: 503)),
            context: container.mainContext
        )
        await model.refresh()
        let checks = try container.mainContext.fetch(FetchDescriptor<StatusCheck>())
        #expect(checks.map(\.online) == [false])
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
tail -3 .build/swift-test.log   # "Test run with 4 tests in 1 suite passed" (about 13 s cold)
```

4 is the fresh scaffold's count; on a resume the gate is "at least 4, none failed", since the
team may have added tests since.

## Idempotency

Write a file only if it is absent. If `Packages/Package.swift` exists and differs, leave it
as it is and report which of `Core`, `AppFeature`, `AppFeatureTests` it lacks. If any is
missing, stop after phase 1 (SKILL.md): the user decides whether to merge them in.
