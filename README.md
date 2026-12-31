# ab-test-data-audit

## Setup

This project imitates an A/B test. Customers are randomly split into two groups:

- **Treatment:** customers eligible for the campaign.
- **Control:** customers who are not eligible and receive nothing.

In this data:

- **Campaign:** a marketing push (for example, an email or a banner) with a start date and an end date. A customer who signs up during a campaign window is assigned to that campaign on their signup date. Customers who sign up between windows are not in the experiment. Campaigns do not overlap, and each customer is assigned to at most one campaign. The observation period ends 14 days (one buy-window) after the last campaign ends.
- **Assignment:** the group a customer was placed in for a given campaign. Assignment is random, and the customer keeps that group for the whole campaign.
- **Event:** an interaction, such as a view or a click, that is dated and linked to a customer and a campaign.
- **Purchase (the "buy"):** a transaction by an assigned customer within 14 days after assignment. Conversion means the customer made at least one purchase in that window. Revenue is the sum of purchase amounts in the same window.
- **Products:** items that purchases refer to, each with a category and a price.

The words "campaign" and "buy" are generic. They stand for any eligible-versus-not-eligible contact and any recorded action that counts as success. The same analysis applies to, for example, a discount offer or a sign-up, as long as the outcome is recorded per customer and the groups are assigned at random.

A plan to execute. Each step below has a status. Results and notes are added to the Results section as each step finishes.

## Question

Can the data from an A/B test support a causal claim? If it can, what does the treatment do, and how much uncertainty surrounds that estimate?

## Hypotheses

- **H0 (null):** The campaign does not change whether customers buy. Any difference in purchase rates between the groups is due to chance.
- **H1 (alternative):** The campaign changes whether customers buy. This is a two-sided test, so a change in either direction counts. The planted effect is an increase, but the test does not assume a direction in advance.

## Data

All data in this project is generated from scratch by a seeded script. No external dataset is used. The generator builds six tables (customers, campaigns, assignments, events, transactions, products), injects known data-quality problems (timing errors, group-assignment issues, sample ratio mismatch, missing codes, messy values, duplicates), and records every injected problem and planted effect in `data/ground_truth.json`. Because the planted problems and effects are known, each analysis can be checked against the truth.

Nothing here is evidence about a real marketing campaign.

### Planted design (defaults; set before step 1 runs)

- Customers: 20,000. Campaigns: 5.
- Intended split: 50/50 treatment and control. Planted sample ratio mismatch: observed split 52/48.
- Conversion: control 8%, treatment 10% (planted uplift: 2 percentage points).
- Conversion window: a purchase within 14 days after assignment.
- Revenue: mean amount per purchase $50 in control, $55 in treatment (planted uplift: $5 per purchase).
- Planted defect rates: events dated before their campaign's start (2%), customers assigned to both groups (1%), `campaign_id = 0` rows (3%), missing `device_type` (5%), mixed casing in `traffic_source` (10%), duplicate event rows (1%).

## Hypotheses and design (set before any estimate)

- **H0:** treatment has no effect on the primary metric. **H1:** treatment changes it.
- **Primary metric:** conversion.
- **Tail and alpha:** two-sided, alpha = 0.05.
- **Sample size:** fixed in advance. Interim looks at the data do not stop the test.
- **Primary estimate:** intent-to-treat. Per-protocol is not used as the primary estimate, because it breaks the randomization.
- **Interference:** customers may influence each other. The estimate assumes no spillover. The data cannot test this, and it is listed as a limit.
- **Multiple outcomes:** if more than one outcome is reported, a Holm correction is applied and stated.

## Plan and status

Status values: Not started, In progress, Completed (code runs and tests pass).

| # | Step | Status |
|---|---|---|
| 1 | Generator with fixed seed: builds the six base tables, injects the planted defects, writes `data/ground_truth.json`.<br>**Secondary outcome:** click share, the share of a customer's events that are clicks, measured over the same window. The planted effect is 10 percentage points. A Holm correction applies whenever it's reported alongside conversion. | Completed |
| 2 | SQL audit checks, one file each: timing, assignment (including sample ratio mismatch), covariate balance, codes, messiness | Completed |
| 3 | Pandas cleaning steps, using the SQL audit results | Completed |
| 4 | Recovery check: compare audit findings with the ground truth (caught, missed, false positives) | Completed |
| 5 | Minimum detectable effect (MDE) at the cleaned sample size, 80% power, computed before reading the effect | Completed |
| 6 | Treatment effect on cleaned data: two-proportion z-test for conversion; Welch's t-test and bootstrap CI for revenue; regression with heteroskedasticity-robust SEs; Holm correction for multiple outcomes | Completed |
| 7 | Sensitivity: how the estimate changes when each defect class is left in or removed | Completed |
| 8 | Write-up and Limits: what the data supports, what it does not, and which problems were planted | Completed |
| 9 | Tests: generator reproducibility under the seed; each SQL check flags its planted defect; cleaning, recovery, power, effect, and sensitivity tests | Completed |

## Layout

```
src/ab_audit/   generator, audit, and analysis code
sql/            one file per audit check
tests/          pytest suite
notebooks/      analysis and write-up
data/           generated tables and ground_truth.json (gitignored)
```

## Running

```
conda activate ab-test
pip install -e ".[dev]"
pytest
ruff check .
```

## Reproducing

```
python -m ab_audit.generate --seed 42 --out data
```

The seed is fixed, so rerunning the command with the same seed produces the same files.

## Limits (to be completed in step 8)

- Synthetic data can show whether the method recovers planted problems and effects. It cannot show how a real campaign would behave.
- Interference between customers is not testable with this data.

## Results and notes

Added as each step finishes. For each result, record: the step, the seed, sample sizes, the split, the planted values, the command that produced it, and what it means.

### Step 1: Generator (seed 42)

Command: `python -m ab_audit.generate --seed 42 --out data`. A second run to a separate folder matched the first byte for byte.

- Customers: 20,000. Campaigns: 5.
- Assigned customers before defects: 12,576.
- Events before defects: 25,361. Transactions: 1,184, all from the clean assignments.
- Planted defects injected:
  - SRM: 188 control customers relabeled as treatment, giving an observed 52/48 split.
  - Customers in both groups: 126 duplicate assignment rows with the opposite label.
  - Missing device type: 1,000 customers.
  - Traffic source casing: 2,000 customers.
  - Events before campaign start: 507.
  - Campaign ID 0: 761 events.
  - Duplicate events: 254 rows.
- Tests: 9 generator tests pass (`pytest tests/test_generate.py`), including reproducibility under seed 42.


### Step 2: SQL Audit (DuckDB)

- Timing (join through campaigns): 489 of 507 planted early events found, 0 false positives. The 18 missed all have campaign_id = 0.
- Timing (join through assignments): all 507 found, 0 false positives.
- Campaign 0: 770 rows, 761 distinct events, 9 duplicate rows (planted: 761 events).
- Duplicate event rows: 25,615 total, 25,361 distinct, 254 duplicates (planted: 254).
- Missing device_type: 1,000 customers (planted: 1,000).
- Uppercase traffic_source: 2,000 rows (planted: 2,000).
- Customers in both groups: 126 (planted: 126).
- SRM, after the defect: 6,604 treatment and 6,098 control (52.0% vs 48.0%). Chi-square p ≈ 7e-6, so a real mismatch.
- SRM, before the defect: 6,352 treatment and 6,224 control (50.5%). Chi-square p ≈ 0.25, consistent with 50/50. The defect relabeled 188 customers.
- Covariate balance, excluding the 126 both-group customers: region p ≈ 0.17, device_type p ≈ 0.42, traffic_source p ≈ 0.33. All consistent with chance.


### Step 3: Cleaning (Pandas, seed 42)

Command: `python -m ab_audit.clean`. Tests: 6 pass in `tests/test_clean.py`.

- Customers: 20,000 → 20,000. Traffic source lowercased (2,000 values changed, planted: 2,000). Missing device_type labeled `unknown` (1,000 across all customers, planted: 1,000).
- Assignments: 12,702 → 12,450. Customers in both groups (126) removed, both rows each (planted: 126 customers).
- Events: 25,615 → 23,856.
  - Duplicate rows removed: 254 (planted: 254).
  - Campaign 0 events removed: 761 (planted: 761).
  - Early events removed: 489 (planted: 507; the 18 with campaign 0 were already removed in the previous step).
  - Events of removed customers: 255.
- Transactions: 1,184 → 1,177. Purchases from removed customers: 7.
- Products and campaigns: unchanged.

Decisions: both-group customers dropped, since their group is unknown. Missing device type kept as `unknown`, since device is not part of the effect estimate and the 613 assigned customers with no device are balanced across groups. Campaign 0 events dropped, since their campaign can't be identified from the event row.


### Step 4: Recovery check (seed 42)

Command: `python -m ab_audit.recover`.

- Early events: the campaign-join check caught 489 of 507 (18 missed, all with campaign_id 0). The assignment-join check caught all 507, with 0 false positives.
- Campaign_id 0: 761 of 761 caught.
- Customers in both groups: 126 of 126 caught.
- Missing device_type: 1,000 of 1,000 caught.
- Traffic source casing: 2,000 of 2,000 caught.
- Duplicate events: 254 of 254 caught.
- SRM: detected (p ≈ 7e-6). Observed treatment share 0.520 against the planted 0.52. The audit cannot name the 188 relabeled customers, so no IDs were recovered.


### Step 5: Minimum detectable effect (seed 42)

Command: `python -m ab_audit.power`. Tests: 3 pass in `tests/test_power.py`.

- Groups after cleaning: 6,478 treatment, 5,972 control (SRM still present, 52.0% treatment).
- Baseline conversion: 8% (planned control rate, not observed).
- Alpha 0.05 two-sided, 80% power.
- MDE: 0.0136, about 1.36 percentage points. The planned uplift of 2 points is above this, so the design is powered for it.


### Step 6: Treatment effect (seed 42)

Command: `python -m ab_audit.effect`. Tests: 6 pass in `tests/test_effect.py`. Intent-to-treat throughout, except click share (customers with events only).

- Conversion: treatment 10.17% (659 of 6,478), control 8.67% (518 of 5,972). Difference 1.50 points, two-proportion z-test p = 0.0043. Planted: 2 points.
- Revenue per customer: $5.63 treatment, $4.21 control. Difference $1.42, Welch p = 2.6e-05, bootstrap 95% CI (0.76, 2.09). Regression with HC3 robust SEs: $1.42 unadjusted, $1.44 adjusted for region, device type, and traffic source (p = 2e-05). Planted: about $1.50 per customer (planted $5 per purchase on the planted conversion rates).
- Clicks per assigned customer: 0.573 control, 0.775 treatment. Difference 0.20, Welch p = 7e-44.
- Click share among customers with events: 0.301 control (5,081 customers), 0.405 treatment (5,565). Difference 0.10, Welch p = 3.8e-48. Planted: 10 points. 891 control and 913 treatment customers have no events and are excluded from this measure.
- Holm correction across the four outcomes: adjusted p-values 0.0043, 5.3e-05, 2.1e-43, 1.5e-47. All remain below 0.05.
- The SRM from Step 2 still applies. These estimates use the 52/48 groups, unadjusted for the mismatch.


### Step 7: Sensitivity (seed 42)

Command: `python -m ab_audit.sensitivity`. Tests: 8 pass in `tests/test_sensitivity.py`. Estimates are treatment minus control, with 95% normal-approximation intervals. Holm is not applied.

- Baseline (all steps) matches Step 6.
- Missing device type and casing: no change to any outcome. These defects only affect the balance checks.
- Both-group customers left in: conversion −0.0002, revenue −$0.025.
- Duplicate events left in: clicks +0.003, no change to conversion or revenue.
- Campaign 0 left in: clicks +0.003, click share −0.0025.
- Early events left in: clicks +0.003, click share +0.0007.
- No cleaning at all: conversion −0.0002, revenue −$0.025, clicks +0.006, click share −0.004.
- Every interval contains the planted conversion effect (0.02) and planted click-share effect (0.10).
- The 52/48 SRM is present in every variant, since it can't be cleaned out.


## Findings

On data with planted problems and a known treatment effect, the audit and analysis recover the planted values:

- **Data audit (Step 2).** Every planted defect is found by a SQL check, except the 18 early events with campaign_id 0, which the join through campaigns misses. A join through assignments finds all 507 early events.
- **Cleaning (Step 3).** The pipeline removes the duplicate events, campaign-0 events, early events, and both-group customers. It labels missing device types and lowercases traffic sources.
- **Recovery (Step 4).** Each ID-based check recovers its planted defect, with zero false positives.
- **Power (Step 5).** With 6,478 treatment and 5,972 control customers and an 8% baseline, the test can detect a 1.36-point change in conversion at 80% power.
- **Effect (Step 6).** Conversion rises 1.50 points (10.17% vs 8.67%, p = 0.0043), against a planted 2 points. Revenue rises $1.42 per customer (95% bootstrap CI 0.76 to 2.09), against a planted $1.50 per customer.
- **Sensitivity (Step 7).** Leaving any single cleaning step out moves conversion by less than 0.0003 and revenue by less than $0.03, respectively. Click measures move more, by up to 0.003 clicks per customer and 0.0025 click share. Every interval contains the planted values.


## Limits

- **Synthetic data.** The data is generated with planted problems and effects. The audit can show whether the methods recover those planted values. It can't show how a real campaign would behave.
- **Known defects.** The planted defects are known in advance, so recovery rates overstate what an audit on real data would find.
- **Unfixable SRM.** The 52/48 split can't be cleaned out. The audit detects it, but the SQL can't identify the 188 relabeled customers. Every estimate here is unadjusted for the mismatch.
- **Interference.** Customers can influence each other. The estimates assume no spillover, and this data can't test that.
- **Click measures.** Click share is defined only for customers with events, which excludes 891 control and 913 treatment customers. That exclusion changes which customers the click-share estimate describes.
- **One seed.** The intervals reflect sampling variation under one generated dataset. They don't capture variation across seeds, which would take repeated generation runs.
- **No heterogeneity.** The analysis estimates one average effect across all campaigns. It doesn't test whether the effect differs by campaign, region, device, or source.
- **Holm scope.** The correction applies to the four primary outcomes. The sensitivity table reports estimates without it.
