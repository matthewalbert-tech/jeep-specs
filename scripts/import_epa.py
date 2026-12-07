#!/usr/bin/env python3
"""Pull Jeep rows from the EPA fuel economy dataset into data/vehicles.csv.

Source: https://www.fueleconomy.gov/feg/download.shtml (US government data, public domain).

Re-running is safe:
  * rows that came from EPA are refreshed from EPA;
  * hand-added fields on EPA rows (horsepower, torque_lbft, power_source_url, notes) are kept;
  * rows from any other source (contributor rows) are kept as they are.

Usage:
  python3 scripts/import_epa.py                 # download the latest EPA file
  python3 scripts/import_epa.py --csv FILE      # use a vehicles.csv you already have
"""
import argparse
import csv
import datetime
import io
import pathlib
import sys
import tempfile
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "vehicles.csv"
EPA_ZIP_URL = "https://www.fueleconomy.gov/feg/epadata/vehicles.csv.zip"
EPA_SOURCE = "EPA fueleconomy.gov"

COLUMNS = [
    "id", "year", "model", "epa_model_name", "body_class",
    "engine_liters", "cylinders", "aspiration", "fuel_type", "powertrain",
    "transmission", "drive",
    "mpg_city", "mpg_highway", "mpg_combined", "mpg_unit", "electric_range_miles",
    "horsepower", "torque_lbft", "power_source_url",
    "source", "source_url", "source_retrieved", "notes",
]
KEEP_ON_REFRESH = ["horsepower", "torque_lbft", "power_source_url", "notes"]

DRIVE = {
    "4-Wheel or All-Wheel Drive": "4WD_or_AWD",
    "4-Wheel Drive": "4WD",
    "Part-time 4-Wheel Drive": "4WD_part_time",
    "All-Wheel Drive": "AWD",
    "Rear-Wheel Drive": "RWD",
    "Front-Wheel Drive": "FWD",
    "2-Wheel Drive": "2WD",
}
POWERTRAIN = {
    "": None,  # decided from fuel type below
    "Diesel": "diesel",
    "FFV": "flex_fuel",
    "Hybrid": "hybrid",
    "Plug-in Hybrid": "plug_in_hybrid",
    "EV": "electric",
}


def fetch_epa_csv() -> str:
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="epa-"))
    zpath = tmp / "vehicles.csv.zip"
    print(f"downloading {EPA_ZIP_URL}", file=sys.stderr)
    urllib.request.urlretrieve(EPA_ZIP_URL, zpath)
    with zipfile.ZipFile(zpath) as z:
        return z.read("vehicles.csv").decode("utf-8", errors="replace")


def num(value):
    """EPA numbers as clean strings; '' for missing or zero."""
    value = (value or "").strip()
    if value in ("", "0", "0.0"):
        return ""
    try:
        f = float(value)
    except ValueError:
        return ""
    return str(int(f)) if f.is_integer() else str(f)


def convert(r: dict, today: str) -> dict:
    atv = r["atvType"].strip()
    if atv not in POWERTRAIN:
        raise SystemExit(f"EPA id {r['id']}: unknown atvType {atv!r}; add it to POWERTRAIN")
    powertrain = POWERTRAIN[atv] or ("diesel" if "Diesel" in r["fuelType"] else "gas")
    drive = r["drive"].strip()
    if drive not in DRIVE:
        raise SystemExit(f"EPA id {r['id']}: unknown drive {drive!r}; add it to DRIVE")
    if powertrain == "electric":
        aspiration = ""
    elif r["tCharger"].strip():
        aspiration = "turbo"
    elif r["sCharger"].strip():
        aspiration = "supercharged"
    else:
        aspiration = "natural"
    ev_range = num(r["range"]) or num(r["rangeA"])
    return {
        "id": f"epa-{r['id'].strip()}",
        "year": r["year"].strip(),
        "model": (r["baseModel"] or r["model"]).strip(),
        "epa_model_name": r["model"].strip(),
        "body_class": r["VClass"].strip(),
        "engine_liters": "" if powertrain == "electric" else num(r["displ"]),
        "cylinders": "" if powertrain == "electric" else num(r["cylinders"]),
        "aspiration": aspiration,
        "fuel_type": r["fuelType"].strip(),
        "powertrain": powertrain,
        "transmission": r["trany"].strip(),
        "drive": DRIVE[drive],
        "mpg_city": num(r["city08"]),
        "mpg_highway": num(r["highway08"]),
        "mpg_combined": num(r["comb08"]),
        "mpg_unit": "mpge" if powertrain == "electric" else "mpg",
        "electric_range_miles": ev_range if powertrain in ("electric", "plug_in_hybrid") else "",
        "horsepower": "",
        "torque_lbft": "",
        "power_source_url": "",
        "source": EPA_SOURCE,
        "source_url": f"https://www.fueleconomy.gov/feg/noframes/{r['id'].strip()}.shtml",
        "source_retrieved": today,
        "notes": "",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", help="path to an EPA vehicles.csv you already downloaded")
    args = ap.parse_args()

    text = pathlib.Path(args.csv).read_text(encoding="utf-8", errors="replace") if args.csv else fetch_epa_csv()
    today = datetime.date.today().isoformat()
    epa_rows = [convert(r, today) for r in csv.DictReader(io.StringIO(text))
                if r["make"].strip().lower() == "jeep"]
    if not epa_rows:
        raise SystemExit("no Jeep rows found; the EPA file format may have changed")

    existing = {}
    if OUT.exists():
        with OUT.open(newline="", encoding="utf-8") as f:
            existing = {row["id"]: row for row in csv.DictReader(f)}

    for row in epa_rows:
        old = existing.get(row["id"])
        if old:
            for k in KEEP_ON_REFRESH:
                row[k] = old.get(k, "")
    epa_ids = {row["id"] for row in epa_rows}
    contributed = [row for row in existing.values()
                   if row.get("source") != EPA_SOURCE and row["id"] not in epa_ids]

    rows = sorted(epa_rows + contributed, key=lambda x: (int(x["year"]), x["model"], x["id"]))
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    years = [int(r["year"]) for r in rows]
    print(f"wrote {len(rows)} rows ({len(epa_rows)} EPA, {len(contributed)} contributed), "
          f"years {min(years)}-{max(years)} -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
