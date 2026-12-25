import numpy as np
import pandas as pd

from ab_audit.config import (
    CLICK_SHARE_CONTROL,
    CLICK_SHARE_TREATMENT,
    CONVERSION_CONTROL,
    CONVERSION_TREATMENT,
    CONVERSION_WINDOW_DAYS,
    DATA_END_DATE,
    N_CUSTOMERS,
    N_PRODUCTS,
    REVENUE_MEAN_CONTROL,
    REVENUE_MEAN_TREATMENT,
    SEED,
)
from ab_audit.tables import (
    PRODUCT_CATEGORIES,
    PRODUCT_PRICE_HIGH,
    PRODUCT_PRICE_LOW,
    make_assignments,
    make_campaigns,
    make_customers,
    make_events,
    make_products,
    make_transactions,
)

EXPECTED_COLUMNS = [
    "customer_id",
    "region",
    "device_type",
    "traffic_source",
    "signup_date",
]


def _assignments():
    return make_assignments(make_customers(), make_campaigns())


def _events():
    assignments = _assignments()
    return assignments, make_events(assignments)


def _transactions():
    assignments = _assignments()
    products = make_products()
    return assignments, products, make_transactions(assignments, products)


def test_customers_shape_and_columns():
    df = make_customers()
    assert df.shape == (N_CUSTOMERS, len(EXPECTED_COLUMNS))
    assert list(df.columns) == EXPECTED_COLUMNS


def test_customers_reproducible_under_seed():
    pd.testing.assert_frame_equal(make_customers(seed=SEED), make_customers(seed=SEED))


def test_different_seed_changes_customers():
    a = make_customers(seed=SEED)
    b = make_customers(seed=SEED + 1)
    assert not a.equals(b)


def test_campaigns_do_not_overlap():
    campaigns = make_campaigns()
    starts = campaigns["start_date"].iloc[1:].to_numpy()
    previous_ends = campaigns["end_date"].iloc[:-1].to_numpy()
    assert (starts > previous_ends).all()


def test_assignments_one_row_per_customer():
    assert _assignments()["customer_id"].is_unique


def test_assignments_inside_campaign_window():
    campaigns = make_campaigns()
    assignments = make_assignments(make_customers(), campaigns)
    merged = assignments.merge(campaigns, on="campaign_id")
    assert (merged["assigned_date"] >= merged["start_date"]).all()
    assert (merged["assigned_date"] <= merged["end_date"]).all()


def test_assignments_on_signup_date():
    customers = make_customers()
    assignments = make_assignments(customers, make_campaigns())
    merged = assignments.merge(
        customers[["customer_id", "signup_date"]], on="customer_id"
    )
    assert (merged["assigned_date"] == merged["signup_date"]).all()


def test_assignments_complete_window_before_data_end():
    window_end = _assignments()["assigned_date"] + pd.to_timedelta(
        CONVERSION_WINDOW_DAYS, unit="D"
    )
    assert (window_end <= pd.Timestamp(DATA_END_DATE)).all()


def test_assignment_groups_are_valid():
    assert set(_assignments()["group"]) <= {"treatment", "control"}


def test_assignments_reproducible_under_seed():
    customers = make_customers()
    campaigns = make_campaigns()
    pd.testing.assert_frame_equal(
        make_assignments(customers, campaigns, seed=SEED),
        make_assignments(customers, campaigns, seed=SEED),
    )


def test_events_inside_conversion_window():
    assignments, events = _events()
    merged = events.merge(
        assignments[["customer_id", "assigned_date"]], on="customer_id"
    )
    window_end = merged["assigned_date"] + pd.to_timedelta(
        CONVERSION_WINDOW_DAYS, unit="D"
    )
    assert (merged["event_ts"] >= merged["assigned_date"]).all()
    assert (merged["event_ts"] < window_end).all()


def test_events_match_assignments():
    assignments, events = _events()
    pairs = assignments[["customer_id", "campaign_id"]]
    event_pairs = events[["customer_id", "campaign_id"]].drop_duplicates()
    matched = event_pairs.merge(
        pairs, on=["customer_id", "campaign_id"], how="left", indicator=True
    )
    assert (matched["_merge"] == "both").all()


def test_event_types_are_valid():
    _, events = _events()
    assert set(events["event_type"]) <= {"click", "view"}


def test_click_share_matches_planted_values():
    assignments, events = _events()
    by_group = events.merge(assignments[["customer_id", "group"]], on="customer_id")
    is_click = by_group["event_type"] == "click"
    share = is_click.groupby(by_group["group"]).mean()
    assert abs(share["treatment"] - CLICK_SHARE_TREATMENT) < 0.02
    assert abs(share["control"] - CLICK_SHARE_CONTROL) < 0.02


def test_events_reproducible_under_seed():
    assignments = _assignments()
    pd.testing.assert_frame_equal(
        make_events(assignments, seed=SEED), make_events(assignments, seed=SEED)
    )


def test_products_shape_and_prices():
    products = make_products()
    assert len(products) == N_PRODUCTS
    assert products["price"].between(PRODUCT_PRICE_LOW, PRODUCT_PRICE_HIGH).all()
    assert set(products["category"]) <= set(PRODUCT_CATEGORIES)


def test_products_reproducible_under_seed():
    pd.testing.assert_frame_equal(make_products(seed=SEED), make_products(seed=SEED))


def test_transactions_one_per_buyer():
    _, _, transactions = _transactions()
    assert transactions["customer_id"].is_unique


def test_transactions_only_from_assigned_customers():
    assignments, _, transactions = _transactions()
    matched = transactions[["customer_id"]].merge(
        assignments[["customer_id"]], on="customer_id", how="left", indicator=True
    )
    assert (matched["_merge"] == "both").all()


def test_purchases_inside_conversion_window():
    assignments, _, transactions = _transactions()
    merged = transactions.merge(
        assignments[["customer_id", "assigned_date"]], on="customer_id"
    )
    window_end = merged["assigned_date"] + pd.to_timedelta(
        CONVERSION_WINDOW_DAYS, unit="D"
    )
    assert (merged["purchase_ts"] >= merged["assigned_date"]).all()
    assert (merged["purchase_ts"] < window_end).all()


def test_conversion_matches_planted_values():
    assignments, _, transactions = _transactions()
    bought = assignments["customer_id"].isin(transactions["customer_id"])
    for group, planted in [
        ("treatment", CONVERSION_TREATMENT),
        ("control", CONVERSION_CONTROL),
    ]:
        in_group = assignments["group"] == group
        rate = bought.loc[in_group].mean()
        tolerance = 4 * np.sqrt(planted * (1 - planted) / in_group.sum())
        assert abs(rate - planted) < tolerance


def test_revenue_means_match_planted_values():
    assignments, _, transactions = _transactions()
    by_group = transactions.merge(
        assignments[["customer_id", "group"]], on="customer_id"
    )
    for group, planted in [
        ("treatment", REVENUE_MEAN_TREATMENT),
        ("control", REVENUE_MEAN_CONTROL),
    ]:
        amounts = by_group.loc[by_group["group"] == group, "amount"]
        tolerance = 4 * amounts.std() / np.sqrt(len(amounts))
        assert abs(amounts.mean() - planted) < tolerance


def test_transactions_reproducible_under_seed():
    assignments = _assignments()
    products = make_products()
    pd.testing.assert_frame_equal(
        make_transactions(assignments, products, seed=SEED),
        make_transactions(assignments, products, seed=SEED),
    )


def test_events_have_unique_sequential_ids():
    _, events = _events()
    assert events["event_id"].tolist() == list(range(1, len(events) + 1))
