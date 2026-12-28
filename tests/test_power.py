import pytest

from ab_audit.power import mde_two_proportions


def test_mde_matches_hand_calculation():
    mde = mde_two_proportions(0.08, 6478, 5972)
    assert mde == pytest.approx(0.01363, abs=0.00005)


def test_mde_shrinks_with_more_customers():
    small = mde_two_proportions(0.08, 1000, 1000)
    large = mde_two_proportions(0.08, 4000, 4000)
    assert large < small


def test_mde_is_symmetric_in_group_sizes():
    assert mde_two_proportions(0.08, 6478, 5972) == pytest.approx(
        mde_two_proportions(0.08, 5972, 6478)
    )
