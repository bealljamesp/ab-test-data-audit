"""Inject planted data defects into the clean base tables.

inject_srm relabels randomly chosen control customers as treatment until the
treatment share reaches SRM_TREATMENT_SHARE. Their outcomes are unchanged, so
the group labels no longer match the original assignment.

Run: python -m ab_audit.defects

Output:
    group
    treatment    0.52
    control      0.48
    Name: proportion, dtype: float64
    188
"""

import numpy as np
import pandas as pd

from ab_audit.config import DEFECT_RATES, SEED, SRM_TREATMENT_SHARE
from ab_audit.tables import make_assignments, make_campaigns, make_customers

SRM_STREAM = 6
DEVICE_STREAM = 7
CASING_STREAM = 8
CAMPAIGN_ZERO_STREAM = 9
BOTH_GROUPS_STREAM = 10
EARLY_EVENT_STREAM = 11
DUPLICATE_EVENT_STREAM = 12


def inject_srm(
    assignments: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Relabel random control customers as treatment to create a mismatch.
    12576 * 0.52 = 6539.52, approximately 6540 treatment customers after injection.
    Relabeled count is the target minus treatment customers already present: 188.
    """
    rng = np.random.default_rng([seed, SRM_STREAM])
    n = len(assignments)
    n_treatment = int((assignments["group"] == "treatment").sum())
    n_relabel = round(SRM_TREATMENT_SHARE * n) - n_treatment
    assert n_relabel > 0, "clean split is already at or above the planted share"

    control_ids = assignments.loc[assignments["group"] == "control", "customer_id"]
    chosen = rng.choice(control_ids.to_numpy(), size=n_relabel, replace=False)

    injected = assignments.copy()
    injected.loc[injected["customer_id"].isin(chosen), "group"] = "treatment"
    return injected, sorted(int(i) for i in chosen)


def _pick_customer_ids(customers: pd.DataFrame, rate: float, stream: int, seed: int):
    """Choose a random share of customer IDs, without repeats."""
    rng = np.random.default_rng([seed, stream])
    n_pick = round(rate * len(customers))
    chosen = rng.choice(customers["customer_id"].to_numpy(), size=n_pick, replace=False)
    return sorted(int(i) for i in chosen)


def inject_missing_device(
    customers: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Blank out device type for a random share of customers.
    20000 * 0.05 = 1000 customers with a missing device type.
    """
    chosen = _pick_customer_ids(
        customers, DEFECT_RATES["missing_device_type"], DEVICE_STREAM, seed
    )
    injected = customers.copy()
    injected.loc[injected["customer_id"].isin(chosen), "device_type"] = None
    return injected, chosen


def inject_casing(
    customers: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Upper-case the traffic source for a random share of customers.
    20000 * 0.10 = 2000 customers with upper-case traffic source.
    """
    chosen = _pick_customer_ids(
        customers, DEFECT_RATES["traffic_source_casing"], CASING_STREAM, seed
    )
    injected = customers.copy()
    mask = injected["customer_id"].isin(chosen)
    injected.loc[mask, "traffic_source"] = injected.loc[
        mask, "traffic_source"
    ].str.upper()
    return injected, chosen


def inject_both_groups(
    assignments: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Add a copy of some assignments with the opposite group label.
    12576 * 0.01 = 125.76, approximately 126 duplicate assignment rows.
    """
    rng = np.random.default_rng([seed, BOTH_GROUPS_STREAM])
    n_pick = round(DEFECT_RATES["customer_in_both_groups"] * len(assignments))
    rows = rng.choice(len(assignments), size=n_pick, replace=False)
    copies = assignments.iloc[rows].copy()
    copies["group"] = np.where(copies["group"] == "treatment", "control", "treatment")
    injected = pd.concat([assignments, copies], ignore_index=True)
    return injected, sorted(int(i) for i in assignments.iloc[rows]["customer_id"])


def inject_duplicate_events(
    events: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Repeat some event rows exactly, with the same event_id.
    25361 * 0.01 = 253.61, approximately 254 duplicate events will be injected.
    """
    rng = np.random.default_rng([seed, DUPLICATE_EVENT_STREAM])
    n_pick = round(DEFECT_RATES["duplicate_event"] * len(events))
    rows = rng.choice(len(events), size=n_pick, replace=False)
    injected = pd.concat([events, events.iloc[rows]], ignore_index=True)
    return injected, sorted(int(i) for i in events.iloc[rows]["event_id"])


def inject_early_events(
    events: pd.DataFrame, campaigns: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Move some events to 1 to 10 days before their campaign starts.
    25361 * 0.02 = 507.22, approximately 507 events moved.

    Run this before inject_campaign_zero, because a campaign_id of 0 has no
    start date to look up.
    """
    rng = np.random.default_rng([seed, EARLY_EVENT_STREAM])
    n_pick = round(DEFECT_RATES["event_before_campaign_start"] * len(events))
    chosen = rng.choice(events["event_id"].to_numpy(), size=n_pick, replace=False)

    injected = events.copy()
    mask = injected["event_id"].isin(chosen)
    starts = injected.loc[mask, "campaign_id"].map(
        campaigns.set_index("campaign_id")["start_date"]
    )
    days_early = rng.integers(1, 11, size=mask.sum())
    injected.loc[mask, "event_ts"] = starts.to_numpy() - pd.to_timedelta(
        days_early, unit="D"
    )
    return injected, sorted(int(i) for i in chosen)


def inject_campaign_zero(
    events: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, list[int]]:
    """Set campaign_id to 0 for a random share of events.
    25361 * 0.03 = 760.83, approximately 761 events set to campaign 0.
    """
    rng = np.random.default_rng([seed, CAMPAIGN_ZERO_STREAM])
    n_pick = round(DEFECT_RATES["campaign_id_zero"] * len(events))
    chosen = rng.choice(events["event_id"].to_numpy(), size=n_pick, replace=False)
    injected = events.copy()
    injected.loc[injected["event_id"].isin(chosen), "campaign_id"] = 0
    return injected, sorted(int(i) for i in chosen)


if __name__ == "__main__":
    assignments = make_assignments(make_customers(), make_campaigns())
    injected, relabeled = inject_srm(assignments)
    print(injected["group"].value_counts(normalize=True).round(3))
    print(len(relabeled))
