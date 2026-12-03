"""Download the Cancer Waiting Times open data from Public Health Scotland.

Uses the CKAN API on https://www.opendata.nhs.scot. Saves every CSV
resource of the dataset into data/raw/.

Usage:
    python src/fetch_data.py
"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.opendata.nhs.scot/api/3/action/"
DATASET_QUERY = "cancer waiting times"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def _get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as resp:
        return json.load(resp)


def find_dataset() -> dict:
    url = API + "package_search?" + urllib.parse.urlencode({"q": DATASET_QUERY, "rows": 20})
    results = _get(url)["result"]["results"]
    for pkg in results:
        if "cancer-waiting-times" in pkg["name"]:
            return pkg
    if not results:
        raise RuntimeError("No dataset found. Check the PHS open data portal.")
    return results[0]


def download(pkg: dict) -> list[Path]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    for res in pkg.get("resources", []):
        if (res.get("format") or "").upper() != "CSV":
            continue
        name = (res.get("name") or res["id"]).lower().replace(" ", "_").replace("/", "-")
        target = RAW_DIR / f"{name}.csv"
        print(f"Downloading {res['url']} -> {target.name}")
        urllib.request.urlretrieve(res["url"], target)
        saved.append(target)
    return saved


if __name__ == "__main__":
    package = find_dataset()
    print(f"Dataset: {package['title']}")
    files = download(package)
    if not files:
        sys.exit("No CSV resources found.")
    print(f"Saved {len(files)} file(s) to {RAW_DIR}")
