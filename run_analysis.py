"""Run every query in analysis.sql and print the results.

Run:  python run_analysis.py   (after build_database.py)
"""
import sqlite3
from pathlib import Path

ROOT = Path(__file__).parent


def main():
    con = sqlite3.connect(ROOT / "retail_collapses.db")
    statement = ""
    for line in (ROOT / "analysis.sql").read_text(encoding="utf-8").splitlines():
        if line.startswith("-- Q"):
            print(f"\n{line[3:]}")
        statement += line + "\n"
        if sqlite3.complete_statement(statement):
            cursor = con.execute(statement)
            table = [[col[0] for col in cursor.description]]
            table += [["" if v is None else str(v) for v in row] for row in cursor]
            widths = [max(len(row[i]) for row in table) for i in range(len(table[0]))]
            for row in table:
                print("  " + "  ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip())
            statement = ""
    con.close()


if __name__ == "__main__":
    main()
