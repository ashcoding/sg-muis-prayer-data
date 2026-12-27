#!/usr/bin/env python3
"""Fetch 2024-2027 Singapore Muslim Prayer Timetables from data.gov.sg."""

import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLLECTION_ID = "2312"
KNOWN_STANDALONE = {
    2027: "d_834d4037a006fcf90d5793012bf67ba9",
}
TARGET_YEARS = [2024, 2025, 2026, 2027]


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "sg-muis-prayer-data/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    col_url = f"https://api-production.data.gov.sg/v2/public/api/collections/{COLLECTION_ID}/metadata"
    col_data = _get_json(col_url)
    child_ids = col_data.get("data", {}).get("collectionMetadata", {}).get("childDatasets", [])

    year_to_resource: dict[int, tuple[str, str]] = {}
    for ds_id in child_ids:
        meta = _get_json(f"https://api-production.data.gov.sg/v2/public/api/datasets/{ds_id}/metadata")
        name = meta.get("data", {}).get("name", "")
        if "consolidated" in name.lower():
            continue
        for year in TARGET_YEARS:
            if str(year) in name:
                year_to_resource[year] = (ds_id, name)

    for year, ds_id in KNOWN_STANDALONE.items():
        if year not in year_to_resource:
            meta = _get_json(f"https://api-production.data.gov.sg/v2/public/api/datasets/{ds_id}/metadata")
            name = meta.get("data", {}).get("name", "")
            year_to_resource[year] = (ds_id, name)

    sgt = timezone(timedelta(hours=8))
    pulled_at = datetime.now(sgt).isoformat(timespec="seconds")

    summary = {}
    for year in TARGET_YEARS:
        ds_id, ds_name = year_to_resource[year]
        ds_url = f"https://data.gov.sg/api/action/datastore_search?resource_id={ds_id}&limit=400"
        payload = _get_json(ds_url)
        records = payload["result"]["records"]
        out_dir = os.path.join(REPO_ROOT, "Year", str(year))
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"SG-MUIS-Prayer-Time-{year}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "year": year,
                    "source": "data.gov.sg",
                    "dataset_id": ds_id,
                    "dataset_name": ds_name,
                    "pulled_at": pulled_at,
                    "records_count": len(records),
                    "records": records,
                },
                f,
                indent=2,
                ensure_ascii=False,
            )
            f.write("\n")
        summary[year] = {"dataset_id": ds_id, "dataset_name": ds_name, "records": len(records)}
        print(f"{year}: {ds_id} ({ds_name}) -> {len(records)} records -> {out_path}")

    print("SUMMARY:", json.dumps(summary))


if __name__ == "__main__":
    main()
