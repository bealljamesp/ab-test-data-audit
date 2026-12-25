import numpy as np
import pandas as pd

from ab_audit.config import DEFECT_RATES, SEED, SRM_TREATMENT_SHARE
from ab_audit.defects import (
    inject_both_groups,
    inject_campaign_zero,
    inject_casing,
    inject_duplicate_events,
    inject_early_events,
    inject_missing_device,
    inject_srm,
)
from ab_audit.tables import (
    make_assignments,
    make_campaigns,
    make_customers,
    make_events,
)


def _clean():
    return make_assignments(make_customers(), make_campaigns())


def _customers():
    return make_customers()


def test_srm_treatment_share_matches_planted_value():
    injected, _ = inject_srm(_clean())
    n = len(injected)
    share = (injected["group"] == "treatment").mean()
    tolerance = 4 * np.sqrt(SRM_TREATMENT_SHARE * (1 - SRM_TREATMENT_SHARE) / n)
    assert abs(share - SRM_TREATMENT_SHARE) < tolerance


def test_srm_relabels_only_control_customers():
    clean = _clean()
    _, relabeled = inject_srm(clean)
    original_controls = set(clean.loc[clean["group"] == "control", "customer_id"])
    assert set(relabeled) <= original_controls


def test_srm_changes_only_group_labels():
    clean = _clean()
    injected, _ = inject_srm(clean)
    pd.testing.assert_frame_equal(
        injected.drop(columns="group"), clean.drop(columns="group")
    )


def test_srm_relabeled_count_matches_treatment_change():
    clean = _clean()
    injected, relabeled = inject_srm(clean)
    before = (clean["group"] == "treatment").sum()
    after = (injected["group"] == "treatment").sum()
    assert after - before == len(relabeled)


def test_srm_reproducible_under_seed():
    clean = _clean()
    first, first_ids = inject_srm(clean, seed=SEED)
    second, second_ids = inject_srm(clean, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids


def test_missing_device_count_matches_planted_rate():
    customers = _customers()
    injected, chosen = inject_missing_device(customers)
    expected = round(DEFECT_RATES["missing_device_type"] * len(customers))
    assert injected["device_type"].isna().sum() == expected
    assert len(chosen) == expected


def test_missing_device_changes_only_device_type():
    customers = _customers()
    injected, _ = inject_missing_device(customers)
    pd.testing.assert_frame_equal(
        injected.drop(columns="device_type"), customers.drop(columns="device_type")
    )


def test_missing_device_reproducible_under_seed():
    customers = _customers()
    first, first_ids = inject_missing_device(customers, seed=SEED)
    second, second_ids = inject_missing_device(customers, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids


def test_casing_count_matches_planted_rate():
    customers = _customers()
    injected, chosen = inject_casing(customers)
    expected = round(DEFECT_RATES["traffic_source_casing"] * len(customers))
    assert injected["traffic_source"].str.isupper().sum() == expected
    assert len(chosen) == expected


def test_casing_changes_only_case():
    customers = _customers()
    injected, _ = inject_casing(customers)
    assert (injected["traffic_source"].str.lower() == customers["traffic_source"]).all()
    pd.testing.assert_frame_equal(
        injected.drop(columns="traffic_source"),
        customers.drop(columns="traffic_source"),
    )


def test_casing_reproducible_under_seed():
    customers = _customers()
    first, first_ids = inject_casing(customers, seed=SEED)
    second, second_ids = inject_casing(customers, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids


def _events():
    assignments = make_assignments(make_customers(), make_campaigns())
    return make_events(assignments)


def test_campaign_zero_count_matches_planted_rate():
    events = _events()
    injected, chosen = inject_campaign_zero(events)
    expected = round(DEFECT_RATES["campaign_id_zero"] * len(events))
    assert (injected["campaign_id"] == 0).sum() == expected
    assert len(chosen) == expected


def test_campaign_zero_changes_only_campaign_id():
    events = _events()
    injected, _ = inject_campaign_zero(events)
    pd.testing.assert_frame_equal(
        injected.drop(columns="campaign_id"), events.drop(columns="campaign_id")
    )


def test_campaign_zero_reproducible_under_seed():
    events = _events()
    first, first_ids = inject_campaign_zero(events, seed=SEED)
    second, second_ids = inject_campaign_zero(events, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids


def test_both_groups_count_matches_planted_rate():
    clean = _clean()
    injected, chosen = inject_both_groups(clean)
    expected = round(DEFECT_RATES["customer_in_both_groups"] * len(clean))
    assert injected["customer_id"].duplicated().sum() == expected
    assert len(chosen) == expected


def test_both_groups_copies_have_opposite_label():
    injected, chosen = inject_both_groups(_clean())
    both = injected[injected["customer_id"].isin(chosen)]
    assert (both.groupby("customer_id")["group"].nunique() == 2).all()


def test_both_groups_keeps_original_rows():
    clean = _clean()
    injected, _ = inject_both_groups(clean)
    pd.testing.assert_frame_equal(
        injected.iloc[: len(clean)].reset_index(drop=True), clean
    )


def test_both_groups_reproducible_under_seed():
    clean = _clean()
    first, first_ids = inject_both_groups(clean, seed=SEED)
    second, second_ids = inject_both_groups(clean, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids


def _events_and_campaigns():
    campaigns = make_campaigns()
    events = make_events(make_assignments(make_customers(), campaigns))
    return events, campaigns


def test_early_events_count_matches_planted_rate():
    events, campaigns = _events_and_campaigns()
    injected, chosen = inject_early_events(events, campaigns)
    starts = injected["campaign_id"].map(
        campaigns.set_index("campaign_id")["start_date"]
    )
    expected = round(DEFECT_RATES["event_before_campaign_start"] * len(events))
    assert (injected["event_ts"] < starts).sum() == expected
    assert len(chosen) == expected


def test_early_events_are_one_to_ten_days_early():
    events, campaigns = _events_and_campaigns()
    injected, chosen = inject_early_events(events, campaigns)
    changed = injected[injected["event_id"].isin(chosen)]
    starts = changed["campaign_id"].map(
        campaigns.set_index("campaign_id")["start_date"]
    )
    days_early = (starts - changed["event_ts"]).dt.days
    assert days_early.between(1, 10).all()


def test_early_events_changes_only_timestamps():
    events, campaigns = _events_and_campaigns()
    injected, _ = inject_early_events(events, campaigns)
    pd.testing.assert_frame_equal(
        injected.drop(columns="event_ts"), events.drop(columns="event_ts")
    )


def test_early_events_reproducible_under_seed():
    events, campaigns = _events_and_campaigns()
    first, first_ids = inject_early_events(events, campaigns, seed=SEED)
    second, second_ids = inject_early_events(events, campaigns, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids


def test_duplicate_events_count_matches_planted_rate():
    events = _events()
    injected, chosen = inject_duplicate_events(events)
    expected = round(DEFECT_RATES["duplicate_event"] * len(events))
    assert injected["event_id"].duplicated().sum() == expected
    assert len(chosen) == expected


def test_duplicate_events_are_exact_copies():
    events = _events()
    injected, _ = inject_duplicate_events(events)
    assert len(injected.drop_duplicates()) == len(events)


def test_duplicate_events_reproducible_under_seed():
    events = _events()
    first, first_ids = inject_duplicate_events(events, seed=SEED)
    second, second_ids = inject_duplicate_events(events, seed=SEED)
    pd.testing.assert_frame_equal(first, second)
    assert first_ids == second_ids
