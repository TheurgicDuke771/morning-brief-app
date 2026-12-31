"""Reference SplitMix64 (feature F-001). Both apps must produce the same numbers."""

from collections.abc import Iterator

_MASK = (1 << 64) - 1


def splitmix64(seed: int) -> Iterator[int]:
    state = seed & _MASK
    while True:
        state = (state + 0x9E3779B97F4A7C15) & _MASK
        z = state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
        yield z ^ (z >> 31)


def take(seed: int, count: int) -> list[int]:
    gen = splitmix64(seed)
    return [next(gen) for _ in range(count)]
