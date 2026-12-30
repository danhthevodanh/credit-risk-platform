from __future__ import annotations

from pathlib import Path
import joblib
import pandas as pd
from sqlalchemy import text
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, precision_score, recall_score, brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from src.common import MODEL_DIR, engine

NUMERIC = [
    "annual_income", "credit_score", "loan_amount", "interest_rate", "term_months",
    "outstanding_balance", "loan_to_income", "max_dpd_obs_6m", "avg_payment_ratio_obs_6m",
    "missed_payments_obs_6m", "payments_30plus_dpd_obs_6m",
]
CATEGORICAL = ["loan_type", "region"]
# Same PD that moves a loan to stage 2 in src/risk/ifrs9.py. Not tuned on the test set.
CUTOFF = 0.10


def main() -> None:
    eng = engine()
    df = pd.read_sql(text("SELECT * FROM analytics.loan_features"), eng)
    X = df[NUMERIC + CATEGORICAL]
    y = df["default_flag"].astype(int)
    loan_ids = df["loan_id"]

    X_train, X_test, y_train, y_test, _, loan_test = train_test_split(
        X, y, loan_ids, test_size=0.25, random_state=42, stratify=y
    )

    prep = ColumnTransformer(
        [
            ("num", StandardScaler(), NUMERIC),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ]
    )
    model = Pipeline([
        ("prep", prep),
        ("model", LogisticRegression(max_iter=2_000)),
    ])
    model.fit(X_train, y_train)
    prob = model.predict_proba(X_test)[:, 1]
    pred = (prob >= CUTOFF).astype(int)

    print(f"ROC-AUC:   {roc_auc_score(y_test, prob):.3f}")
    print(f"Brier:     {brier_score_loss(y_test, prob):.3f}")
    print(f"Precision: {precision_score(y_test, pred, zero_division=0):.3f}")
    print(f"Recall:    {recall_score(y_test, pred, zero_division=0):.3f}")

    frac_pos, mean_pred = calibration_curve(y_test, prob, n_bins=10, strategy="quantile")
    print("Calibration bins (mean predicted -> observed):")
    for p, o in zip(mean_pred, frac_pos):
        print(f"  {p:.3f} -> {o:.3f}")

    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_DIR / "pd_logistic.joblib")

    all_prob = model.predict_proba(X)[:, 1]
    # Expected loss multiplies by PD, so the average PD must match the default rate.
    print(f"Mean PD:   {all_prob.mean():.3f} (default rate {y.mean():.3f})")
    if abs(all_prob.mean() - y.mean()) > 0.01:
        raise ValueError("PD values do not match the default rate")

    scores = pd.DataFrame({"loan_id": df["loan_id"], "pd": all_prob, "model_version": "pd_logistic_v2"})
    scores.to_sql("pd_scores", eng, schema="risk", if_exists="replace", index=False)
    print(f"saved model and risk.pd_scores ({len(scores):,} rows)")


if __name__ == "__main__":
    main()
