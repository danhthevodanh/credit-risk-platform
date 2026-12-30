# Credit Risk & IFRS 9 Analytics Platform

A portfolio project that combines finance, credit-risk analytics, SQL and Python.

## Business problem

A consumer lender needs to monitor portfolio quality, estimate borrower probability of default (PD), calculate expected loss, identify deteriorating loans, and produce management-ready risk metrics.

## V1 architecture

Synthetic banking data -> checks in the generator -> CSV -> PostgreSQL (with table constraints) -> SQL analytics -> feature table -> logistic regression PD -> ECL / IFRS 9 outputs.

## Core concepts demonstrated

- Delinquency and Days Past Due (DPD)
- Default flag simulated by the generator; 90+ DPD is used only for IFRS 9 stage 3
- PD: Probability of Default
- LGD: Loss Given Default
- EAD: Exposure at Default
- Expected Loss = PD x LGD x EAD
- Simplified IFRS 9 staging
- Portfolio segmentation and vintage analysis
- Model discrimination and calibration
- Explicit observation/target windows to avoid target leakage

## Quick start

Prerequisites: Docker, Python 3.11+, and optionally `uv`.

```bash
docker compose up -d
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m src.generator.generate_data
python -m src.ingestion.load_data
python -m src.features.build_features
python -m src.models.train_pd
python -m src.risk.calculate_ecl
```

The code connects to the database in `compose.yaml`. To use another one, set the `DATABASE_URL` environment variable. The code does not read a `.env` file.

Run SQL directly:

```bash
docker exec -i credit_risk_postgres psql -U risk -d credit_risk < sql/analytics/portfolio_analysis.sql
```

Run tests:

```bash
pytest -q
```

GitHub Actions runs the tests, the full pipeline and the SQL reports against PostgreSQL on every push.

## Result

20,000 synthetic loans, 10.7% with a default. Test set: 25% of the loans.

| Measure | Value |
|---|---|
| ROC-AUC | 0.80 |
| Precision / recall at a PD cut-off of 0.10 | 0.25 / 0.71 |
| Brier score | 0.077 |

On all loans, the average predicted PD is 10.6% and the default rate is 10.7%. Expected loss is about 42 million on an exposure of 544 million. Stage 1 has 65% of loans, stage 2 has 28% and stage 3 has 7%.

## Why the model has no class weights

The first version used `class_weight="balanced"`. It ranked loans equally well (ROC-AUC 0.80), but the average predicted PD was 38%. Expected loss multiplies by the PD, so it came out at 108 million instead of 42 million. Class weights help when only the ranking matters, not when the probability itself is used.

The cut-off is 0.10 because this is also the PD that moves a loan to stage 2. It was not tuned on the test set. `train_pd` stops with an error if the average PD is more than 1 percentage point from the default rate.

## Known limits

- **Three of four flagged loans do not default.** Precision is 0.25 at this cut-off. A higher cut-off gives fewer false alarms but misses more defaults.
- **Stage 3 loans keep the PD of the model.** These loans are already 90+ days past due, so a real calculation would use a PD near 100%, and their expected loss would be higher.
- **The default flag is not derived from 90+ DPD.** The generator draws it at random from a risk formula. About 66% of the flagged loans reach 90 DPD by the last payment date.
- **About a quarter of the payment rows are dated before the loan started.** The generator gives every loan the same 12 payment months.
- **`outstanding_balance` is dated after the observation window.** The payment features stop at 2026-02-28, but this balance is from 2026-09-01. Real data would need the balance on the observation date.

## Important modelling note

The dataset is synthetic and the IFRS 9 logic is deliberately simplified for learning. Do not present the rules as regulatory production logic. The README and interview explanation should distinguish project assumptions from actual bank policy, accounting policy, and regulatory requirements.

## V2 / V3 extensions

After V1 works, add dbt models, Airflow orchestration, Power BI, model monitoring, Dockerized application components, and cloud deployment.

`docs/LANGGRAPH_EXTENSION.md` describes an optional investigation agent to add only after the analytical system is trustworthy.
