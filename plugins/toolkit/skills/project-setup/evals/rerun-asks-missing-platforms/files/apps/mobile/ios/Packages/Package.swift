// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "Packages",
    platforms: [.iOS(.v18)],
    products: [.library(name: "AppFeature", targets: ["AppFeature"])],
    targets: [.target(name: "AppFeature")]
)
