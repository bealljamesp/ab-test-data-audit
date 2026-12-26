"""Create DuckDB views over the generated CSVs, and run the SQL audit checks.

Each check is one file in sql/, named after the check. load_database makes a
view for each CSV in the data folder, so the checks read the files directly
and the SQL can refer to each table by name.

Run: python -m ab_audit.audit
Output: [paste the exact output here after running it]
"""

from pathlib import Path

import duckdb
import pandas as pd

TABLE_NAMES = [
    "customers",
    "campaigns",
    "assignments",
    "events",
    "products",
    "transactions",
]
SQL_DIR = Path(__file__).resolve().parents[2] / "sql"


def load_database(data_dir: Path | str = "data") -> duckdb.DuckDBPyConnection:
    """Create an in-memory database with one view per CSV file."""
    conn = duckdb.connect()
    for name in TABLE_NAMES:
        path = (Path(data_dir) / f"{name}.csv").as_posix()
        conn.execute(f"CREATE VIEW {name} AS SELECT * FROM read_csv('{path}')")
    return conn


def run_check(conn: duckdb.DuckDBPyConnection, name: str) -> pd.DataFrame:
    """Run sql/<name>.sql and return the rows it finds."""
    query = (SQL_DIR / f"{name}.sql").read_text()
    return conn.execute(query).df()


if __name__ == "__main__":
    conn = load_database()
    print(len(run_check(conn, "timing")))
