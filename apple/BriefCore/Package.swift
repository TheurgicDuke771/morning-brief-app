// swift-tools-version: 6.2
import PackageDescription

let package = Package(
    name: "BriefCore",
    products: [
        .library(name: "BriefCore", targets: ["BriefCore"]),
    ],
    targets: [
        .target(name: "BriefCore"),
        .testTarget(name: "BriefCoreTests", dependencies: ["BriefCore"]),
    ]
)
