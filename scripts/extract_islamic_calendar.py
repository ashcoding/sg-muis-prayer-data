#!/usr/bin/env python3
"""Extract daily Gregorian -> Hijri + Special Dates from MUIS Islamic Calendar PDFs (2024-2027).

Uses only the Python 3 standard library.
"""

import calendar
from datetime import date, datetime, timedelta, timezone
import json
import os
import re
import sys

from verify_json_vs_pdf import _load_pdf_objects_and_cmaps

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = [2024, 2025, 2026, 2027]

PDF_URLS = {
    2024: "https://isomer-user-content.by.gov.sg/48/fedb241e-25d1-4c24-a27c-94b4b7812726/Islamic%20Calendar%202024.pdf",
    2025: "https://isomer-user-content.by.gov.sg/48/6ba10401-3c4b-4976-8a88-9e0b141e1fb6/Islamic%20Calendar%202025.pdf",
    2026: "https://isomer-user-content.by.gov.sg/48/30c9ddc1-63ce-44e2-bb15-7852382c98d9/Islamic%20calendar%202026.pdf",
    2027: "https://isomer-user-content.by.gov.sg/48/7b56baae-db9c-4cf6-82f4-5deeacf04e49/Islamic%20Calendar%202027M_Final.pdf",
}

MONTH_NAMES = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}

HIJRI_MONTHS = {
    "muharram", "safar", "rabiulawal", "rabiulakhir", "rabiulakhi",
    "jamadilawal", "jamadilakhir", "jamadialkhir",
    "rejab", "syaaban", "ramadan", "ramadhan",
    "syawal", "zulkaedah", "zulhijjah",
}

# Canonicalize minor MUIS PDF spelling variants while preserving readability
HIJRI_MONTH_CANON = {
    "muharram": "Muharram",
    "safar": "Safar",
    "rabiulawal": "Rabiulawal",
    "rabiulakhir": "Rabiulakhir",
    "rabiulakhi": "Rabiulakhir",
    "jamadilawal": "Jamadilawal",
    "jamadilakhir": "Jamadilakhir",
    "jamadialkhir": "Jamadilakhir",
    "rejab": "Rejab",
    "syaaban": "Syaaban",
    "ramadan": "Ramadan",
    "ramadhan": "Ramadhan",
    "syawal": "Syawal",
    "zulkaedah": "Zulkaedah",
    "zulhijjah": "Zulhijjah",
}


def _extract_pages_items(pdf_path: str) -> list[list[tuple[float, float, str]]]:
    """Return list of pages, each a list of (x, y, text) items in PDF stream order."""
    objs, font_to_cmap = _load_pdf_objects_and_cmaps(pdf_path)

    page_streams: list[str] = []
    for _, (body, _) in objs.items():
        if not re.search(rb"/Type\s*/Page\b", body) or re.search(rb"/Type\s*/Pages\b", body):
            continue
        arr_m = re.search(rb"/Contents\s*\[([^\]]+)\]", body, re.S)
        if arr_m:
            refs = [int(r) for r in re.findall(rb"(\d+)\s+0\s+R", arr_m.group(1))]
        else:
            ref_m = re.search(rb"/Contents\s+(\d+)\s+0\s+R", body)
            refs = [int(ref_m.group(1))] if ref_m else []
        combined = "\n".join(objs[r][1] for r in refs if r in objs)
        if combined:
            page_streams.append(combined)

    tm_re = re.compile(
        r"[\d.-]+\s+[\d.-]+\s+[\d.-]+\s+[\d.-]+\s+([\d.-]+)\s+([\d.-]+)\s+Tm"
    )
    pages_items: list[list[tuple[float, float, str]]] = []
    for dec in page_streams:
        items: list[tuple[float, float, str]] = []
        for bt in re.findall(r"BT(.*?)ET", dec, re.S):
            tms = list(tm_re.finditer(bt))
            if not tms:
                continue
            cur_font = None
            for idx, tm in enumerate(tms):
                seg_s = tm.end()
                seg_e = tms[idx + 1].start() if idx + 1 < len(tms) else len(bt)
                if idx == 0:
                    for fm in re.finditer(r"(/F\d+)\s+[\d.]+\s+Tf", bt[: tm.start()]):
                        cur_font = fm.group(1)
                parts: list[str] = []
                for tok in re.finditer(
                    r"(/F\d+)\s+[\d.]+\s+Tf|<([0-9A-Fa-f]+)>|\(((?:\\.|[^()\\])*)\)",
                    bt[seg_s:seg_e],
                ):
                    if tok.group(1):
                        cur_font = tok.group(1)
                    elif tok.group(2):
                        hx = tok.group(2).upper()
                        cm = font_to_cmap.get(cur_font, {})
                        if cm and len(hx) % 4 == 0:
                            parts.append("".join(cm.get(hx[i : i + 4], "") for i in range(0, len(hx), 4)))
                    elif tok.group(3):
                        parts.append(tok.group(3))
                txt = "".join(parts).replace("\\(", "(").replace("\\)", ")").replace("\u2019", "'").strip()
                if txt:
                    items.append((float(tm.group(1)), float(tm.group(2)), txt))
        pages_items.append(items)
    return pages_items


def _join_same_line(items: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Merge horizontal kerning splits (same y within 2pt, small x gap < 22pt)."""
    if not items:
        return []
    merged: list[tuple[float, float, str]] = []
    for x, y, txt in items:
        if merged and abs(merged[-1][1] - y) <= 2.5 and 0 <= x - merged[-1][0] < 35:
            prev_x, prev_y, prev_txt = merged[-1]
            # Decide whether to glue directly (kerning split) or add space
            if (
                prev_txt[-1].isdigit() and txt[0].isdigit()
            ) or (
                txt in ("H", "M", "/", "-") or prev_txt.endswith(("-", "/"))
            ) or (
                prev_txt[-1].isalpha() and txt[0].islower() and len(txt) <= 3
            ):
                new_txt = prev_txt + txt
            elif prev_txt[-1].isalpha() and len(txt) == 1 and txt.isalpha():
                new_txt = prev_txt + txt
            else:
                new_txt = prev_txt + " " + txt
            merged[-1] = (prev_x, prev_y, new_txt)
        else:
            merged.append((x, y, txt))
    return merged


def parse_islamic_calendar_pdf(pdf_path: str, year: int) -> list[dict]:
    """Parse all 365/366 daily Gregorian -> Hijri records from an Islamic Calendar PDF."""
    pages = _extract_pages_items(pdf_path)

    # Also load Key Islamic Dates JSON for this year to fill/verify special_date names cleanly
    key_dates_path = os.path.join(REPO_ROOT, "Islamic-Dates", str(year), f"SG-MUIS-Islamic-Dates-{year}.json")
    key_events_by_date: dict[str, str] = {}
    if os.path.exists(key_dates_path):
        with open(key_dates_path, encoding="utf-8") as f:
            kd = json.load(f)
        for ev in kd.get("events", []):
            key_events_by_date[ev["date"]] = ev["event"]

    all_days: dict[str, dict] = {}
    current_hijri_year: int | None = None

    # Sort pages by detected Gregorian month (1..12)
    month_pages: list[tuple[int, list[tuple[float, float, str]]]] = []
    for raw_items in pages:
        items = _join_same_line(raw_items)
        month_num = None
        for _, y, txt in items:
            if y > 620:
                low = re.sub(r"\s+", "", txt).lower()
                if low in MONTH_NAMES:
                    month_num = MONTH_NAMES[low]
                    break
        if month_num is not None:
            month_pages.append((month_num, items))

    month_pages.sort(key=lambda pair: pair[0])

    for month_num, items in month_pages:
        # Determine starting Hijri year from page header (e.g. "2027M / 1448H" or "2027M / 1448H-1449H")
        header_text = re.sub(r"\s+", "", " ".join(t for _, y, t in items if y > 610))
        hy_matches = re.findall(r"(14\d{2})H", header_text)
        if hy_matches and current_hijri_year is None:
            current_hijri_year = int(hy_matches[0])

        # Find the weekday header row y-coordinate
        weekday_ys = [
            y for _, y, t in items
            if t.lower() in ("sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday")
        ]
        grid_top_y = min(weekday_ys) - 8.0 if weekday_ys else 590.0

        # Filter to calendar grid items only (below weekday header)
        grid_items = [(x, y, t) for x, y, t in items if y < grid_top_y]

        # Build the 7 Sunday..Saturday column x-centers from weekday headers
        weekday_order = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]
        col_xs: list[float] = []
        for wd in weekday_order:
            xs = [x for x, _, t in items if t.lower() == wd]
            if xs:
                col_xs.append(xs[0])
        if len(col_xs) != 7:
            # Fallback evenly spaced across A4 width
            col_xs = [60.0 + i * 79.0 for i in range(7)]

        # In stream order, each Gregorian day cell starts with the Gregorian day number (1..days_in_month)
        # Verify by matching against the exact calendar for (year, month_num)
        days_in_month = calendar.monthrange(year, month_num)[1]

        # Group grid items into cells using (week_row, col_index)
        # First compute week_row for each Gregorian day 1..days_in_month (Sunday=0 .. Saturday=6)
        first_wd_sun0 = (date(year, month_num, 1).weekday() + 1) % 7
        num_weeks = (first_wd_sun0 + days_in_month + 6) // 7

        # Find the Gregorian day number items (highest y in each week row)
        # Partition y into num_weeks horizontal bands using the actual day-number y positions
        # Stream order is strictly day 1, day 2, ..., day N! Let's locate each day's anchor (x, y)
        # by matching expected column for each day d in 1..days_in_month.
        day_anchors: dict[int, tuple[float, float]] = {}
        used_indices: set[int] = set()
        search_start = 0
        for d in range(1, days_in_month + 1):
            expected_col = (first_wd_sun0 + d - 1) % 7
            expected_x = col_xs[expected_col]
            d_str = str(d)
            found_idx = None
            for idx in range(search_start, len(grid_items)):
                if idx in used_indices:
                    continue
                gx, gy, gt = grid_items[idx]
                if gt == d_str and abs(gx - expected_x) < 45:
                    found_idx = idx
                    break
            if found_idx is None:
                # Fallback: search whole grid_items
                for idx, (gx, gy, gt) in enumerate(grid_items):
                    if idx not in used_indices and gt == d_str and abs(gx - expected_x) < 45:
                        found_idx = idx
                        break
            if found_idx is not None:
                used_indices.add(found_idx)
                day_anchors[d] = (grid_items[found_idx][0], grid_items[found_idx][1])
                search_start = found_idx + 1

        # Compute week-row y-bands and true column centers from day_anchors
        week_top_y: dict[int, float] = {}
        col_anchor_xs: dict[int, list[float]] = {c: [] for c in range(7)}
        for d, (ax, ay) in day_anchors.items():
            w = (first_wd_sun0 + d - 1) // 7
            c = (first_wd_sun0 + d - 1) % 7
            week_top_y[w] = max(week_top_y.get(w, ay), ay)
            col_anchor_xs[c].append(ax)
        for c in range(7):
            if col_anchor_xs[c]:
                col_xs[c] = sum(col_anchor_xs[c]) / len(col_anchor_xs[c])

        # Assign every non-anchor grid item to its (week, col) cell
        cell_tokens: dict[int, list[tuple[float, float, str]]] = {d: [] for d in range(1, days_in_month + 1)}
        for idx, (gx, gy, gt) in enumerate(grid_items):
            if idx in used_indices:
                continue
            # Nearest column
            col = min(range(7), key=lambda c: abs(gx - col_xs[c]))
            # Week whose top_y is >= gy - 6 and closest above gy
            valid_weeks = [w for w, wy in week_top_y.items() if wy >= gy - 6.0]
            if not valid_weeks:
                continue
            week = min(valid_weeks, key=lambda w: week_top_y[w] - gy)
            day_num = week * 7 + col - first_wd_sun0 + 1
            if 1 <= day_num <= days_in_month:
                cell_tokens[day_num].append((gx, gy, gt))

        # Parse each day's cell tokens (merging fragments on the same visual line inside the cell)
        for d in range(1, days_in_month + 1):
            raw_toks = sorted(cell_tokens[d], key=lambda item: (-item[1], item[0]))
            toks: list[tuple[float, float, str]] = []
            for tx, ty, tt in raw_toks:
                if toks and abs(toks[-1][1] - ty) <= 2.5:
                    px, py, pt = toks[-1]
                    if (pt[-1].isalpha() and tt[0].islower()) or (pt[-1].isdigit() and tt[0].isdigit()) or tt in ("H",):
                        toks[-1] = (px, py, pt + tt)
                    else:
                        toks[-1] = (px, py, pt + " " + tt)
                else:
                    toks.append((tx, ty, tt))
            hijri_day: int | None = None
            hijri_month: str | None = None
            explicit_year: int | None = None
            extra_words: list[str] = []

            for _, _, tok in toks:
                tok_clean = re.sub(r"\s+", " ", tok).strip()
                # Check Hijri year marker like "1448H"
                ym = re.fullmatch(r"(14\d{2})\s*H", tok_clean)
                if ym:
                    explicit_year = int(ym.group(1))
                    continue
                # Check pure number (Hijri day 1..30)
                if hijri_day is None and re.fullmatch(r"\d{1,2}", tok_clean):
                    val = int(tok_clean)
                    if 1 <= val <= 30:
                        hijri_day = val
                        continue
                # Check Hijri month name (handling 1-char kerning spillover from/to adjacent cell)
                low_no_space = re.sub(r"\s+", "", tok_clean).lower()
                if hijri_month is None:
                    if low_no_space in HIJRI_MONTHS:
                        hijri_month = HIJRI_MONTH_CANON[low_no_space]
                        continue
                    # e.g. "rabiulawa" (last char spilled right) or "l rabiulawal" (char spilled from left)
                    matched_m = None
                    for hm, canon in HIJRI_MONTH_CANON.items():
                        if (len(low_no_space) >= 7 and hm.startswith(low_no_space)) or (
                            len(low_no_space) == len(hm) + 1 and low_no_space.endswith(hm)
                        ):
                            matched_m = canon
                            break
                    if matched_m:
                        hijri_month = matched_m
                        continue
                # Ignore stray 1-char kerning spillovers from adjacent cells
                if len(tok_clean) > 1:
                    extra_words.append(tok_clean)

            if explicit_year is not None and (
                current_hijri_year is None or explicit_year >= current_hijri_year
            ):
                current_hijri_year = explicit_year
            elif hijri_day == 1 and hijri_month == "Muharram" and len(hy_matches) >= 2:
                current_hijri_year = int(hy_matches[-1])

            dt_obj = date(year, month_num, d)
            iso_date = dt_obj.isoformat()
            weekday_name = dt_obj.strftime("%A")

            # Use Key Islamic Dates event name if present (clean canonical name), else PDF cell text
            pdf_event = " ".join(extra_words).strip() or None
            special_date = key_events_by_date.get(iso_date) or pdf_event

            if hijri_day is None or hijri_month is None or current_hijri_year is None:
                raise ValueError(
                    f"Incomplete parse for {iso_date}: hijri_day={hijri_day}, "
                    f"hijri_month={hijri_month}, year={current_hijri_year}, toks={toks}"
                )

            all_days[iso_date] = {
                "date": iso_date,
                "day": weekday_name,
                "hijri_day": hijri_day,
                "hijri_month": hijri_month,
                "hijri_year": f"{current_hijri_year}H",
                "hijri_date": f"{hijri_day} {hijri_month} {current_hijri_year}H",
                "special_date": special_date,
            }

    return [all_days[k] for k in sorted(all_days.keys())]


def main() -> int:
    sgt = timezone(timedelta(hours=8))
    pulled_at = datetime.now(sgt).isoformat(timespec="seconds")

    for year in YEARS:
        pdf_path = os.path.join(REPO_ROOT, "MUIS_PDF", f"Islamic Calendar {year}.pdf")
        if not os.path.exists(pdf_path):
            print(f"[{year}] MISSING PDF: {pdf_path}")
            return 1
        days = parse_islamic_calendar_pdf(pdf_path, year)
        out_dir = os.path.join(REPO_ROOT, "Islamic-Calendar", str(year))
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"SG-MUIS-Islamic-Calendar-{year}.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "year": year,
                    "source": "MUIS (Majlis Ugama Islam Singapura)",
                    "source_url": PDF_URLS[year],
                    "pulled_at": pulled_at,
                    "days_count": len(days),
                    "days": days,
                },
                f,
                indent=2,
                ensure_ascii=False,
            )
            f.write("\n")
        special_count = sum(1 for d in days if d["special_date"])
        print(f"[{year}] Extracted {len(days)} days ({special_count} special dates) -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
