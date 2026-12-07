# jeep-specs

An open database of specs for every Jeep model and year, with a source for every number.

**Now covered:** 169 gear-ratio rows from 39 Jeep sources (spec sheets, press releases and US sales brochures; Wrangler TJ, JK and JL, Wrangler 4xe, Gladiator; 2003–2027), plus 1,183 US-market Jeep model, engine, transmission and drive combinations, model years 1984–2027, from the EPA's public-domain fuel economy data.

## Get the data
| File | Use it for |
|---|---|
| [`data/vehicles.csv`](data/vehicles.csv) | Spreadsheets; this is the file you edit |
| [`dist/jeep-specs.json`](dist/jeep-specs.json) | Apps and scripts |
| [`dist/jeep-specs.sqlite`](dist/jeep-specs.sqlite) | SQL queries |

Example: every 2015 Wrangler.
```bash
sqlite3 dist/jeep-specs.sqlite "select epa_model_name, engine_liters, transmission, mpg_combined from vehicles where model='Wrangler' and year=2015"
```

## What each column means
| Column | Meaning |
|---|---|
| `id` | Stable row id. EPA rows are `epa-<EPA vehicle id>` |
| `year`, `model` | Model year and Jeep model family as EPA names it |
| `epa_model_name` | EPA's full name, e.g. `Wrangler Unlimited 4WD` |
| `body_class` | EPA size class, e.g. `Sport Utility Vehicle - 4WD` |
| `engine_liters`, `cylinders`, `aspiration` | Engine size, cylinder count, `natural` / `turbo` / `supercharged` |
| `fuel_type`, `powertrain` | Fuel EPA lists; `gas`, `diesel`, `flex_fuel`, `hybrid`, `plug_in_hybrid`, `electric` |
| `transmission` | As EPA lists it, e.g. `Manual 6-spd` |
| `drive` | `4WD`, `4WD_part_time`, `AWD`, `4WD_or_AWD` (older EPA rows don't say which), `RWD`, `FWD`, `2WD` |
| `mpg_city`, `mpg_highway`, `mpg_combined`, `mpg_unit` | EPA ratings on the current (2008+) method. `mpge` for electric |
| `electric_range_miles` | Electric range for EVs and plug-in hybrids |
| `horsepower`, `torque_lbft`, `power_source_url` | Contributor-added; each needs its own source link |
| `source`, `source_url`, `source_retrieved` | Where the row came from and when |
| `notes` | Anything else worth knowing |

Empty cell = unknown.

## Gear (axle) ratios
[`data/gear_ratios.csv`](data/gear_ratios.csv): the axle ratios Jeep lists for a year + model, and which trim or package gets each one. Every row carries the exact line from Jeep's spec sheet, press release or sales brochure (`source_quote`) and a link to it.

Example: what gears could a 2026 Wrangler Rubicon have?
```bash
sqlite3 dist/jeep-specs.sqlite "select axle_ratio, fitment, condition from gear_ratios where year=2026 and model='Wrangler' and trim in ('Rubicon','')"
```
`fitment`: `standard` / `optional` = the sheet says so; `listed` = the sheet names that trim with no qualifier; `offered` = available, no trim named. Year + model + trim usually narrows it to one or two ratios. The exact ratio for one vehicle is on its window sticker and axle tag.

Covered so far: Wrangler 2003–2006 (TJ; 2003, 2004 and 2006 from press releases, which list only the ratios they name); every Wrangler year 2007–2026 (JK and JL, plus the 2018 JK carryover as `Wrangler JK`); Wrangler 4xe 2021–2025 (Jeep dropped the 4xe for 2026); Gladiator 2020–2027.

Deep check (needs `pip install pypdf`): `python3 scripts/check_quotes.py` downloads every source PDF and confirms each quote, ratio and trim is really in it. One brochure archive refuses scripts; the check names the file to download in a browser and where to save it.

## Use it in an app
Everything an app needs is in one file: [`dist/jeep-specs.json`](dist/jeep-specs.json) (`gear_ratios` and `vehicles` arrays). Fetch it straight from GitHub, no key or server needed:
```
https://raw.githubusercontent.com/matthewalbert-tech/jeep-specs/main/dist/jeep-specs.json
```
VIN to gear ratios, using NHTSA's free VIN decoder (vPIC) for year, model and trim:
```bash
python3 scripts/lookup.py --vin <17-character VIN>
```
```bash
python3 scripts/lookup.py --year 2015 --model Wrangler --trim Rubicon
```
It prints JSON: the year, model and trim it used, the possible `ratios`, and the matching rows with their source quotes. Matching rule: rows for that year + model; if the sheet names the vehicle's trim, only that trim's rows. An app can copy this logic (`match()` in `scripts/lookup.py`) or call the script.

What it can't do: say which of the possible ratios one particular vehicle has. That is on its window sticker and the tag on the axle.

## Known gaps
- Gear ratios: TJ 1997–2002; YJ (1987–1995) and CJ. The 1979–1984 CJ sales brochures don't print axle ratios (checked by OCR), so CJ needs a factory service manual or dealer data book.
- No data before 1984 yet (Willys, early CJ). Contributions welcome.
- EPA splits some names (`Wrangler` vs `Wrangler/TJ`, `Gladiator` vs `Gladiator Pickup`). A `model_family` column is planned.
- Next up: fill the gear-ratio gaps, factory tire sizes (they matter when regearing), then dimensions and towing.

## Rebuild it yourself
Needs Python 3.9+ and nothing else.
```bash
python3 scripts/import_epa.py
```
```bash
python3 scripts/build.py
```
`build.py` runs `scripts/validate.py` first and stops if anything is wrong.

## Contribute
See [CONTRIBUTING.md](CONTRIBUTING.md). The one rule: **every number needs a source link.**

## License
Data: [CC0 1.0](LICENSE-DATA) (public domain). Code: [MIT](LICENSE-CODE).
EPA data is a US government work and is in the public domain. This project is not affiliated with Jeep, Stellantis or the EPA. Jeep is a registered trademark of FCA US LLC.
