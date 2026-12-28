"""Recovery check: compare audit findings with the planted defects.

For each check that returns IDs, the audit's IDs are compared with the planted
IDs in data/ground_truth.json. Caught means planted and found, missed means
planted but not found, and false positives means found but not planted.
SRM is reported separately: the audit detects the mismatch, but its SQL cannot
name the relabeled customers.

Seed: 42. Run the generator first, then the check from the repo root:
    python -m ab_audit.generate --seed 42 --out data
    python -m ab_audit.recover

Output:

                        check  planted  found  caught  missed  false_positives
  early events, campaign join      507    489     489      18                0
early events, assignment join      507    507     507       0                0
                campaign_id 0      761    761     761       0                0
     customers in both groups      126    126     126       0                0
          missing device_type     1000   1000    1000       0                0
        traffic_source casing     2000   2000    2000       0                0
             duplicate events      254    254     254       0                0
SRM: observed treatment share 0.5199 (planted 0.52), p = 7.1e-06, detected = True
"""

import json
from pathlib import Path

import pandas as pd
from scipy.stats import chisquare

from ab_audit.audit import load_database, run_check

TRUTH_PATH = Path("data/ground_truth.json")

# (label, SQL check name, defect key in ground truth, ID column)
CHECKS = [
    (
        "early events, campaign join",
        "timing",
        "event_before_campaign_start",
        "event_id",
    ),
    (
        "early events, assignment join",
        "timing_by_assignment",
        "event_before_campaign_start",
        "event_id",
    ),
    ("campaign_id 0", "codes", "campaign_id_zero", "event_id"),
    (
        "customers in both groups",
        "both_groups",
        "customer_in_both_groups",
        "customer_id",
    ),
    ("missing device_type", "missing_device", "missing_device_type", "customer_id"),
    ("traffic_source casing", "casing", "traffic_source_casing", "customer_id"),
    ("duplicate events", "duplicate_event_ids", "duplicate_event", "event_id"),
]


def score(found: set, planted: set) -> dict:
    """Count caught, missed, and false-positive IDs for one check."""
    return {
        "planted": len(planted),
        "found": len(found),
        "caught": len(found & planted),
        "missed": len(planted - found),
        "false_positives": len(found - planted),
    }


def recover_ids(conn, truth: dict) -> pd.DataFrame:
    """Score every ID-based check against the planted IDs."""
    rows = []
    for label, check, defect, id_col in CHECKS:
        found = set(run_check(conn, check)[id_col])
        planted = set(truth["defects"][defect][f"{id_col}s"])
        rows.append({"check": label, **score(found, planted)})
    return pd.DataFrame(rows)


def recover_srm(conn, truth: dict) -> dict:
    """Report whether the SRM check detects the mismatch, and the observed share."""
    counts = run_check(conn, "srm").set_index("group")["n"]
    _, p = chisquare([counts["control"], counts["treatment"]])
    return {
        "planted_treatment_share": truth["defects"]["srm"]["observed_treatment_share"],
        "observed_treatment_share": counts["treatment"] / counts.sum(),
        "p_value": p,
        "detected": p < 0.05,
    }


if __name__ == "__main__":
    truth = json.loads(TRUTH_PATH.read_text())
    conn = load_database("data")
    print(recover_ids(conn, truth).to_string(index=False))
    srm = recover_srm(conn, truth)
    print(
        f"SRM: observed treatment share {srm['observed_treatment_share']:.4f} "
        f"(planted {srm['planted_treatment_share']}), "
        f"p = {srm['p_value']:.2g}, detected = {srm['detected']}"
    )
