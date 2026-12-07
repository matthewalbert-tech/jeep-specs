#!/usr/bin/env python3
"""Turn data/*.csv into dist/jeep-specs.json and dist/jeep-specs.sqlite.

Runs validate first and refuses to build bad data.
Numbers become numbers; empty cells become null.

Usage: python3 scripts/build.py
"""
import csv
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402


def typed(rows, props):
    out = []
    for row in rows:
        clean = {}
        for col, raw in row.items():
            raw = (raw or "").strip()
            t = props.get(col, {}).get("type", "string")
            if raw == "":
                clean[col] = None
            elif t == "integer":
                clean[col] = int(float(raw))
            elif t == "number":
                clean[col] = float(raw)
            else:
                clean[col] = raw
        out.append(clean)
    return out


def main():
    if validate.main() != 0:
        print("build stopped: fix the problems above first")
        return 1
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    tables = {}
    for csv_path in sorted((ROOT / "data").glob("*.csv")):
        props = json.loads((ROOT / "schema" / f"{csv_path.stem}.schema.json").read_text())["properties"]
        with csv_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            tables[csv_path.stem] = (reader.fieldnames, props, typed(reader, props))

    (dist / "jeep-specs.json").write_text(
        json.dumps({name: rows for name, (_, _, rows) in tables.items()}, indent=1) + "\n")

    db_path = dist / "jeep-specs.sqlite"
    db_path.unlink(missing_ok=True)
    con = sqlite3.connect(db_path)
    sql_type = {"integer": "INTEGER", "number": "REAL"}
    for name, (cols, props, rows) in tables.items():
        defs = ", ".join(
            f'"{c}" {sql_type.get(props.get(c, {}).get("type"), "TEXT")}' + (" PRIMARY KEY" if c == "id" else "")
            for c in cols)
        con.execute(f'CREATE TABLE "{name}" ({defs})')
        con.executemany(
            f'INSERT INTO "{name}" VALUES ({", ".join("?" for _ in cols)})',
            [[r[c] for c in cols] for r in rows])
    con.commit()
    con.close()
    for name, (_, _, rows) in tables.items():
        print(f"built {name}: {len(rows)} rows -> dist/jeep-specs.json, dist/jeep-specs.sqlite")
    return 0


if __name__ == "__main__":
    sys.exit(main())
