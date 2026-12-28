"""Cleaning steps for the audit data.

Each function takes one raw table and returns a cleaned copy. The steps
follow the findings from the SQL audit (Step 2). Nothing is written to disk
here; generate.py writes the raw data and the Step 4 check reads the cleaned
output.

Run the tests with: python -m ab_audit.clean

Output:
    customers 20000
    campaigns 5
    assignments 12450
    events 23856
    products 20
    transactions 1177
"""

import pandas as pd


def clean_all(
    tables: dict[str, pd.DataFrame], skip: frozenset[str] | set[str] = frozenset()
) -> dict[str, pd.DataFrame]:
    """Run the cleaning steps in order, skipping any named in skip."""
    customers = tables["customers"]
    if "casing" not in skip:
        customers = lowercase_source(customers)
    if "missing_device" not in skip:
        customers = label_missing_device(customers)

    assignments = tables["assignments"]
    if "both_groups" not in skip:
        assignments = drop_both_groups(assignments)
    kept = assignments["customer_id"]

    events = tables["events"]
    if "duplicates" not in skip:
        events = dedupe_events(events)
    if "campaign_zero" not in skip:
        events = drop_campaign_zero(events)
    if "early_events" not in skip:
        events = drop_early_events(events, tables["campaigns"])
    events = events[events["customer_id"].isin(kept)].copy()

    transactions = tables["transactions"]
    transactions = transactions[transactions["customer_id"].isin(kept)].copy()

    return {
        "customers": customers,
        "campaigns": tables["campaigns"],
        "assignments": assignments,
        "events": events,
        "products": tables["products"],
        "transactions": transactions,
    }


def label_missing_device(customers: pd.DataFrame) -> pd.DataFrame:
    """Label missing device_type values as 'unknown'."""
    out = customers.copy()
    out["device_type"] = out["device_type"].fillna("unknown")
    return out


STEPS = (
    "both_groups",
    "missing_device",
    "casing",
    "duplicates",
    "campaign_zero",
    "early_events",
)


def lowercase_source(customers: pd.DataFrame) -> pd.DataFrame:
    """Lowercase traffic_source."""
    out = customers.copy()
    out["traffic_source"] = out["traffic_source"].str.lower()
    return out


def drop_both_groups(assignments: pd.DataFrame) -> pd.DataFrame:
    """Remove every assignment row for customers who have more than one group label."""
    groups_per_customer = assignments.groupby("customer_id")["group"].nunique()
    both = groups_per_customer[groups_per_customer > 1].index
    return assignments[~assignments["customer_id"].isin(both)].copy()


def dedupe_events(events: pd.DataFrame) -> pd.DataFrame:
    """Keep the first row for each event_id."""
    return events.drop_duplicates(subset="event_id", keep="first").copy()


def drop_campaign_zero(events: pd.DataFrame) -> pd.DataFrame:
    """Remove events whose campaign_id is 0."""
    return events[events["campaign_id"] != 0].copy()


def drop_early_events(events: pd.DataFrame, campaigns: pd.DataFrame) -> pd.DataFrame:
    """Remove events dated before the start of their campaign."""
    starts = campaigns[["campaign_id", "start_date"]].copy()
    starts["start_date"] = pd.to_datetime(starts["start_date"])
    merged = events.merge(starts, on="campaign_id", how="left")
    event_day = pd.to_datetime(merged["event_ts"]).dt.normalize()
    keep = ~(event_day < merged["start_date"]).to_numpy()
    return events[keep].copy()


if __name__ == "__main__":
    from ab_audit.config import SEED
    from ab_audit.generate import generate

    tables, _ = generate(SEED)
    cleaned = clean_all(tables)
    for name, df in cleaned.items():
        print(name, len(df))
