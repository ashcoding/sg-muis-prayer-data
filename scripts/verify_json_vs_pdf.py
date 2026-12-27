#!/usr/bin/env python3
"""Cross-verify data.gov.sg Prayer Timetable JSON files against official MUIS PDFs.

Uses only the Python 3 standard library (no external PDF packages required).
"""

from collections import defaultdict
import json
import os
import re
import sys
import zlib

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = [2024, 2025, 2026, 2027]
PRAYERS = ["Subuh", "Syuruk", "Zohor", "Asar", "Maghrib", "Isyak"]


def _load_pdf_objects_and_cmaps(path: str) -> tuple[dict[int, tuple[bytes, str]], dict[str, dict[str, str]]]:
    with open(path, "rb") as f:
        raw = f.read()

    objs: dict[int, tuple[bytes, str]] = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj\b(.*?)endobj", raw, re.S):
        num = int(m.group(1))
        body = m.group(2)
        sm = re.search(rb"stream\r?\n(.*?)\r?\nendstream", body, re.S)
        dec = ""
        if sm:
            try:
                dec = zlib.decompress(sm.group(1)).decode("latin1", errors="ignore")
            except Exception:
                pass
        objs[num] = (body, dec)

    cmaps: dict[int, dict[str, str]] = {}
    for num, (_, dec) in objs.items():
        if "beginbfchar" in dec or "beginbfrange" in dec:
            cm: dict[str, str] = {}
            for m in re.finditer(r"beginbfchar(.*?)endbfchar", dec, re.S):
                for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", m.group(1)):
                    cm[src.upper()] = bytes.fromhex(dst).decode("utf-16-be", errors="ignore")
            for m in re.finditer(r"beginbfrange(.*?)endbfrange", dec, re.S):
                for line in m.group(1).splitlines():
                    rm = re.match(r"\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", line)
                    if rm:
                        s_i, e_i, d_i = int(rm.group(1), 16), int(rm.group(2), 16), int(rm.group(3), 16)
                        w = len(rm.group(1))
                        for off in range(e_i - s_i + 1):
                            cm[f"{s_i + off:0{w}X}"] = chr(d_i + off)
                    else:
                        am = re.match(r"\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*\[(.*?)\]", line)
                        if am:
                            s_i = int(am.group(1), 16)
                            w = len(am.group(1))
                            vals = re.findall(r"<([0-9A-Fa-f]+)>", am.group(3))
                            for off, v in enumerate(vals):
                                cm[f"{s_i + off:0{w}X}"] = bytes.fromhex(v).decode("utf-16-be", errors="ignore")
            cmaps[num] = cm

    font_to_cmap: dict[str, dict[str, str]] = {}
    for _, (body, _) in objs.items():
        for fm in re.finditer(rb"(/F\d+)\s+(\d+)\s+0\s+R", body):
            fname = fm.group(1).decode()
            fobj = int(fm.group(2))
            if fobj in objs:
                tu = re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", objs[fobj][0])
                if tu and int(tu.group(1)) in cmaps:
                    font_to_cmap[fname] = cmaps[int(tu.group(1))]

    return objs, font_to_cmap


def extract_pdf_rows(path: str) -> list[list[tuple[float, str]]]:
    """Extract visually grouped rows of (x, text) items from a PDF."""
    objs, font_to_cmap = _load_pdf_objects_and_cmaps(path)
    all_rows: list[list[tuple[float, str]]] = []

    # Group content streams by /Type /Page so multi-stream pages stay unified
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

    if not page_streams:
        page_streams = [dec for _, (_, dec) in objs.items() if "BT" in dec and "Tm" in dec]

    tm_re = re.compile(
        r"[\d.-]+\s+[\d.-]+\s+[\d.-]+\s+[\d.-]+\s+([\d.-]+)\s+([\d.-]+)\s+Tm"
    )

    for dec in page_streams:
        if "BT" not in dec or "Tm" not in dec:
            continue
        items: list[tuple[float, float, str]] = []
        for bt in re.findall(r"BT(.*?)ET", dec, re.S):
            tm_matches = list(tm_re.finditer(bt))
            if not tm_matches:
                continue
            cur_font = None
            for m_idx, tm in enumerate(tm_matches):
                seg_start = tm.end()
                seg_end = tm_matches[m_idx + 1].start() if m_idx + 1 < len(tm_matches) else len(bt)
                # Also check font declarations before the first Tm
                prefix = bt[: tm.start()] if m_idx == 0 else ""
                for fm in re.finditer(r"(/F\d+)\s+[\d.]+\s+Tf", prefix):
                    cur_font = fm.group(1)
                x = float(tm.group(1))
                y = float(tm.group(2))
                parts: list[str] = []
                for tok in re.finditer(
                    r"(/F\d+)\s+[\d.]+\s+Tf|<([0-9A-Fa-f]+)>|\(((?:\\.|[^()\\])*)\)",
                    bt[seg_start:seg_end],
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
                txt = "".join(parts).strip()
                if txt:
                    items.append((y, x, txt))

        # Cluster items into visual rows by y-coordinate (within 5pt tolerance)
        items.sort(key=lambda it: (-it[0], it[1]))
        clustered: list[tuple[float, list[tuple[float, str]]]] = []
        for y, x, txt in items:
            if clustered and abs(clustered[-1][0] - y) <= 5.0:
                clustered[-1][1].append((x, txt))
            else:
                clustered.append((y, [(x, txt)]))
        for _, row_items in clustered:
            all_rows.append(sorted(row_items, key=lambda item: item[0]))

    return all_rows


def extract_pdf_text(path: str) -> str:
    """Extract readable line-oriented text from a PDF."""
    rows = extract_pdf_rows(path)
    return "\n".join(" ".join(txt for _, txt in row) for row in rows)


def _normalize_time(prayer: str, h: int, m: int) -> str:
    """Normalize 12h or 24h prayer time to HH:MM (24-hour)."""
    if prayer == "Zohor":
        if h < 11:
            h += 12
    elif prayer in ("Asar", "Maghrib", "Isyak"):
        if h < 12:
            h += 12
    return f"{h:02d}:{m:02d}"


def _group_row_columns(row: list[tuple[float, str]], gap: float = 28.0) -> list[str]:
    """Merge adjacent (x, text) fragments belonging to the same table cell."""
    if not row:
        return []
    cols: list[tuple[float, str]] = [row[0]]
    for x, txt in row[1:]:
        last_x, prev_txt = cols[-1]
        if x - last_x < gap:
            cols[-1] = (x, prev_txt + txt)
        else:
            cols.append((x, txt))
    return [c.strip() for _, c in cols]


def parse_pdf_timetable(pdf_path: str, year: int) -> dict[str, dict[str, str]]:
    """Parse prayer times per YYYY-MM-DD from an official MUIS Prayer Timetable PDF."""
    date_re = re.compile(rf"^(\d{{1,2}})/(\d{{1,2}})/({year})$")
    time_re = re.compile(r"^(\d{1,2}):?(\d{2})$")

    raw_rows = extract_pdf_rows(pdf_path)
    col_rows = [[re.sub(r"\s+", "", c) for c in _group_row_columns(r)] for r in raw_rows]

    rows: dict[str, dict[str, str]] = {}
    i = 0
    while i < len(col_rows):
        cols = col_rows[i]
        if not cols:
            i += 1
            continue
        dm = date_re.match(cols[0])
        if not dm:
            i += 1
            continue
        # Handle PDF rows where the date cell is vertically offset from the day+times row
        if len(cols) < 8 and i + 1 < len(col_rows) and col_rows[i + 1] and not date_re.match(col_rows[i + 1][0]):
            cols = cols + col_rows[i + 1]
            i += 2
        else:
            i += 1
        if len(cols) < 8:
            continue
        day, month, yr = int(dm.group(1)), int(dm.group(2)), int(dm.group(3))
        times: list[tuple[int, int]] = []
        for cell in cols[2:]:
            tm = time_re.match(cell)
            if tm:
                times.append((int(tm.group(1)), int(tm.group(2))))
        if len(times) == 6:
            date_str = f"{yr:04d}-{month:02d}-{day:02d}"
            rows[date_str] = {
                prayer: _normalize_time(prayer, times[p_i][0], times[p_i][1])
                for p_i, prayer in enumerate(PRAYERS)
            }
    return rows


def normalize_json_time(prayer: str, raw_val: str) -> str:
    h, m = map(int, re.split(r"[:\s]+", raw_val.strip()))
    return _normalize_time(prayer, h, m)


def main() -> int:
    any_error = False
    for year in YEARS:
        json_path = os.path.join(REPO_ROOT, "Year", str(year), f"SG-MUIS-Prayer-Time-{year}.json")
        pdf_path = os.path.join(REPO_ROOT, "MUIS_PDF", f"Prayer Timetable {year}.pdf")

        if not os.path.exists(pdf_path):
            print(f"[{year}] MISSING PDF: {pdf_path} (run ./scripts/download_muis_pdfs.sh first)")
            any_error = True
            continue

        with open(json_path, encoding="utf-8") as f:
            payload = json.load(f)
        records = payload["records"] if isinstance(payload, dict) else payload
        json_by_date = {r["Date"]: r for r in records}

        pdf_by_date = parse_pdf_timetable(pdf_path, year)
        mismatches = []
        missing_in_pdf = sorted(set(json_by_date) - set(pdf_by_date))
        missing_in_json = sorted(set(pdf_by_date) - set(json_by_date))

        for date_str in sorted(set(json_by_date) & set(pdf_by_date)):
            j_rec = json_by_date[date_str]
            p_rec = pdf_by_date[date_str]
            for prayer in PRAYERS:
                j_time = normalize_json_time(prayer, j_rec[prayer])
                p_time = p_rec[prayer]
                if j_time != p_time:
                    mismatches.append(f"{date_str} {prayer}: JSON={j_time} vs PDF={p_time}")

        if missing_in_pdf or missing_in_json or mismatches:
            any_error = True
            print(
                f"[{year}] FAILED: json={len(json_by_date)}, pdf={len(pdf_by_date)}, "
                f"missing_in_pdf={len(missing_in_pdf)}, missing_in_json={len(missing_in_json)}, "
                f"mismatches={len(mismatches)}"
            )
            for item in (missing_in_pdf[:5] + missing_in_json[:5] + mismatches[:10]):
                print("  -", item)
        else:
            print(f"[{year}] PASS: {len(json_by_date)}/{len(pdf_by_date)} days x 6 prayers matched 100%!")

    return 1 if any_error else 0


if __name__ == "__main__":
    sys.exit(main())
