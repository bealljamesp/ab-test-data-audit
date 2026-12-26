"""
Build base tables for the synthetic A/B test, from the seed in config.py.

make_customers returns the customers table: one row per customer with
region, device type, traffic source, and signup date. make_campaigns
returns the campaigns table on a fixed schedule. Split: none, because
the generator does not split data here.

Run: python -m ab_audit.tables

Output:

   customer_id region device_type traffic_source signup_date
0            1  north      mobile          email  2025-05-12
1            2   west      mobile         search  2025-04-17
2            3  south     desktop         social  2025-01-04
3            4  south     desktop         search  2025-02-14
4            5  south     desktop          email  2025-03-11
   campaign_id start_date   end_date
0            1 2025-02-01 2025-03-18
1            2 2025-04-02 2025-05-17
2            3 2025-06-01 2025-07-16
3            4 2025-07-31 2025-09-14
4            5 2025-09-29 2025-11-13
   customer_id  campaign_id      group assigned_date
0            1            2  treatment    2025-05-12
1            2            2    control    2025-04-17
2            4            1  treatment    2025-02-14
3            5            1  treatment    2025-03-11
4            6            1  treatment    2025-02-09
   event_id  customer_id  campaign_id            event_ts event_type
0         1            1            2 2025-05-16 02:34:59      click
1         2            2            2 2025-04-20 17:03:30       view
2         3            2            2 2025-04-19 20:22:44       view
3         4            2            2 2025-04-19 03:36:12      click
4         5            2            2 2025-04-18 01:32:56       view
   product_id     category  price
0           1  electronics  76.07
1           2      apparel  29.88
2           3      apparel  98.75
3           4      apparel   5.27
4           5      apparel   7.67
   transaction_id  customer_id  product_id         purchase_ts  amount
0               1            4           4 2025-02-15 09:03:42   29.61
1               2           18          10 2025-08-17 09:43:14   32.97
2               3           29           9 2025-10-20 03:46:56   81.11
3               4           59           8 2025-10-29 16:37:19  106.09
4               5           62           8 2025-03-10 00:38:57   31.91
"""

import numpy as np
import pandas as pd

from ab_audit.config import (
    CLICK_SHARE_CONTROL,
    CLICK_SHARE_TREATMENT,
    CONVERSION_CONTROL,
    CONVERSION_TREATMENT,
    CONVERSION_WINDOW_DAYS,
    DATA_END_DATE,
    EVENTS_MEAN_PER_CUSTOMER,
    INTENDED_TREATMENT_SHARE,
    N_CAMPAIGNS,
    N_CUSTOMERS,
    N_PRODUCTS,
    REVENUE_MEAN_CONTROL,
    REVENUE_MEAN_TREATMENT,
    REVENUE_SHAPE,
    SEED,
)

REGIONS = ["north", "south", "west"]
DEVICES = ["desktop", "mobile", "tablet"]
DEVICE_PROBS = [0.5, 0.4, 0.1]
SOURCES = ["email", "search", "social", "display"]
SIGNUP_START = pd.Timestamp("2025-01-01")
SIGNUP_DAYS = 365
CAMPAIGN_FIRST_START = pd.Timestamp("2025-02-01")
CAMPAIGN_GAP_DAYS = 60
CAMPAIGN_LENGTH_DAYS = 45
CAMPAIGN_ZERO_STREAM = 9
EVENT_STREAM = 3


def make_customers(seed: int = SEED, n: int = N_CUSTOMERS) -> pd.DataFrame:
    """Return n customers with a fixed seed."""
    rng = np.random.default_rng(seed)
    region = rng.choice(REGIONS, size=n)
    device_type = rng.choice(DEVICES, size=n, p=DEVICE_PROBS)
    traffic_source = rng.choice(SOURCES, size=n)
    signup_offset = rng.integers(0, SIGNUP_DAYS, size=n)
    return pd.DataFrame(
        {
            "customer_id": np.arange(1, n + 1),
            "region": region,
            "device_type": device_type,
            "traffic_source": traffic_source,
            "signup_date": SIGNUP_START + pd.to_timedelta(signup_offset, unit="D"),
        }
    )


def make_campaigns(n: int = N_CAMPAIGNS) -> pd.DataFrame:
    """Return n campaigns on a fixed schedule."""
    ids = np.arange(1, n + 1)
    starts = CAMPAIGN_FIRST_START + pd.to_timedelta(
        CAMPAIGN_GAP_DAYS * (ids - 1), unit="D"
    )
    ends = starts + pd.to_timedelta(CAMPAIGN_LENGTH_DAYS, unit="D")
    return pd.DataFrame({"campaign_id": ids, "start_date": starts, "end_date": ends})


def make_assignments(
    customers: pd.DataFrame, campaigns: pd.DataFrame, seed: int = SEED
) -> pd.DataFrame:
    """Assign customers who signed up inside a campaign window."""
    starts = campaigns["start_date"].to_numpy()
    ends = campaigns["end_date"].to_numpy()
    signup = customers["signup_date"].to_numpy()

    last_started = np.searchsorted(starts, signup, side="right") - 1
    inside = (last_started >= 0) & (signup <= ends[np.clip(last_started, 0, None)])

    assigned_date = signup[inside]
    window_end = assigned_date + np.timedelta64(CONVERSION_WINDOW_DAYS, "D")
    complete = window_end <= np.datetime64(DATA_END_DATE)

    rng = np.random.default_rng([seed, 2])
    is_treatment = rng.random(inside.sum()) < INTENDED_TREATMENT_SHARE

    assignments = pd.DataFrame(
        {
            "customer_id": customers["customer_id"].to_numpy()[inside],
            "campaign_id": campaigns["campaign_id"].to_numpy()[last_started[inside]],
            "group": np.where(is_treatment, "treatment", "control"),
            "assigned_date": assigned_date,
        }
    )
    return assignments.loc[complete].reset_index(drop=True)  # type: ignore[call-overload]


def make_events(assignments: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Create one row per event for each assigned customer."""
    rng = np.random.default_rng([seed, EVENT_STREAM])
    counts = rng.poisson(EVENTS_MEAN_PER_CUSTOMER, size=len(assignments))
    expanded = assignments.loc[
        np.repeat(assignments.index.to_numpy(), counts)
    ].reset_index(drop=True)

    n = len(expanded)
    is_treatment = (expanded["group"] == "treatment").to_numpy()
    click_share = np.where(is_treatment, CLICK_SHARE_TREATMENT, CLICK_SHARE_CONTROL)
    is_click = rng.random(n) < click_share
    offset_days = rng.random(n) * CONVERSION_WINDOW_DAYS

    return pd.DataFrame(
        {
            "event_id": np.arange(1, n + 1),
            "customer_id": expanded["customer_id"],
            "campaign_id": expanded["campaign_id"],
            "event_ts": (
                expanded["assigned_date"] + pd.to_timedelta(offset_days, unit="D")
            ).dt.floor("s"),
            "event_type": np.where(is_click, "click", "view"),
        }
    )


PRODUCT_CATEGORIES = ["apparel", "electronics", "home", "books"]
PRODUCT_PRICE_LOW = 5.0
PRODUCT_PRICE_HIGH = 100.0
PRODUCT_STREAM = 4
TRANSACTION_STREAM = 5


def make_products(n: int = N_PRODUCTS, seed: int = SEED) -> pd.DataFrame:
    """Return n products with a category and a list price."""
    rng = np.random.default_rng([seed, PRODUCT_STREAM])
    prices = rng.uniform(PRODUCT_PRICE_LOW, PRODUCT_PRICE_HIGH, size=n).round(2)
    return pd.DataFrame(
        {
            "product_id": np.arange(1, n + 1),
            "category": rng.choice(PRODUCT_CATEGORIES, size=n),
            "price": prices,
        }
    )


def make_transactions(
    assignments: pd.DataFrame, products: pd.DataFrame, seed: int = SEED
) -> pd.DataFrame:
    """Create one purchase for each customer who converts."""
    rng = np.random.default_rng([seed, TRANSACTION_STREAM])
    is_treatment = (assignments["group"] == "treatment").to_numpy()
    conversion_rate = np.where(is_treatment, CONVERSION_TREATMENT, CONVERSION_CONTROL)
    converted = rng.random(len(assignments)) < conversion_rate
    buyers = assignments.loc[converted].reset_index(drop=True)
    k = len(buyers)

    buyer_is_treatment = (buyers["group"] == "treatment").to_numpy()
    means = np.where(buyer_is_treatment, REVENUE_MEAN_TREATMENT, REVENUE_MEAN_CONTROL)
    amounts = rng.gamma(REVENUE_SHAPE, means / REVENUE_SHAPE)
    product_index = rng.integers(0, len(products), size=k)
    offset_days = rng.random(k) * CONVERSION_WINDOW_DAYS
    purchase_ts = buyers["assigned_date"] + pd.to_timedelta(offset_days, unit="D")

    return pd.DataFrame(
        {
            "transaction_id": np.arange(1, k + 1),
            "customer_id": buyers["customer_id"],
            "product_id": products["product_id"].to_numpy()[product_index],
            "purchase_ts": purchase_ts.dt.floor("s"),
            "amount": np.round(amounts, 2),
        }
    )


if __name__ == "__main__":
    customers = make_customers()
    campaigns = make_campaigns()
    assignments = make_assignments(customers, campaigns)
    events = make_events(assignments)
    products = make_products()
    transactions = make_transactions(assignments, products)
    print(customers.head())
    print(campaigns.head())
    print(assignments.head())
    print(events.head())
    print(products.head())
    print(transactions.head())
