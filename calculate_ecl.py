from __future__ import annotations

import pandas as pd
from sqlalchemy import text
from src.common import engine
from src.risk.ifrs9 import determine_stage, lgd_for_product


def risk_band(pd_value: float) -> str:
    if pd_value < 0.01: return "AAA"
    if pd_value < 0.03: return "AA"
    if pd_value < 0.05: return "A"
    if pd_value < 0.10: return "BBB"
    if pd_value < 0.20: return "BB"
    if pd_value < 0.40: return "B"
    return "CCC"


def main() -> None:
    eng = engine()
    query = text("""
        SELECT f.loan_id, f.loan_type, f.outstanding_balance, f.current_dpd,
               s.pd, s.model_version
        FROM analytics.loan_features f
        JOIN risk.pd_scores s USING (loan_id)
    """)
    df = pd.read_sql(query, eng)
    df["lgd"] = df["loan_type"].map(lgd_for_product)
    df["ead"] = df["outstanding_balance"]
    df["expected_loss"] = df["pd"] * df["lgd"] * df["ead"]
    df["ifrs9_stage"] = [determine_stage(d, p) for d, p in zip(df["current_dpd"], df["pd"])]
    df["risk_band"] = df["pd"].map(risk_band)
    df["scored_at"] = pd.Timestamp.utcnow()

    out = df[["loan_id", "pd", "lgd", "ead", "expected_loss", "ifrs9_stage", "risk_band", "model_version", "scored_at"]]
    out.to_sql("loan_risk_scores", eng, schema="risk", if_exists="replace", index=False)
    print(out.groupby("ifrs9_stage").agg(loans=("loan_id", "count"), ecl=("expected_loss", "sum")))


if __name__ == "__main__":
    main()
