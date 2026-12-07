#!/usr/bin/env python3
"""Check every CSV in data/ against its schema in schema/. Exits 1 on any problem.

Checks: required fields, types, ranges, allowed values, patterns, unique ids,
unknown columns, and that hand-added numbers carry their own source URL.
No third-party packages needed.

Usage: python3 scripts/validate.py [data/vehicles.csv ...]
"""
import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def check_value(col, raw, spec):
    """Return an error string, or None if the value is fine. Empty = unknown = fine."""
    if raw == "":
        return None
    t = spec.get("type", "string")
    value = raw
    if t in ("integer", "number"):
        try:
            value = float(raw)
        except ValueError:
            return f"{col}={raw!r} is not a number"
        if t == "integer" and not value.is_integer():
            return f"{col}={raw!r} is not a whole number"
        if "minimum" in spec and value < spec["minimum"]:
            return f"{col}={raw} is below {spec['minimum']}"
        if "maximum" in spec and value > spec["maximum"]:
            return f"{col}={raw} is above {spec['maximum']}"
    if "enum" in spec:
        allowed = spec["enum"]
        v = int(value) if t == "integer" else value
        if v not in allowed:
            return f"{col}={raw!r} is not one of {allowed}"
    if "pattern" in spec and not re.search(spec["pattern"], raw):
        return f"{col}={raw!r} does not match {spec['pattern']}"
    if "minLength" in spec and len(raw) < spec["minLength"]:
        return f"{col} is too short"
    return None


def validate_file(csv_path: pathlib.Path) -> list:
    schema_path = ROOT / "schema" / f"{csv_path.stem}.schema.json"
    if not schema_path.exists():
        return [f"{csv_path.name}: no schema at {schema_path.relative_to(ROOT)}"]
    schema = json.loads(schema_path.read_text())
    props, required = schema["properties"], schema.get("required", [])
    needs_source = schema.get("x-needs-source", {})
    must_appear = schema.get("x-must-appear-in", {})
    errors, seen = [], {}

    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        unknown = [c for c in header if c not in props]
        if unknown:
            errors.append(f"{csv_path.name}: unknown columns {unknown}")
        missing_cols = [c for c in required if c not in header]
        if missing_cols:
            errors.append(f"{csv_path.name}: missing required columns {missing_cols}")
            return errors
        for line, row in enumerate(reader, start=2):
            where = f"{csv_path.name}:{line} ({row.get('id') or 'no id'})"
            if None in row:
                errors.append(f"{where}: more values than columns")
                continue
            for col in required:
                if not (row.get(col) or "").strip():
                    errors.append(f"{where}: {col} is required")
            for col, raw in row.items():
                if col in props:
                    err = check_value(col, (raw or "").strip(), props[col])
                    if err:
                        errors.append(f"{where}: {err}")
            for col, quote_col in must_appear.items():
                val = (row.get(col) or "").strip()
                if val and val not in " ".join((row.get(quote_col) or "").split()):
                    errors.append(f"{where}: {col}={val!r} does not appear in {quote_col}; the quote must back the value")
            for col, src_col in needs_source.items():
                if (row.get(col) or "").strip() and not (row.get(src_col) or "").strip():
                    errors.append(f"{where}: {col} is set but {src_col} is empty; every number needs a source")
            rid = row.get("id", "")
            if rid in seen:
                errors.append(f"{where}: duplicate id, first seen on line {seen[rid]}")
            seen[rid] = line
    if not seen:
        errors.append(f"{csv_path.name}: no rows")
    return errors


def main():
    paths = [pathlib.Path(p) for p in sys.argv[1:]] or sorted((ROOT / "data").glob("*.csv"))
    if not paths:
        print("no CSV files found in data/")
        return 1
    all_errors = []
    for p in paths:
        errs = validate_file(p)
        all_errors += errs
        print(f"{p.name}: {'OK' if not errs else f'{len(errs)} problem(s)'}")
    for e in all_errors[:200]:
        print("  " + e)
    if len(all_errors) > 200:
        print(f"  ... and {len(all_errors) - 200} more")
    return 1 if all_errors else 0


if __name__ == "__main__":
    sys.exit(main())
