"""Build retail_collapses.db from the two CSV files.

Run:  python build_database.py
Needs only Python's standard library.
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).parent
DB = ROOT / "retail_collapses.db"


def read_csv(name):
    """Read a CSV file and turn empty cells into None, so they load as NULL."""
    with open(ROOT / "data" / name, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if None in row:
                raise ValueError(f"{name}: too many columns in {row}")
            yield {key: (value or None) for key, value in row.items()}


def main():
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))

    with con:
        con.executemany(
            "INSERT INTO companies VALUES (:company_id, :name, :collapsed_month)",
            read_csv("companies.csv"),
        )
        for row in read_csv("claims.csv"):
            claim_id = con.execute(
                """INSERT INTO claims (company_id, creditor_class, creditor_name,
                       linked_to_owner, owed_m, recovered_m, recovery_low_pct,
                       recovery_high_pct, basis, as_of_year, notes)
                   VALUES (:company_id, :creditor_class, :creditor_name,
                       :linked_to_owner, :owed_m, :recovered_m, :recovery_low_pct,
                       :recovery_high_pct, :basis, :as_of_year, :notes)""",
                row,
            ).lastrowid
            for url in (row["source_urls"] or "").split():
                con.execute("INSERT OR IGNORE INTO sources (url) VALUES (?)", (url,))
                con.execute(
                    """INSERT INTO claim_sources
                       SELECT ?, source_id FROM sources WHERE url = ?""",
                    (claim_id, url),
                )

    for table in ("companies", "claims", "sources", "claim_sources"):
        count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"{table:14} {count} rows")
    con.close()


if __name__ == "__main__":
    main()
