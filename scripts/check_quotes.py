#!/usr/bin/env python3
"""Deep check for data/gear_ratios.csv: download each source PDF or press page and confirm that
every source_quote, ratio and trim really appears in it.

validate.py checks that the quote backs the value; this checks that the quote
is really in Jeep's sheet. Needs `pip install pypdf` and internet access.

Usage: python3 scripts/check_quotes.py [--cache DIR]
"""
import argparse
import csv
import html
import pathlib
import re
import sys
import tempfile
import urllib.error
import urllib.request

try:
    from pypdf import PdfReader
except ImportError:
    sys.exit("needs pypdf: pip install pypdf")

import logging
logging.getLogger("pypdf").setLevel(logging.ERROR)  # Jeep's PDFs trigger harmless font warnings

ROOT = pathlib.Path(__file__).resolve().parent.parent


def norm(s):
    return " ".join(s.replace("­", "").split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=tempfile.mkdtemp(prefix="jeep-pdfs-"))
    cache = pathlib.Path(ap.parse_args().cache)
    cache.mkdir(parents=True, exist_ok=True)
    texts, problems, n = {}, 0, 0
    for r in csv.DictReader(open(ROOT / "data" / "gear_ratios.csv", newline="", encoding="utf-8")):
        n += 1
        url = r["source_url"]
        if url not in texts:
            local = cache / re.sub(r"[^A-Za-z0-9._-]", "_", url.rsplit("/", 1)[1])
            if not local.exists():
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (jeep-specs quote check)"})
                try:
                    local.write_bytes(urllib.request.urlopen(req).read())
                except urllib.error.HTTPError as e:
                    # some brochure archives refuse scripts: download in a browser and save it here
                    texts[url] = None
                    print(f"{url}: download refused ({e.code}); save it by hand as {local} and re-run")
            if texts.get(url, "") is not None and local.read_bytes()[:4] == b"%PDF":
                texts[url] = norm("\n".join(p.extract_text() or "" for p in PdfReader(str(local)).pages))
            elif texts.get(url, "") is not None:  # press-release web page
                page = local.read_text(encoding="utf-8", errors="replace")
                page = re.sub(r"<script.*?</script>|<style.*?</style>", " ", page, flags=re.S)
                texts[url] = norm(html.unescape(re.sub(r"<[^>]+>", " ", page)))
        flat = texts[url]
        if flat is None:
            problems += 1
            continue
        for part in r["source_quote"].split("; "):
            part = re.sub(r" \([^()]* section\)$", "", part)
            if norm(part) not in flat:
                problems += 1
                print(f"{r['id']}: quote not found in PDF: {part}")
        for needle in [r["axle_ratio"]] + ([r["trim"]] if r["trim"] else []):
            if needle not in flat:
                problems += 1
                print(f"{r['id']}: {needle!r} not found in PDF")
    print(f"{n} rows, {len(texts)} PDFs, {problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
