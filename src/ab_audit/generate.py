"""
Generate the synthetic A/B test tables and the ground truth manifest.

Builds the clean tables from the seed, then injects each planted defect in a
fixed order. Purchases and clicks come from the clean assignments, so the
defects are data errors on top of the true experiment. Writes six CSV files
and ground_truth.json to the output folder.

Seed: SEED from config.py, overridable with --seed. Split: none.

Run: python -m ab_audit.generate --seed 42 --out data

Output:
    customers: 20000 rows
    campaigns: 5 rows
    assignments: 12702 rows
    events: 25615 rows
    products: 20 rows
    transactions: 1184 rows
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from ab_audit import config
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
    make_products,
    make_transactions,
)


def generate(seed: int = config.SEED) -> tuple[dict[str, pd.DataFrame], dict]:
    """Return the defective tables and the ground truth for one seed."""
    campaigns = make_campaigns()
    clean_customers = make_customers(seed=seed)
    clean_assignments = make_assignments(clean_customers, campaigns, seed=seed)
    clean_events = make_events(clean_assignments, seed=seed)
    products = make_products(seed=seed)
    transactions = make_transactions(clean_assignments, products, seed=seed)

    """Inject defects into the clean tables in a fixed order."""

    customers, device_ids = inject_missing_device(clean_customers, seed=seed)
    customers, casing_ids = inject_casing(customers, seed=seed)

    assignments, srm_ids = inject_srm(clean_assignments, seed=seed)
    assignments, both_ids = inject_both_groups(assignments, seed=seed)

    events, early_ids = inject_early_events(clean_events, campaigns, seed=seed)
    events, zero_ids = inject_campaign_zero(events, seed=seed)
    events, duplicate_ids = inject_duplicate_events(events, seed=seed)

    tables = {
        "customers": customers,
        "campaigns": campaigns,
        "assignments": assignments,
        "events": events,
        "products": products,
        "transactions": transactions,
    }
    truth = {
        "seed": seed,
        "planted_effects": {
            "intended_treatment_share": config.INTENDED_TREATMENT_SHARE,
            "conversion_control": config.CONVERSION_CONTROL,
            "conversion_treatment": config.CONVERSION_TREATMENT,
            "conversion_window_days": config.CONVERSION_WINDOW_DAYS,
            "revenue_mean_control": config.REVENUE_MEAN_CONTROL,
            "revenue_mean_treatment": config.REVENUE_MEAN_TREATMENT,
            "click_share_control": config.CLICK_SHARE_CONTROL,
            "click_share_treatment": config.CLICK_SHARE_TREATMENT,
            "data_end_date": config.DATA_END_DATE,
        },
        "defects": {
            "srm": {
                "observed_treatment_share": config.SRM_TREATMENT_SHARE,
                "customer_ids": srm_ids,
            },
            "customer_in_both_groups": {"customer_ids": both_ids},
            "missing_device_type": {"customer_ids": device_ids},
            "traffic_source_casing": {"customer_ids": casing_ids},
            "event_before_campaign_start": {"event_ids": early_ids},
            "campaign_id_zero": {"event_ids": zero_ids},
            "duplicate_event": {"event_ids": duplicate_ids},
        },
    }
    return tables, truth


def write(tables: dict[str, pd.DataFrame], truth: dict, out_dir: Path) -> None:
    """Write each table as a CSV, and the ground truth as JSON."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(out_dir / f"{name}.csv", index=False)
    (out_dir / "ground_truth.json").write_text(json.dumps(truth, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the synthetic A/B test data."
    )
    parser.add_argument("--seed", type=int, default=config.SEED)
    parser.add_argument("--out", type=Path, default=Path("data"))
    args = parser.parse_args()

    tables, truth = generate(args.seed)
    write(tables, truth, args.out)
    for name, table in tables.items():
        print(f"{name}: {len(table)} rows")


if __name__ == "__main__":
    main()
