import pytest

from ab_audit.clean import clean_all
from ab_audit.config import CONVERSION_CONTROL, CONVERSION_TREATMENT, SEED
from ab_audit.effect import (
    conversion_test,
    holm,
    revenue_per_customer,
    revenue_regression,
    welch_test,
)
from ab_audit.generate import generate


@pytest.fixture(scope="session")
def conversion():
    tables, _ = generate(SEED)
    cleaned = clean_all(tables)
    return conversion_test(cleaned["assignments"], cleaned["transactions"])


def test_rates_match_counts(conversion):
    assert conversion["treatment_rate"] == pytest.approx(659 / 6478, abs=1e-6)
    assert conversion["control_rate"] == pytest.approx(518 / 5972, abs=1e-6)


def test_difference_near_planted_effect(conversion):
    planted = CONVERSION_TREATMENT - CONVERSION_CONTROL
    se = 0.00525  # standard error from the hand calculation
    assert conversion["difference"] == pytest.approx(planted, abs=4 * se)


def test_p_value_is_two_sided(conversion):
    assert 0 < conversion["p_value"] < 1
    assert conversion["p_value"] == pytest.approx(0.004288, abs=1e-5)


@pytest.fixture(scope="session")
def cleaned_data():
    tables, _ = generate(SEED)
    return clean_all(tables)


def test_holm_adjusts_known_values():
    adjusted = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted == pytest.approx({"a": 0.03, "b": 0.06, "c": 0.06})


def test_unadjusted_regression_matches_difference_in_means(cleaned_data):
    a, t = cleaned_data["assignments"], cleaned_data["transactions"]
    groups = a["group"].to_numpy()
    means = welch_test(revenue_per_customer(a, t), groups)["difference"]
    reg = revenue_regression(a, t, cleaned_data["customers"])
    assert reg["unadjusted"]["coef"] == pytest.approx(means, abs=1e-6)


def test_adjusted_close_to_unadjusted(cleaned_data):
    a, t = cleaned_data["assignments"], cleaned_data["transactions"]
    reg = revenue_regression(a, t, cleaned_data["customers"])
    gap = abs(reg["adjusted"]["coef"] - reg["unadjusted"]["coef"])
    assert gap < 0.1
