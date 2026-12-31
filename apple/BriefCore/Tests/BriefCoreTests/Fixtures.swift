import Foundation

/// Finds spec/fixtures/ in the repo, relative to this file.
enum Fixtures {
    static let root: URL = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent()  // BriefCoreTests
        .deletingLastPathComponent()  // Tests
        .deletingLastPathComponent()  // BriefCore
        .deletingLastPathComponent()  // apple
        .deletingLastPathComponent()  // repo root
        .appendingPathComponent("spec/fixtures")
}
