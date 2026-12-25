"""
Planted design constants for the synthetic A/B test.

Holds the seed, table sizes, planted effects, and planted defect rates.
Every generator reads its values from here, so the ground truth can be
checked against one place.

Run: python -c "from ab_audit.config import SEED; print(SEED)"

Output:
    42
"""

SEED = 42

N_CUSTOMERS = 20_000
N_CAMPAIGNS = 5

INTENDED_TREATMENT_SHARE = 0.50
SRM_TREATMENT_SHARE = 0.52

CONVERSION_CONTROL = 0.08
CONVERSION_TREATMENT = 0.10
CONVERSION_WINDOW_DAYS = 14

REVENUE_MEAN_CONTROL = 50.0
REVENUE_MEAN_TREATMENT = 55.0

DEFECT_RATES = {
    "event_before_campaign_start": 0.02,
    "customer_in_both_groups": 0.01,
    "campaign_id_zero": 0.03,
    "missing_device_type": 0.05,
    "traffic_source_casing": 0.10,
    "duplicate_event": 0.01,
}

DATA_END_DATE = "2025-11-27"

EVENTS_MEAN_PER_CUSTOMER = 2.0
CLICK_SHARE_CONTROL = 0.30
CLICK_SHARE_TREATMENT = 0.40

N_PRODUCTS = 20
REVENUE_SHAPE = 2.0
