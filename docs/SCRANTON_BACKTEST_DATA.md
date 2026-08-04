# Scranton 2020–2024 Backtest Dataset

The checked-in dataset is
`server/data/scranton_2020_2024.json`. It can be imported through the admin
REST API or with:

```bash
server/venv/bin/python scripts/import_scranton_backtest.py
```

The importer uses the same validation function as
`POST /api/backtests/windows`, creates the database tables when needed, and is
idempotent: running it again reports the existing row instead of creating a
duplicate.

## What the backtest measures

Only these two metrics are scored:

1. Scranton population
2. Scranton General Fund actual revenue

They have a comparable published value for the 2019 starting point and every
year from 2020 through 2024. The backtest reports:

- direction accuracy;
- mean absolute percentage error (MAPE);
- five-year model coverage.

Debt, fixed costs, maintenance backlog, interest rate, service scores, the
six-department allocations, economic-condition labels, and event mappings are
transparent model inputs or proxies. They are not described as audited
Scranton measurements.

## Published values used

Dollar values below are nominal millions of dollars.

| Year | Population | General Fund revenue | General Fund expenditures | Ending fund balance |
|---:|---:|---:|---:|---:|
| 2019 starting point | 76,340 estimate base | 86.829756 | 87.212379 | 11.565409 |
| 2020 | 76,180 | 84.343089 | 88.593077 | 13.895674 |
| 2021 | 76,181 | 96.678846 | 94.173842 | 22.120220 |
| 2022 | 75,895 | 101.432341 | 98.194613 | 25.638648 |
| 2023 | 75,940 | 107.915600 | 104.008991 | 40.277813 |
| 2024 | 75,905 | 109.942255 | 117.569009 | 27.191631 |

Only population and revenue enter the accuracy calculation. Expenditures and
fund balance are kept in the source file as reference-only provenance.

## Primary sources

- [City of Scranton audits archive](https://scrantonpa.gov/download-category/audits/)
- [2019 Financial Statements](https://scrantonpa.gov/download/2019-financial-statements/),
  PDF page 79
- [2020 Financial Statements](https://scrantonpa.gov/wp-content/uploads/2025/11/2020financial-statements.pdf),
  PDF page 77
- [2021 Financial Statements](https://scrantonpa.gov/wp-content/uploads/2025/11/2021Financial-Statement.pdf),
  PDF page 78
- [2022 Financial Statements](https://scrantonpa.gov/wp-content/uploads/2023/12/Final-Report-and-Financial-Statements-2022.pdf),
  PDF page 82
- [2023 Financial Statements](https://www.scrantonpa.gov/docs/auditreport/2023%20Financial%20Statement.pdf),
  PDF page 80
- [2024 Financial Statements](https://scrantonpa.gov/wp-content/uploads/2025/10/Final-Financial-Statements-2.pdf),
  PDF page 83
- [U.S. Census Bureau 2020–2024 Pennsylvania subcounty estimates](https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024_42.csv)

## Reproducible verification

`test_verified_scranton_window_imports_runs_and_scores_only_published_metrics`
loads this exact file into a clean in-memory database, runs the complete
backtest through the REST API, and asserts that:

- the window stores five historical inputs and five actual outcomes;
- the validation metrics are exactly population and revenue;
- the run persists all five years;
- coverage is 100%;
- one `backtest_results` row is saved.
