"""Treatment effect on the cleaned data (Step 6).

Intent-to-treat: every cleaned assigned customer is included, except for click
share, which is defined only for customers with events. Outcomes: conversion
(two-proportion z-test), revenue per customer and clicks per customer (Welch's
t-test, with a bootstrap CI for revenue), and click share among customers with
events (Welch's t-test). The four p-values are adjusted with Holm's correction.
Differences are treatment minus control. Seed: 42 (bootstrap). No train/test split.

Run: python -m ab_audit.effect

Output:

    conversion: difference 0.0150, p = 0.0043, Holm p = 0.0043
    revenue: difference 1.4209, p = 2.6e-05, Holm p = 5.3e-05
    clicks: difference 0.2021, p = 7e-44, Holm p = 2.1e-43
    click_share: difference 0.1035, p = 3.8e-48, Holm p = 1.5e-47
    revenue bootstrap 95% CI: (0.7619, 2.0858)
    revenue regression (unadjusted): coef 1.4209, robust SE 0.3381, p = 2.6e-05
    revenue regression (adjusted): coef 1.4384, robust SE 0.3370, p = 2e-05
"""

import math

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import norm, ttest_ind

from ab_audit.clean import clean_all
from ab_audit.config import SEED
from ab_audit.generate import generate


def conversion_test(assignments: pd.DataFrame, transactions: pd.DataFrame) -> dict:
    """Two-proportion z-test for conversion, treatment vs control."""
    buyers = transactions["customer_id"].unique()
    assigned = assignments.copy()
    assigned["bought"] = assigned["customer_id"].isin(buyers)
    summary = assigned.groupby("group")["bought"].agg(["sum", "count"])
    t_buy, t_n = summary.loc["treatment", "sum"], summary.loc["treatment", "count"]
    c_buy, c_n = summary.loc["control", "sum"], summary.loc["control", "count"]
    p_t, p_c = t_buy / t_n, c_buy / c_n
    pooled = (t_buy + c_buy) / (t_n + c_n)
    se = math.sqrt(pooled * (1 - pooled) * (1 / t_n + 1 / c_n))
    z = (p_t - p_c) / se
    return {
        "treatment_rate": p_t,
        "control_rate": p_c,
        "difference": p_t - p_c,
        "z": z,
        "p_value": 2 * norm.sf(abs(z)),
        "std_err": math.sqrt(p_t * (1 - p_t) / t_n + p_c * (1 - p_c) / c_n),
    }


def revenue_per_customer(assignments: pd.DataFrame, transactions: pd.DataFrame):
    """Total purchase amount per assigned customer, 0 for non-buyers."""
    totals = transactions.groupby("customer_id")["amount"].sum()
    return totals.reindex(assignments["customer_id"], fill_value=0).to_numpy()


def clicks_per_customer(assignments: pd.DataFrame, events: pd.DataFrame):
    """Number of click events per assigned customer, 0 if none."""
    clicks = events[events["event_type"] == "click"]
    counts = clicks.groupby("customer_id").size()
    return counts.reindex(assignments["customer_id"], fill_value=0).to_numpy()


def welch_test(values: np.ndarray, groups: np.ndarray) -> dict:
    """Welch's t-test of treatment vs control means."""
    treat = values[groups == "treatment"]
    control = values[groups == "control"]
    t_stat, p_value = ttest_ind(treat, control, equal_var=False)
    return {
        "treatment_mean": treat.mean(),
        "control_mean": control.mean(),
        "difference": treat.mean() - control.mean(),
        "t": t_stat,
        "p_value": p_value,
        "std_err": math.sqrt(
            treat.var(ddof=1) / len(treat) + control.var(ddof=1) / len(control)
        ),
    }


def click_share_test(assignments: pd.DataFrame, events: pd.DataFrame) -> dict:
    """Welch's t-test of click share, among customers with at least one event."""
    totals = events.groupby("customer_id").size()
    clicks = events[events["event_type"] == "click"].groupby("customer_id").size()
    share = clicks.reindex(totals.index, fill_value=0) / totals
    frame = (
        share.rename("share")
        .to_frame()
        .join(assignments.set_index("customer_id")["group"])
    )
    return welch_test(frame["share"].to_numpy(), frame["group"].to_numpy())


def bootstrap_difference_ci(
    values: np.ndarray, groups: np.ndarray, n: int = 10000, seed: int = SEED
) -> np.ndarray:
    """95% percentile bootstrap CI for treatment minus control mean."""
    rng = np.random.default_rng(seed)
    treat = values[groups == "treatment"]
    control = values[groups == "control"]
    diffs = np.empty(n)
    for i in range(n):
        t = rng.choice(treat, size=len(treat), replace=True)
        c = rng.choice(control, size=len(control), replace=True)
        diffs[i] = t.mean() - c.mean()
    return np.percentile(diffs, [2.5, 97.5])


def holm(p_values: dict) -> dict:
    """Holm-adjusted p-values: sort, multiply by (m - rank), keep running max."""
    items = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(items)
    adjusted = {}
    running = 0.0
    for rank, (name, p) in enumerate(items):
        running = max(running, min(1.0, (m - rank) * p))
        adjusted[name] = running
    return adjusted


def revenue_regression(
    assignments: pd.DataFrame, transactions: pd.DataFrame, customers: pd.DataFrame
) -> dict:
    """OLS of revenue on treatment, unadjusted and adjusted,
    with HC3 standard errors."""
    df = assignments.copy()
    df["revenue"] = revenue_per_customer(assignments, transactions)
    df["treatment"] = (df["group"] == "treatment").astype(int)
    attributes = customers[["customer_id", "region", "device_type", "traffic_source"]]
    df = df.merge(attributes, on="customer_id")

    formulas = {
        "unadjusted": "revenue ~ treatment",
        "adjusted": (
            "revenue ~ treatment + C(region) + C(device_type) + C(traffic_source)"
        ),
    }
    results = {}
    for name, formula in formulas.items():
        fit = smf.ols(formula, data=df).fit(cov_type="HC3")
        ci = fit.conf_int().loc["treatment"]
        results[name] = {
            "coef": fit.params["treatment"],
            "std_err": fit.bse["treatment"],
            "p_value": fit.pvalues["treatment"],
            "ci_low": ci[0],
            "ci_high": ci[1],
        }
    return results


if __name__ == "__main__":
    tables, _ = generate(SEED)
    cleaned = clean_all(tables)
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
    adjusted = holm({name: r["p_value"] for name, r in results.items()})

    for name, r in results.items():
        print(
            f"{name}: difference {r['difference']:.4f}, "
            f"p = {r['p_value']:.2g}, Holm p = {adjusted[name]:.2g}"
        )
    ci = bootstrap_difference_ci(
        revenue_per_customer(assignments, transactions), groups
    )
    print(f"revenue bootstrap 95% CI: ({ci[0]:.4f}, {ci[1]:.4f})")
    reg = revenue_regression(assignments, transactions, cleaned["customers"])
    for name, r in reg.items():
        print(
            f"revenue regression ({name}): coef {r['coef']:.4f}, "
            f"robust SE {r['std_err']:.4f}, p = {r['p_value']:.2g}"
        )
