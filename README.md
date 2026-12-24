# [IN PROGRESS]

# ab-test-data-audit

**All data in this project is synthetic.** The base tables come from a Kaggle dataset that is itself synthetic. On top of that, a seeded generator injects data-quality problems (timing errors, group-assignment issues, missing codes, messy values) that are recorded in a ground-truth manifest. Nothing here is evidence about a real marketing campaign. The project shows how to audit experiment data and how to analyze it, and whether the analysis recovers effects that were planted on purpose.

## What this project is for

To show, with SQL and Python, that I can:

1. Check whether an experiment's data can support a causal claim before analyzing it (timing, assignment, sample ratio, covariate balance, codes).
2. Judge whether the sample could have detected the expected effect, before reporting an estimate.
3. Estimate the treatment effect with uncertainty, on the cleaned data, and compare it with the planted `expected_uplift` values.
4. Document what each check found and what it could not check.

## Planned steps

1. **Generator** (`src/generate.py`): reads the base tables, injects known problems at set rates with a fixed seed, and writes the modified tables plus `data/ground_truth.json` listing every injected issue.
2. **Audit in SQL** (`sql/`): one query file per check, written to be read in order:
   - **timing**: events dated before their campaign's start date
   - **assignment**: customers in more than one group; group split; sample ratio mismatch (chi-square test of observed versus intended split)
   - **covariate balance**: standardized mean differences between groups for each covariate, computed in SQL with window functions or grouped aggregates
   - **codes**: meaning and count of `campaign_id = 0`
   - **messiness**: missing device types, inconsistent casing in traffic source, duplicate rows (deduplicated with a window function, with the count reported)
3. **Recovery check**: compare audit findings with `ground_truth.json`. Report what was caught, what was missed, and any false positives.
4. **Sample size and minimum detectable effect**: before reading the treatment effect, compute the minimum detectable effect at the cleaned sample size and the planned power (80%). This is reported as a property of the design, not as post-hoc power.
5. **Treatment effect**, on the cleaned data:
   - conversion: intent-to-treat difference in proportions with a two-proportion z-test and a confidence interval
   - revenue: intent-to-treat difference in means with Welch's t-test, plus a bootstrap confidence interval, because revenue is skewed with many zeros
   - covariate-adjusted estimate: linear regression with the treatment indicator and covariates, using heteroskedasticity-robust standard errors
   - if more than one outcome is reported, a multiple-comparison correction (Holm or Benjamini-Hochberg) is applied and stated
6. **Sensitivity**: how the estimate changes when each class of planted defect is left in or removed. This shows which defects matter for the conclusion.
7. **Write-up**: what the data supports, what it does not, and which problems were planted versus present in the source.
8. **Tests**: Pytest checks that the generator is reproducible under the seed and that the SQL checks flag each planted defect type.

## Layout (planned)

```
src/           generator and analysis code
sql/           one file per audit check
notebooks/     analysis and write-up
tests/         Pytest suite
data/          generated tables and ground_truth.json (gitignored)
```

## Status

Planning stage. No generator or queries exist yet.

## Data

- `data/raw/`: base tables (gitignored; source is a Kaggle dataset, which should be cited with its link once confirmed)
- `data/` generated tables and `ground_truth.json` (gitignored; reproduced by running the generator with the seed in the config)

## Reproducing

Planned: `python src/generate.py --seed 20261116` writes the synthetic tables and manifest. The seed is fixed so anyone rerunning gets the same data.


Suggested additions:

Hypotheses and analysis plan up front. State H0 and H1, one-sided or two-sided, and the primary metric before any estimate. This is a common interview question and a check interviewers look for.
Peeking and fixed horizon. Say the analysis uses a fixed sample size and that interim looks are not used to stop early. Interviewers often ask about this.
Interference. Customers can influence each other, so the ITT estimate assumes no spillover. List this as a limit the data can't test.
Pandas wrangling. Add it alongside SQL, for the cleaning steps.
Trade-off line. Explain why ITT is the primary estimate and why per-protocol is not used.
Verify the Kaggle claim. The README says the base tables come from a Kaggle dataset "that is itself synthetic." Check that before publishing, and cite the dataset once it is confirmed.
Limits section. Same as credit-risk: what the planted defects can and cannot show.