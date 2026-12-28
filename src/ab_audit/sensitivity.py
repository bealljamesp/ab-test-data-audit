"""Sensitivity analysis (Step 7): how the estimates change when a cleaning step is
skipped.

Variants: all steps (baseline), each step skipped in turn (leave one out), and
no cleaning at all (raw). Outcomes: conversion, revenue per customer, clicks per
customer, and click share among customers with events. Each estimate is treatment
minus control, with a 95% normal-approximation interval. Holm is not applied: the
table compares estimates, it does not test them. Seed: 42.

Run: python -m ab_audit.sensitivity

Output:

                variant     outcome  difference  ci_low  ci_high
                all steps  conversion      0.0150  0.0047   0.0252
                all steps     revenue      1.4209  0.7584   2.0835
                all steps      clicks      0.2021  0.1737   0.2305
                all steps click_share      0.1035  0.0897   0.1174
    without both_groups  conversion      0.0148  0.0046   0.0249
    without both_groups     revenue      1.3962  0.7435   2.0489
    without both_groups      clicks      0.1980  0.1698   0.2262
    without both_groups click_share      0.1015  0.0878   0.1152
    without missing_device  conversion      0.0150  0.0047   0.0252
    without missing_device     revenue      1.4209  0.7584   2.0835
    without missing_device      clicks      0.2021  0.1737   0.2305
    without missing_device click_share      0.1035  0.0897   0.1174
            without casing  conversion      0.0150  0.0047   0.0252
            without casing     revenue      1.4209  0.7584   2.0835
            without casing      clicks      0.2021  0.1737   0.2305
            without casing click_share      0.1035  0.0897   0.1174
        without duplicates  conversion      0.0150  0.0047   0.0252
        without duplicates     revenue      1.4209  0.7584   2.0835
        without duplicates      clicks      0.2050  0.1762   0.2337
        without duplicates click_share      0.1035  0.0897   0.1174
    without campaign_zero  conversion      0.0150  0.0047   0.0252
    without campaign_zero     revenue      1.4209  0.7584   2.0835
    without campaign_zero      clicks      0.2051  0.1762   0.2340
    without campaign_zero click_share      0.1010  0.0874   0.1147
    without early_events  conversion      0.0150  0.0047   0.0252
    without early_events     revenue      1.4209  0.7584   2.0835
    without early_events      clicks      0.2055  0.1768   0.2341
    without early_events click_share      0.1042  0.0905   0.1179
        raw, no cleaning  conversion      0.0148  0.0046   0.0249
        raw, no cleaning     revenue      1.3962  0.7435   2.0489
        raw, no cleaning      clicks      0.2077  0.1784   0.2371
        raw, no cleaning click_share      0.0996  0.0862   0.1130
"""

import pandas as pd

from ab_audit.clean import STEPS, clean_all
from ab_audit.config import SEED
from ab_audit.effect import (
    click_share_test,
    clicks_per_customer,
    conversion_test,
    revenue_per_customer,
    welch_test,
)
from ab_audit.generate import generate

Z_95 = 1.96


def estimates(cleaned: dict) -> dict:
    """Difference and 95% interval for each outcome, from one cleaned pipeline."""
    assignments = cleaned["assignments"]
    transactions = cleaned["transactions"]
    events = cleaned["events"]
    groups = assignments["group"].to_numpy()

    results = {
        "conversion": conversion_test(assignments, transactions),
        "revenue": welch_test(revenue_per_customer(assignments, transactions), groups),
        "clicks": welch_test(clicks_per_customer(assignments, events), groups),
        "click_share": click_share_test(assignments, events),
    }
    out = {}
    for name, r in results.items():
        out[name] = {
            "difference": r["difference"],
            "ci_low": r["difference"] - Z_95 * r["std_err"],
            "ci_high": r["difference"] + Z_95 * r["std_err"],
        }
    return out


def sensitivity_table(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per variant and outcome."""
    variants = {"all steps": clean_all(tables)}
    for step in STEPS:
        variants[f"without {step}"] = clean_all(tables, skip={step})
    variants["raw, no cleaning"] = clean_all(tables, skip=set(STEPS))

    rows = []
    for label, cleaned in variants.items():
        for outcome, r in estimates(cleaned).items():
            rows.append({"variant": label, "outcome": outcome, **r})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    tables, _ = generate(SEED)
    table = sensitivity_table(tables)
    print(table.round(4).to_string(index=False))
