/// The seeded random generator used for surprise picks (feature F-001).
///
/// Both apps implement the same algorithm, so the same seed gives the same picks.
/// The seed is the issue date as `yyyymmdd` (see `spec/constants.yaml`).
public struct SplitMix64: Sendable {
    private var state: UInt64

    public init(seed: UInt64) {
        state = seed
    }

    public mutating func next() -> UInt64 {
        state &+= 0x9E37_79B9_7F4A_7C15
        var z = state
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return z ^ (z >> 31)
    }
}
