# Contributing

Thanks for helping. The one rule: **every number needs a source link.**

## Good sources
- Government data (EPA, NHTSA): public domain, best of all.
- Jeep / Stellantis spec sheets, owner's manuals, and press-kit spec tables: cite the page. Copy the fact, not their text.
- Period brochures and service manuals: cite a scan or archive link.

## Not accepted
- Forum posts, Wikipedia, or "I know this" with no link.
- Data copied wholesale from commercial spec sites (Edmunds, KBB, Car and Driver, etc.). Their terms forbid it.

## How to add or fix data
1. Edit `data/vehicles.csv` (any spreadsheet app works; save as CSV, UTF-8).
2. For a new row, set `id` to something unique and lowercase, like `1976-cj5-258-i6-m3`, and fill `source`, `source_url`, `source_retrieved` (YYYY-MM-DD).
3. In `data/gear_ratios.csv`, paste the spec sheet's axle-ratio line into `source_quote`. The check fails unless the ratio and trim you entered appear in that quote.
4. If you add `horsepower` or `torque_lbft` to a row, put the link in `power_source_url`.
5. Run the check:
   ```bash
   python3 scripts/validate.py
   ```
6. Open a pull request. The same check runs automatically and must pass.

Re-running the EPA import keeps your hand-added horsepower, torque and notes, and keeps rows from other sources.
