#!/usr/bin/env python3
"""Cross-verify Islamic-Calendar JSONs against official MUIS Islamic Calendar PDFs and Key Islamic Dates JSONs."""

import calendar
import json
import os
import re
import sys

from extract_islamic_calendar import parse_islamic_calendar_pdf

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = [2024, 2025, 2026, 2027]


def _norm_month(m: str) -> str:
    m = m.strip().lower()
    if m == "ramadhan":
        return "ramadan"
    if m == "jamadialkhir":
        return "jamadilakhir"
    return m


def _parse_hijri_str(s: str) -> tuple[int, str, int]:
    m = re.match(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})H?", s.strip())
    if not m:
        raise ValueError(f"Unparseable hijri string: {s!r}")
    return int(m.group(1)), _norm_month(m.group(2)), int(m.group(3))


# Known upstream typos in MUIS Key Islamic Dates PDF Table 1 (verified against Table 2 & Calendar PDF)
KNOWN_KEY_DATES_TYPOS: dict[str, tuple[int, str, int]] = {
    # MUIS Key Islamic Dates 2026 Table 1 printed "1 Muharram 1447H", while Table 2 & Calendar PDF both say "1 Muharram 1448H"
    "2026-06-17": (1, "muharram", 1448),
}


def main() -> int:
    any_error = False
    for year in YEARS:
        cal_json_path = os.path.join(REPO_ROOT, "Islamic-Calendar", str(year), f"SG-MUIS-Islamic-Calendar-{year}.json")
        dates_json_path = os.path.join(REPO_ROOT, "Islamic-Dates", str(year), f"SG-MUIS-Islamic-Dates-{year}.json")
        pdf_path = os.path.join(REPO_ROOT, "MUIS_PDF", f"Islamic Calendar {year}.pdf")

        if not os.path.exists(pdf_path):
            print(f"[{year}] MISSING PDF: {pdf_path}")
            any_error = True
            continue

        with open(cal_json_path, encoding="utf-8") as f:
            cal_data = json.load(f)
        with open(dates_json_path, encoding="utf-8") as f:
            key_data = json.load(f)

        days = cal_data["days"]
        expected_days = 366 if calendar.isleap(year) else 365
        errors: list[str] = []

        if len(days) != expected_days:
            errors.append(f"Expected {expected_days} days, got {len(days)}")

        # 1. Cross-check JSON against live PDF extraction
        pdf_days = parse_islamic_calendar_pdf(pdf_path, year)
        if days != pdf_days:
            diffs = [
                f"{a['date']}: json={a} vs pdf={b}"
                for a, b in zip(days, pdf_days)
                if a != b
            ]
            errors.append(f"JSON vs PDF mismatch ({len(diffs)} diffs): {diffs[:3]}")

        by_date = {d["date"]: d for d in days}

        # 2. Verify monotonic Hijri day sequence (day+1 or reset to 1 on new month after 29/30)
        for i in range(1, len(days)):
            prev_d, cur_d = days[i - 1], days[i]
            if cur_d["hijri_day"] == 1:
                if prev_d["hijri_day"] not in (29, 30):
                    errors.append(
                        f"Unexpected month length before {cur_d['date']}: prev was {prev_d['hijri_date']}"
                    )
            elif cur_d["hijri_day"] != prev_d["hijri_day"] + 1:
                errors.append(
                    f"Non-consecutive Hijri day at {cur_d['date']}: {prev_d['hijri_date']} -> {cur_d['hijri_date']}"
                )

        # 3. Cross-check every Hijri month start in Key Islamic Dates JSON
        for hm in key_data["hijri_months"]:
            rec = by_date.get(hm["date"])
            if not rec:
                errors.append(f"Key Islamic Dates month start missing: {hm['date']}")
                continue
            exp_day, exp_m, exp_y = KNOWN_KEY_DATES_TYPOS.get(
                hm["date"], _parse_hijri_str(hm["hijri_date"])
            )
            got_day, got_m, got_y = _parse_hijri_str(rec["hijri_date"])
            if (exp_day, exp_m, exp_y) != (got_day, got_m, got_y):
                errors.append(
                    f"Month start mismatch on {hm['date']}: KeyDates={hm['hijri_date']} vs Calendar={rec['hijri_date']}"
                )

        # 4. Cross-check every Islamic Event in Key Islamic Dates JSON
        for ev in key_data["events"]:
            rec = by_date.get(ev["date"])
            if not rec:
                errors.append(f"Key Islamic Event date missing: {ev['date']} ({ev['event']})")
                continue
            exp_day, exp_m, exp_y = _parse_hijri_str(ev["hijri_date"])
            got_day, got_m, got_y = _parse_hijri_str(rec["hijri_date"])
            if (exp_day, exp_m, exp_y) != (got_day, got_m, got_y):
                errors.append(
                    f"Event Hijri mismatch on {ev['date']} ({ev['event']}): KeyDates={ev['hijri_date']} vs Calendar={rec['hijri_date']}"
                )
            if not rec.get("special_date"):
                errors.append(f"Missing special_date on {ev['date']} (expected {ev['event']!r})")

        if errors:
            any_error = True
            print(f"[{year}] FAILED ({len(errors)} errors):")
            for err in errors[:10]:
                print("  -", err)
        else:
            print(
                f"[{year}] PASS: {len(days)}/{expected_days} days, "
                f"{len(key_data['hijri_months'])} Hijri month starts, and "
                f"{len(key_data['events'])} Key Islamic Events matched 100%!"
            )

    return 1 if any_error else 0


if __name__ == "__main__":
    sys.exit(main())
