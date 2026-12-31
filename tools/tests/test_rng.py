from hypothesis import given
from hypothesis import strategies as st

from mbtools.rng import take


def test_known_first_value() -> None:
    # Reference value for seed 0 from the SplitMix64 paper's C implementation.
    assert take(0, 1) == [0xE220A8397B1DCDAF]


@given(st.integers(min_value=0, max_value=(1 << 64) - 1))
def test_values_are_64_bit(seed: int) -> None:
    assert all(0 <= v < 1 << 64 for v in take(seed, 4))


def test_same_seed_same_sequence() -> None:
    assert take(20261231, 5) == take(20261231, 5)
