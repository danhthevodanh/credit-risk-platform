# Architecture

## V1

1. Generate internally consistent synthetic borrower/loan/payment data.
2. Load raw tables into PostgreSQL.
3. Build one-row-per-loan analytical features.
4. Fit a logistic regression PD model.
5. Score all loans.
6. Apply simple LGD assumptions and EAD = outstanding balance.
7. Calculate expected loss and educational IFRS 9 staging.
8. Query outputs for portfolio reporting.

## Production gaps deliberately left for later

- Point-in-time feature snapshots and leakage controls
- Proper model governance and validation
- Macroeconomic scenarios and forward-looking ECL
- 12-month vs lifetime ECL
- SICR policy calibrated to institution-specific risk management
- Data lineage and access control
- Model monitoring, drift, calibration monitoring
- Orchestration and CI/CD
