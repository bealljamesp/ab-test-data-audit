import pytest

from ab_audit.clean import clean_all
from ab_audit.config import (
    CLICK_SHARE_CONTROL,
    CLICK_SHARE_TREATMENT,
    CONVERSION_CONTROL,
    CONVERSION_TREATMENT,
    SEED,
)
from ab_audit.generate import generate
from ab_audit.sensitivity import sensitivity_table


@pytest.fixture(scope="session")
def tables():
    raw, _ = generate(SEED)
    return raw


@pytest.fixture(scope="session")
def table(tables):
    return sensitivity_table(tables)


def value(table, variant, outcome, column="difference"):
    row = table[(table["variant"] == variant) & (table["outcome"] == outcome)]
    return row[column].iloc[0]


def test_baseline_matches_step6(table):
    assert value(table, "all steps", "conversion") == pytest.approx(0.0150, abs=1e-3)
    assert value(table, "all steps", "revenue") == pytest.approx(1.4209, abs=1e-3)
    assert value(table, "all steps", "clicks") == pytest.approx(0.2021, abs=1e-3)
    assert value(table, "all steps", "click_share") == pytest.approx(0.1035, abs=1e-3)


def test_table_has_every_variant_and_outcome(table):
    assert len(table) == 32
    assert table["variant"].nunique() == 8
    assert table["outcome"].nunique() == 4


def test_intervals_contain_estimates(table):
    inside = (table["ci_low"] < table["difference"]) & (
        table["difference"] < table["ci_high"]
    )
    assert inside.all()


@pytest.mark.parametrize("variant", ["without missing_device", "without casing"])
def test_device_and_casing_leave_estimates_unchanged(table, variant):
    for outcome in ["conversion", "revenue", "clicks", "click_share"]:
        assert value(table, variant, outcome) == pytest.approx(
            value(table, "all steps", outcome), abs=1e-9
        )


def test_planted_effects_inside_intervals(table):
    conversion = table[table["outcome"] == "conversion"]
    click_share = table[table["outcome"] == "click_share"]
    planted_conversion = CONVERSION_TREATMENT - CONVERSION_CONTROL
    planted_share = CLICK_SHARE_TREATMENT - CLICK_SHARE_CONTROL

    conv_inside = (conversion["ci_low"] <= planted_conversion) & (
        planted_conversion <= conversion["ci_high"]
    )
    share_inside = (click_share["ci_low"] <= planted_share) & (
        planted_share <= click_share["ci_high"]
    )
    assert conv_inside.all()
    assert share_inside.all()


def test_skipping_both_groups_keeps_all_assignment_rows(tables):
    cleaned = clean_all(tables, skip={"both_groups"})
    assert len(cleaned["assignments"]) == 12702


def test_skipping_campaign_zero_keeps_campaign_zero_events(tables):
    # Skip both_groups too, so the customer filter doesn't remove any
    # campaign-zero events; the count should then be the 761 distinct events.
    cleaned = clean_all(tables, skip={"campaign_zero", "both_groups"})
    zero = cleaned["events"][cleaned["events"]["campaign_id"] == 0]
    assert zero["event_id"].nunique() == 761
