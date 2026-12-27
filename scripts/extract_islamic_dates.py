#!/usr/bin/env python3
"""Extract MUIS Key Islamic Dates PDFs (2024-2027) into structured JSON files."""

import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

from verify_json_vs_pdf import extract_pdf_rows

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = [2024, 2025, 2026, 2027]

PDF_URLS = {
    2024: "https://isomer-user-content.by.gov.sg/48/18c40c0c-3f6d-4717-a0e3-6ea13c057533/Key%20Islamic%20Dates%202024.pdf",
    2025: "https://isomer-user-content.by.gov.sg/48/dfde2135-387e-4448-97b5-7a7a77068f46/Key%20Islamic%20Dates%202025.pdf",
    2026: "https://isomer-user-content.by.gov.sg/48/6f89c0a6-757b-4c4e-ab89-d451aa6405db/Key%20Islamic%20dates%202026.pdf",
    2027: "https://isomer-user-content.by.gov.sg/48/4a8d0536-8441-4a35-8903-4ce20905cf51/Takwim%202027_Final.pdf",
}

MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|November|December"
)
DAYS = "Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday"


def _join_cell_fragments(frags: list[tuple[float, str]]) -> str:
    """Join PDF text fragments within a single table cell, fixing kerning splits."""
    if not frags:
        return ""
    out = frags[0][1]
    for _, txt in frags[1:]:
        if txt in ("\\", "(", ")", "-", "H", "H\\") or (out and out[-1].isdigit() and txt[0].isdigit()):
            out += txt
        elif len(out) >= 1 and out[-1].isalpha() and len(txt) >= 1 and txt[0].islower():
            # Kerning split inside a word like "T" + "uesday" or "Rama" + "dan"
            if out.endswith((" ", "of", "Al", "New")) or txt in ("of", "s.a.w"):
                out += " " + txt
            else:
                out += txt
        else:
            out += " " + txt
    out = out.replace("\\", "").replace("\u2019", "'").replace("\u2018", "'")
    out = re.sub(r"(\d)\s+(\d)", r"\1\2", out)
    out = re.sub(r"(\d)\s+H\b", r"\1H", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def _parse_greg_date(cell: str, year: int) -> tuple[str, str, str] | None:
    m = re.search(rf"(\d{{1,2}})\s*({MONTHS})\s*({year})\s*\(?\s*({DAYS})\s*\)?", cell)
    if not m:
        return None
    day_num, month_name, yr, weekday = m.group(1), m.group(2), m.group(3), m.group(4)
    greg_str = f"{int(day_num)} {month_name} {yr}"
    iso_str = datetime.strptime(greg_str, "%d %B %Y").strftime("%Y-%m-%d")
    return iso_str, greg_str, weekday


def parse_islamic_dates_pdf(pdf_path: str, year: int) -> dict:
    rows = extract_pdf_rows(pdf_path)

    # Locate the "Islamic Events" section heading row
    events_start_idx = None
    for idx, row in enumerate(rows):
        joined = _join_cell_fragments(row).lower()
        if "islamic events" in joined:
            events_start_idx = idx
            break
    if events_start_idx is None:
        raise ValueError(f"Could not find 'Islamic Events' heading in {pdf_path}")

    # 1. Parse Hijri month starts (rows before events_start_idx)
    hijri_months = []
    for row in rows[:events_start_idx]:
        c1 = _join_cell_fragments([(x, t) for x, t in row if x < 225])
        c2 = _join_cell_fragments([(x, t) for x, t in row if 225 <= x < 345])
        c3 = _join_cell_fragments([(x, t) for x, t in row if x >= 345])
        parsed = _parse_greg_date(c3, year)
        if c1.startswith("1 ") and parsed:
            iso_str, greg_str, weekday = parsed
            # Fix missing space in month+year if glued
            c2_clean = re.sub(rf"({MONTHS})(\d{{4}})", r"\1 \2", c2)
            hijri_months.append({
                "hijri_date": c1,
                "gregorian_month": c2_clean,
                "date": iso_str,
                "gregorian_date": greg_str,
                "day": weekday,
            })

    # 2. Parse Islamic Events (rows after events_start_idx)
    # Handle wrapped multi-line event names (e.g., "Prophet Muhammad's" / "Birthday")
    event_rows = rows[events_start_idx + 1 :]
    events = []
    pending_prefix = ""
    i = 0
    while i < len(event_rows):
        row = event_rows[i]
        c1 = _join_cell_fragments([(x, t) for x, t in row if x < 235])
        c2 = _join_cell_fragments([(x, t) for x, t in row if 235 <= x < 365])
        c3 = _join_cell_fragments([(x, t) for x, t in row if x >= 365])
        parsed = _parse_greg_date(c3, year)

        if parsed:
            # Only attach the next col-1-only row as a suffix when THIS row had no col-1 text
            # (e.g. a 2-line wrapped event name like "Prophet Muhammad's" / [date row] / "Birthday").
            suffix = ""
            if not c1 and i + 1 < len(event_rows):
                nxt = event_rows[i + 1]
                nc1 = _join_cell_fragments([(x, t) for x, t in nxt if x < 235])
                nc2 = _join_cell_fragments([(x, t) for x, t in nxt if 235 <= x < 365])
                nc3 = _join_cell_fragments([(x, t) for x, t in nxt if x >= 365])
                if nc1 and not nc2 and not nc3:
                    suffix = nc1
                    i += 1

            event_name = " ".join(p for p in (pending_prefix, c1, suffix) if p).strip()
            event_name = re.sub(r"\s+", " ", event_name)
            event_name = re.sub(r"\(\s+", "(", event_name)
            event_name = re.sub(r"\s+\)", ")", event_name)
            event_name = re.sub(r"-\s+", "-", event_name)
            event_name = re.sub(r"Islamic New Year\s+(\d{4}H)", r"Islamic New Year (\1)", event_name)
            pending_prefix = ""

            iso_str, greg_str, weekday = parsed
            events.append({
                "event": event_name,
                "hijri_date": c2,
                "date": iso_str,
                "gregorian_date": greg_str,
                "day": weekday,
            })
        elif c1 and not c2 and not c3:
            pending_prefix = (pending_prefix + " " + c1).strip()
        i += 1

    sgt = timezone(timedelta(hours=8))
    return {
        "year": year,
        "source": "MUIS (Majlis Ugama Islam Singapura)",
        "source_url": PDF_URLS[year],
        "pulled_at": datetime.now(sgt).isoformat(timespec="seconds"),
        "hijri_months_count": len(hijri_months),
        "events_count": len(events),
        "hijri_months": hijri_months,
        "events": events,
    }


def main() -> int:
    for year in YEARS:
        pdf_path = os.path.join(REPO_ROOT, "MUIS_PDF", f"Key Islamic Dates {year}.pdf")
        if not os.path.exists(pdf_path):
            print(f"[{year}] MISSING PDF: {pdf_path}")
            return 1
        data = parse_islamic_dates_pdf(pdf_path, year)
        out_dir = os.path.join(REPO_ROOT, "Islamic-Dates", str(year))
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"SG-MUIS-Islamic-Dates-{year}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print(
            f"[{year}] Extracted {data['hijri_months_count']} hijri months, "
            f"{data['events_count']} events -> {out_path}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
