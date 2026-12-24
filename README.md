# ab-test-data-audit

A plan to execute. Each step below has a status. Results and notes are added to the Results section as each step finishes.

## Question

Can the data from an A/B test support a causal claim? If it can, what does the treatment do, and how much uncertainty surrounds that estimate?

## Data

All data in this project is synthetic. The base tables come from a Kaggle dataset [citation pending: verify the dataset's license, and confirm that it is itself synthetic, before publishing this line]. A seeded generator injects known data-quality problems (timing errors, group-assignment issues, missing codes, messy values) and records every injected problem in `data/ground_truth.json`. Because the planted problems and effects are known, each analysis can be checked against the truth.

Nothing here is evidence about a real marketing campaign.

## Hypotheses and design (set before any estimate)

- **H0:** treatment has no effect on the primary metric. **H1:** treatment changes it.
- **Primary metric:** conversion [to confirm].
- **Tail and alpha:** two-sided, alpha = 0.05 [to confirm].
- **Sample size:** fixed in advance. Interim looks at the data do not stop the test.
- **Primary estimate:** intent-to-treat. Per-protocol is not used as the primary estimate, because it breaks the randomization.
- **Interference:** customers may influence each other. The estimate assumes no spillover. The data cannot test this, and it is listed as a limit.
- **Multiple outcomes:** if more than one outcome is reported, a Holm correction is applied and stated.

## Plan and status

Status values: Not started, In progress, Built (code runs and tests pass).

| # | Step | Status |
|---|---|---|
| 1 | Verify the source dataset, its license, and the synthetic claim | Not started |
| 2 | Generator with fixed seed, writing synthetic tables and `data/ground_truth.json` | Not started |
| 3 | SQL audit checks, one file each: timing, assignment (including sample ratio mismatch), covariate balance, codes, messiness | Not started |
| 4 | Pandas cleaning steps, using the SQL audit results | Not started |
| 5 | Recovery check: compare audit findings with the ground truth (caught, missed, false positives) | Not started |
| 6 | Minimum detectable effect at the cleaned sample size, 80% power, computed before reading the effect | Not started |
| 7 | Treatment effect on cleaned data: two-proportion z-test for conversion; Welch's t-test and bootstrap CI for revenue; regression with heteroskedasticity-robust SEs; Holm correction for multiple outcomes | Not started |
| 8 | Sensitivity: how the estimate changes when each defect class is left in or removed | Not started |
| 9 | Write-up and Limits: what the data supports, what it does not, and which problems were planted | Not started |
| 10 | Tests: generator reproducibility under the seed; each SQL check flags its planted defect type (added alongside each step) | Not started |

## Layout

```
src/ab_audit/   generator, audit, and analysis code
sql/            one file per audit check
tests/          pytest suite
notebooks/      analysis and write-up
data/           generated tables and ground_truth.json (gitignored)
data/raw/       base tables (gitignored)
```

## Setup

```
conda activate ml-model
pip install -e ".[dev]"
pytest
ruff check .
```

## Reproducing (planned; not runnable until step 2 is built)

```
python -m ab_audit.generate --seed 20261116
```

The seed is fixed, so rerunning the command with the same seed produces the same tables and manifest.

## Limits (to be completed in step 9)

- Synthetic data can show whether the method recovers planted problems and effects. It cannot show how a real campaign would behave.
- Interference between customers is not testable with this data.

## Results and notes

Added as each step finishes. For each result, record: the step, the seed, sample sizes, the split, the planted values, the command that produced it, and what it means.

*No results yet.*
