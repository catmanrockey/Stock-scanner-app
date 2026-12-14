#!/usr/bin/env python3
"""Read the revenue split by business segment and by country from a 10-K file.

The SEC company facts API holds whole-company totals only. The split by segment
and by country sits in the filing itself, with a dimension on each fact. This
module holds the reading rules, so they can be tested on a small made-up
document without a browser or a download. It fetches nothing.

The rules, in the order they matter:

* A year of revenue is a duration fact of about 365 days. The newest such end
  date is the year the filing covers.
* A fact with two axes on it (a country inside a segment) is not one row here.
* When one member is tagged several times in a year, the largest value is the
  member's revenue. A line inside the member is smaller and must not win.
* A "Total ..." member that equals the sum of two or more other members is a
  subtotal, not a row, and is dropped (JPMorgan's Total International).
* A member named like an elimination or an aggregation is bookkeeping, not a
  segment, and is dropped (Chevron's Reportable Aggregation member).
* A split that adds to less than 85% or more than 110% of revenue is not a
  split. It is left out and said so, never shown as if it were right.

Usage:
    from segment_parse import read_segment_split
    out = read_segment_split(xml_bytes)
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from itertools import combinations

import numpy as np

SEGMENT_AXES = {
    "StatementBusinessSegmentsAxis": "business",
    "StatementGeographicalAxis": "geo",
}
SEGMENT_TAGS = ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "SalesRevenueNet", "RevenueFromContractWithCustomerIncludingAssessedTax")
# Two-letter codes that filings use as a country tag. Anything else is shown as
# the filing wrote it, because a wrong country name is worse than a code.
COUNTRY_CODES = {
    "US": "United States", "CA": "Canada", "MX": "Mexico", "BR": "Brazil",
    "GB": "United Kingdom", "IE": "Ireland", "DE": "Germany", "FR": "France",
    "IT": "Italy", "ES": "Spain", "NL": "Netherlands", "CH": "Switzerland",
    "SE": "Sweden", "NO": "Norway", "DK": "Denmark", "FI": "Finland",
    "BE": "Belgium", "AT": "Austria", "PL": "Poland", "RU": "Russia",
    "CN": "China", "HK": "Hong Kong", "TW": "Taiwan", "JP": "Japan",
    "KR": "South Korea", "IN": "India", "SG": "Singapore", "AU": "Australia",
    "NZ": "New Zealand", "ZA": "South Africa", "AE": "United Arab Emirates",
    "SA": "Saudi Arabia", "IL": "Israel", "TR": "Turkey", "TH": "Thailand",
    "MY": "Malaysia", "ID": "Indonesia", "PH": "Philippines", "VN": "Vietnam",
}
# Members a filing adds for the table, not for a segment. A legible label is
# worth more than a literal one, and these three read badly as written.
WORD_FIX = {"Non Us": "Outside the United States", "Other Countries": "Other countries"}
JUNK_MEMBER = re.compile(r"(?i)eliminat|aggregat")

SEGMENT_REASONS = {
    "unparsed": "The 10-K data file would not parse, so no split is shown.",
    "no_annual": "The 10-K tags no full-year revenue fact, so no split is shown.",
    "none": "The 10-K tags no revenue by segment or country. Single-line businesses "
            "often file one segment only.",
    "unread": "The split could not be read this time, so no split is shown.",
    "no_cik": "This name has no CIK, so there is no filing to read.",
    "no_10k": "This company has no 10-K among its recent filings, so there is no filing to read.",
    "fetch_failed": "The 10-K data file did not download this time, so no split is shown. "
                    "Run the lookup again.",
}


def segment_label(member: str, geo: bool = False) -> str:
    """'GreaterChinaSegmentMember' -> 'Greater China'.

    A two-letter code becomes its country only in the country table, because a
    segment can legitimately be tagged the same way. A segment tagged 'IT' is
    information technology, not Italy.
    """
    name = str(member).split(":")[-1].replace("Member", "")
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name).strip()
    name = re.sub(r"\bSegment\b|\bGeographical\b", "", name).strip()
    if geo and len(name) == 2 and name.isupper():
        return COUNTRY_CODES.get(name, name)
    return WORD_FIX.get(name, name)


def _drop_subtotals(values: dict[str, float]) -> list[str]:
    """Remove members that are the sum of two or more other members, in place.

    Returns the names removed. JPMorgan tags 'Total International' beside EMEA,
    Asia Pacific and Latin America; keeping both counted that revenue twice.
    """
    removed: list[str] = []
    changed = True
    while changed and len(values) > 2:
        changed = False
        for name, val in list(values.items()):
            if not name.lower().startswith("total "):
                continue
            others = [(k, v) for k, v in values.items() if k != name]
            hit = False
            for n in range(2, len(others) + 1):
                for combo in combinations(others, n):
                    part = sum(v for _k, v in combo)
                    if abs(part - val) <= max(1.0, 0.005 * max(part, 1.0)):
                        hit = True
                        break
                if hit:
                    break
            if hit:
                values.pop(name)
                removed.append(name)
                changed = True
                break
    return removed


def read_segment_split(content: bytes) -> dict:
    """Summarise one 10-K data file.

    A result with a "reason" key means nothing can be shown, and the reason is
    the one the code actually met. Otherwise the result holds:

        period          the year end the filing covers
        business/geo    rows of {Name, Revenue $m, Share %}
        *sum_m          what the rows add to
        total_m         whole-company revenue, NaN when the filing tags none
        dropped         notes on any table left out, for the caption
        overlap         True when a table adds to more than revenue
    """
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        return {"reason": "unparsed"}
    ns = {"xbrli": "http://www.xbrl.org/2003/instance"}
    periods: dict[str, tuple[dict, str, str]] = {}
    for c in root.findall("xbrli:context", ns):
        dims = {m.attrib.get("dimension", ""): (m.text or "").strip()
                for m in c.iter() if m.tag.endswith("explicitMember")}
        per = c.find("xbrli:period", ns)
        start = per.findtext("xbrli:startDate", default="", namespaces=ns) if per is not None else ""
        end = per.findtext("xbrli:endDate", default="", namespaces=ns) if per is not None else ""
        periods[c.attrib.get("id", "")] = (dims, start, end)

    annual: list[tuple[str, str, dict, float]] = []
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in SEGMENT_TAGS or not el.text:
            continue
        dims, start, end = periods.get(el.attrib.get("contextRef", ""), ({}, "", ""))
        if not (start and end):
            continue
        try:
            days = (np.datetime64(end) - np.datetime64(start)).astype(int)
            val = float(el.text)
        except (TypeError, ValueError):
            continue
        if 330 <= days <= 400:
            annual.append((end, tag, dims, val))
    if not annual:
        return {"reason": "no_annual"}

    period_end = max(end for end, _t, _d, _v in annual)
    total = np.nan
    split: dict[str, dict[str, float]] = {"business": {}, "geo": {}}
    for end, _tag, dims, val in annual:
        if end != period_end:
            continue
        if not dims:
            total = val                      # whole-company revenue, for the check below
            continue
        mine = {a: m for a, m in dims.items() if a.split(":")[-1] in SEGMENT_AXES}
        if len(mine) != 1:
            continue                         # a fact split by two axes is not one row here
        (axis, member), = mine.items()
        bucket = SEGMENT_AXES[axis.split(":")[-1]]
        label = segment_label(member, geo=(bucket == "geo"))
        if JUNK_MEMBER.search(label):
            continue
        seen = split[bucket].get(label)
        # One member is tagged several times in a year: its own revenue, and the
        # lines inside it (Walmart US was 285,482 m and 482,975 m in one year).
        # The member's revenue is the largest of them.
        split[bucket][label] = val if seen is None else max(seen, val)

    total_ok = bool(np.isfinite(total) and total > 0)
    rev_m = total / 1e6 if total_ok else np.nan

    def _rows(values: dict[str, float]) -> list[dict]:
        values = dict(values)
        _drop_subtotals(values)
        if not values:
            return []
        base = rev_m if total_ok else max(values.values()) / 1e6
        return [{"Name": k, "Revenue, $m": round(v / 1e6, 1),
                 "Share, %": (round(v / 1e6 / base * 100.0, 1) if base > 0 else np.nan)}
                for k, v in sorted(values.items(), key=lambda kv: -kv[1])]

    business, geo = _rows(split["business"]), _rows(split["geo"])
    bsum = round(sum(r["Revenue, $m"] for r in business), 1) if business else np.nan
    gsum = round(sum(r["Revenue, $m"] for r in geo), 1) if geo else np.nan

    dropped: list[str] = []
    overlap = False
    for key, label in (("business", "segment"), ("geo", "country")):
        block = business if key == "business" else geo
        part = sum(r["Revenue, $m"] for r in block)
        if block and total_ok and not (0.85 * rev_m <= part <= 1.10 * rev_m):
            dropped.append(f"the {label} rows add to ${part:,.1f} m against "
                           f"${rev_m:,.1f} m of revenue")
            if key == "business":
                business, bsum = [], np.nan
            else:
                geo, gsum = [], np.nan
        elif block and total_ok and part > 1.02 * rev_m:
            overlap = True

    if not business and not geo and not dropped:
        return {"reason": "none", "period": period_end}
    return {
        "period": period_end,
        "business": business, "geo": geo,
        "business_sum_m": bsum, "geo_sum_m": gsum,
        "total_m": round(rev_m, 1) if total_ok else np.nan,
        "share_of_total": total_ok,
        "overlap": overlap,
        "dropped": dropped,
    }
