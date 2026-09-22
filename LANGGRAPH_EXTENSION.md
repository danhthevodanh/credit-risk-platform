# Optional LangGraph Extension

Add this only after the underlying SQL and risk calculations are trustworthy.

## Goal

A Credit Risk Investigation Assistant that answers questions such as:

- Why did ECL increase this month?
- Which portfolios drove Stage 2 migration?
- Which sectors or regions explain the increase in PD?

## Tools the agent may call

- `get_portfolio_metrics(period)`
- `get_stage_migration(period)`
- `get_pd_distribution(segment, period)`
- `get_default_rate(segment, period)`
- `get_top_risk_changes(period)`

The agent should summarize computed results, not invent risk numbers. Keep human review in the loop for any decision affecting customers.
