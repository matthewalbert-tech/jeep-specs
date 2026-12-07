#!/usr/bin/env python3
"""Which axle (gear) ratios could this Jeep have left the factory with?

Give a VIN (decoded with NHTSA's free vPIC service) or a year + model (+ trim).
Prints the matching rows of dist/jeep-specs.json as JSON, so an app can call it
or copy its matching logic.

Usage:
  python3 scripts/lookup.py --vin <17-character VIN>
  python3 scripts/lookup.py --year 2015 --model Wrangler --trim Rubicon
"""
import argparse
import json
import pathlib
import sys
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
VPIC = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{}?format=json"


def decode_vin(vin):
    with urllib.request.urlopen(VPIC.format(urllib.parse.quote(vin))) as r:
        v = json.load(r)["Results"][0]
    model = v.get("Model") or ""
    if "4xe" in (v.get("Trim") or "") or v.get("ElectrificationLevel", "").startswith("PHEV"):
        model = "Wrangler 4xe" if model.startswith("Wrangler") else model
    elif model.startswith("Wrangler") and model != "Wrangler JK":
        model = "Wrangler"  # vPIC sometimes says "Wrangler Unlimited"; the table files those under Wrangler
    trim = " ".join(x for x in (v.get("Trim"), v.get("Series")) if x)
    return int(v["ModelYear"]), model, trim, v


def match(rows, year, model, trim):
    """Rows for this year + model whose trim is blank (applies to all) or named in the trim text."""
    t = (trim or "").lower()
    out = []
    for r in rows:
        if r["year"] != year or r["model"].lower() != model.lower():
            continue
        if r["trim"] and t and r["trim"].lower() not in t:
            continue
        out.append(r)
    named = [r for r in out if r["trim"]]
    # a trim the sheet names (e.g. Rubicon) gets its own ratios, not the base ones
    return named if named and t else out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vin")
    ap.add_argument("--year", type=int)
    ap.add_argument("--model")
    ap.add_argument("--trim", default="")
    a = ap.parse_args()
    if a.vin:
        year, model, trim, _ = decode_vin(a.vin)
    elif a.year and a.model:
        year, model, trim = a.year, a.model, a.trim
    else:
        ap.error("give --vin, or --year and --model")
    rows = json.load(open(ROOT / "dist" / "jeep-specs.json", encoding="utf-8"))["gear_ratios"]
    hits = match(rows, year, model, trim)
    print(json.dumps({"year": year, "model": model, "trim": trim,
                      "ratios": sorted({r["axle_ratio"] for r in hits}),
                      "rows": hits}, indent=2, ensure_ascii=False))
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
