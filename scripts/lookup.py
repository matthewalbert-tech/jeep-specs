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
import re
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


def has_words(text, words):
    """True when `words` appears in `text` as whole words: "x" is not found in "Sahara 4xe"."""
    return re.search(r"(^|[^a-z0-9])" + re.escape(words.lower()) + r"($|[^a-z0-9])", text.lower()) is not None


def match(rows, year, model, trim):
    """Rows for this year + model that could apply to a vehicle with this trim text.

    Blank-trim rows apply to the whole model (every row, when the sheet has none). A trim the sheet names (e.g. Rubicon) gets its own rows instead of
    the blank ones, but only when those rows cover the trim fully: when every named row carries a condition that
    may not hold (one transmission only, a package such as Max Tow), the blank rows stay in too. Returning an
    extra ratio is safe (the shopper is sent to the axle tag); dropping the right one is not.
    """
    t = (trim or "").lower()
    rows = [r for r in rows if r["year"] == year and r["model"].lower() == model.lower()]
    if not t.strip():
        return rows  # no trim known: every ratio the year + model was offered with
    blank = [r for r in rows if not r["trim"]]
    named = [r for r in rows if r["trim"] and has_words(t, r["trim"])]
    if not named:
        # a trim the sheet does not name: the model-wide rows, or every row when the sheet only lists ratios by
        # trim (2002-2006 TJ)
        return blank or rows
    conds = {(r["condition"] or "").lower() for r in named}
    full = "" in conds or {"automatic transmission", "manual transmission"} <= conds
    return named if full else named + blank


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
