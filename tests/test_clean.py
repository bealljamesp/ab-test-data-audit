import pandas as pd
import pytest

from ab_audit.clean import clean_all
from ab_audit.config import SEED
from ab_audit.generate import generate


@pytest.fixture(scope="session")
def cleaned():
    tables, _ = generate(SEED)
    return clean_all(tables)


def test_row_counts(cleaned):
    assert len(cleaned["customers"]) == 20000
    assert len(cleaned["assignments"]) == 12450
    assert len(cleaned["events"]) == 23856
    assert len(cleaned["transactions"]) == 1177


def test_customers_are_fixed(cleaned):
    customers = cleaned["customers"]
    assert customers["device_type"].isna().sum() == 0
    assert (
        customers["traffic_source"] == customers["traffic_source"].str.lower()
    ).all()


def test_one_group_per_customer(cleaned):
    per_customer = cleaned["assignments"].groupby("customer_id")["group"].nunique()
    assert (per_customer == 1).all()


def test_events_are_unique_and_valid(cleaned):
    events = cleaned["events"]
    assert events["event_id"].is_unique
    assert (events["campaign_id"] != 0).all()


def test_no_early_events(cleaned):
    events = cleaned["events"]
    starts = pd.to_datetime(cleaned["campaigns"].set_index("campaign_id")["start_date"])
    event_day = pd.to_datetime(events["event_ts"]).dt.normalize()
    assert (event_day >= events["campaign_id"].map(starts)).all()


def test_no_rows_for_removed_customers(cleaned):
    kept = set(cleaned["assignments"]["customer_id"])
    assert set(cleaned["events"]["customer_id"]) <= kept
    assert set(cleaned["transactions"]["customer_id"]) <= kept
