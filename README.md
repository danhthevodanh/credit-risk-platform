# Credit Risk & IFRS 9 Analytics Platform

A portfolio project that combines finance, credit-risk analytics, SQL, Python, and production-style data engineering.

## Business problem

A consumer lender needs to monitor portfolio quality, estimate borrower probability of default (PD), calculate expected loss, identify deteriorating loans, and produce management-ready risk metrics.

## V1 architecture

Synthetic banking data -> CSV -> Python validation/loading -> PostgreSQL -> SQL analytics -> feature table -> logistic regression PD -> ECL / IFRS 9 outputs.

## Core concepts demonstrated

- Delinquency and Days Past Due (DPD)
- Default definition for the project: 90+ DPD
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
cp .env.example .env
docker compose up -d
python -m venv .venv
source .venv/bin/activate
pip install -e .
python -m src.generator.generate_data
python -m src.ingestion.load_data
python -m src.features.build_features
python -m src.models.train_pd
python -m src.risk.calculate_ecl
```

Run SQL directly:

```bash
docker exec -i credit_risk_postgres psql -U risk -d credit_risk < sql/analytics/portfolio_analysis.sql
```

Run tests:

```bash
pytest -q
```

## Important modelling note

The dataset is synthetic and the IFRS 9 logic is deliberately simplified for learning. Do not present the rules as regulatory production logic. The README and interview explanation should distinguish project assumptions from actual bank policy, accounting policy, and regulatory requirements.

## V2 / V3 extensions

After V1 works, add dbt models, Airflow orchestration, Power BI, model monitoring, Dockerized application components, CI, and cloud deployment.

`docs/LANGGRAPH_EXTENSION.md` describes an optional investigation agent to add only after the analytical system is trustworthy.
