package app.morningbrief.core

/**
 * The seeded random generator used for surprise picks (feature F-001).
 *
 * Both apps implement the same algorithm, so the same seed gives the same picks.
 * The seed is the issue date as `yyyymmdd` (see `spec/constants.yaml`).
 */
public class SplitMix64(seed: ULong) {
    private var state: ULong = seed

    public fun next(): ULong {
        state += 0x9E3779B97F4A7C15uL
        var z = state
        z = (z xor (z shr 30)) * 0xBF58476D1CE4E5B9uL
        z = (z xor (z shr 27)) * 0x94D049BB133111EBuL
        return z xor (z shr 31)
    }
}
