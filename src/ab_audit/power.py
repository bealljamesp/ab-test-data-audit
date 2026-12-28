"""Minimum detectable effect for the conversion test (Step 5).

Computed from the planned control conversion (8%), the cleaned group sizes
from clean_all, alpha 0.05 two-sided, and 80% power. Computed before any
outcome is read.

Run: python -m ab_audit.power

Output:
(filled in from the run)
"""

import math

from scipy.stats import norm

from ab_audit.clean import clean_all
from ab_audit.config import CONVERSION_CONTROL, SEED
from ab_audit.generate import generate

ALPHA = 0.05
POWER = 0.80


def mde_two_proportions(
    p: float, n1: int, n2: int, alpha: float = ALPHA, power: float = POWER
) -> float:
    """Smallest difference in proportions detectable at the given alpha and power."""
    z_alpha = norm.ppf(1 - alpha / 2)
    z_beta = norm.ppf(power)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return (z_alpha + z_beta) * se


if __name__ == "__main__":
    tables, _ = generate(SEED)
    cleaned = clean_all(tables)
    counts = cleaned["assignments"]["group"].value_counts()
    mde = mde_two_proportions(
        CONVERSION_CONTROL, counts["treatment"], counts["control"]
    )
    print(f"n treatment {counts['treatment']}, n control {counts['control']}")
    print(f"MDE {mde:.4f} ({mde * 100:.2f} percentage points)")
