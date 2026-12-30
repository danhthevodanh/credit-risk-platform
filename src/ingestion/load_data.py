from __future__ import annotations

from pathlib import Path
import pandas as pd
from sqlalchemy import text
from src.common import PROJECT_ROOT, RAW_DIR, engine

SCHEMA_FILE = PROJECT_ROOT / "sql" / "schema" / "001_create_schema.sql"

# PostgreSQL rejects text in DATE and TIMESTAMP columns, so parse them on read.
DATE_COLUMNS = {
    "customers": ["birth_date", "created_at"],
    "loans": ["origination_date"],
    "payments": ["payment_date"],
    "defaults": ["default_date"],
}


def apply_schema(conn) -> None:
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    for statement in [s.strip() for s in sql.split(";") if s.strip()]:
        conn.execute(text(statement))


def main() -> None:
    eng = engine()
    with eng.begin() as conn:
        apply_schema(conn)
        for table in ["payments", "defaults", "loans", "customers"]:
            conn.execute(text(f"TRUNCATE TABLE raw.{table} RESTART IDENTITY CASCADE"))

    order = ["customers", "loans", "payments", "defaults"]
    for table in order:
        path = RAW_DIR / f"{table}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing {path}. Run the generator first.")
        df = pd.read_csv(path, parse_dates=DATE_COLUMNS[table])
        if "default_flag" in df.columns:
            df["default_flag"] = df["default_flag"].astype(str).str.lower().map({"true": True, "false": False})
        df.to_sql(table, eng, schema="raw", if_exists="append", index=False, method="multi", chunksize=5_000)
        print(f"loaded raw.{table}: {len(df):,} rows")


if __name__ == "__main__":
    main()
