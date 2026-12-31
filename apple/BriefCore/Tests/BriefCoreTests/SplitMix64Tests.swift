import Foundation
import Testing
@testable import BriefCore

/// Runs the shared test cases in spec/fixtures/rng/ (feature F-001).
struct SplitMix64Tests {
    struct Case: Decodable {
        struct Input: Decodable { let seed: String; let count: Int }
        struct Expected: Decodable { let values: [String] }
        let name: String
        let input: Input
        let expected: Expected
    }

    static func cases() throws -> [Case] {
        let file = Fixtures.root.appendingPathComponent("rng/splitmix64.json")
        let data = try Data(contentsOf: file)
        return try JSONDecoder().decode([Case].self, from: data)
    }

    @Test func matchesSharedCases() throws {
        for c in try Self.cases() {
            var rng = SplitMix64(seed: UInt64(c.input.seed)!)
            let values = (0..<c.input.count).map { _ in String(rng.next()) }
            #expect(values == c.expected.values, "case \(c.name)")
        }
    }
}
