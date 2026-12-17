#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Analysis shared by the app and the PDF report.

Everything here is plain Python (no Qt): it turns a UbnResult, its UbnSummary
and the ADIF QSOs into the figures, rankings and findings that both the
interface and the report show, so the two always agree.

Author: LW5HR
"""

import re
import datetime as dt
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from ..models.band_error_stats import BAND_ORDER
from ..models.qso import unique_qsos

TYPE_ORDER = ["NIL", "Bad Call", "Bad Exchange"]
MIN_SAMPLE = 20      # QSOs below which a rate is not ranked or shaded
BLOCK_HOURS = 3      # size of the time blocks for the timeline


def band_key(band: str) -> int:
    return BAND_ORDER.index(band) if band in BAND_ORDER else 99


# --------------------------------------------------------------------------
# UBN file extras (header and results by band)
# --------------------------------------------------------------------------
def read_ubn_header(path: Optional[str]) -> Dict[str, str]:
    """Return contest, call, operators, category and processed from the UBN header."""
    header: Dict[str, str] = {}
    if not path:
        return header
    pattern = re.compile(r"^\s*(Contest|Call|Operators|Category|Processed):\s*(.+?)\s*$")
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            for i, line in enumerate(fh):
                if i > 30:
                    break
                m = pattern.match(line)
                if m:
                    header[m.group(1).lower()] = m.group(2)
    except OSError:
        pass
    return header


def read_band_results(path: Optional[str]) -> List[dict]:
    """
    Parse the "Results By Band" section: one dict per band with raw/final QSOs,
    QSO points and multipliers. The columns differ by contest, but QSO and QSO
    points always come first and the multiplier total last.
    """
    rows: Dict[str, dict] = {}
    if not path:
        return []
    line_re = re.compile(r"^\s*(Raw|Final)\s+(\d+M)\s+([\d\s]+)$", re.IGNORECASE)
    in_section = False
    try:
        with open(path, encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                if "Results By Band" in line:
                    in_section = True
                    continue
                if in_section and line.strip().startswith("****"):
                    break
                if not in_section:
                    continue
                m = line_re.match(line)
                if not m:
                    continue
                kind, band, nums = m.group(1).lower(), m.group(2).upper(), m.group(3).split()
                if len(nums) < 3:
                    continue
                row = rows.setdefault(band, {"band": band})
                row[f"{kind}_qso"] = int(nums[0])
                row[f"{kind}_qpts"] = int(nums[1])
                row[f"{kind}_mult"] = int(nums[-1])
    except OSError:
        return []
    result = [r for r in rows.values() if r.get("raw_qso", 0) > 0 and "final_qso" in r]
    result.sort(key=lambda r: band_key(r["band"]))
    return result


# --------------------------------------------------------------------------
# Busted-call patterns
# --------------------------------------------------------------------------
CALL_PATTERNS = {
    "substitution": "one character changed",
    "transposition": "two characters swapped",
    "omission": "one character missing",
    "addition": "one extra character",
    "other": "several changes",
}


def classify_bust(logged: str, correct: str) -> str:
    """Classify how a logged call differs from the correct one."""
    a, b = logged.upper(), correct.upper()
    if len(a) == len(b):
        diffs = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        if len(diffs) == 1:
            return "substitution"
        if len(diffs) == 2 and diffs[1] == diffs[0] + 1 \
                and a[diffs[0]] == b[diffs[1]] and a[diffs[1]] == b[diffs[0]]:
            return "transposition"
    elif len(a) == len(b) - 1:
        if any(b[:i] + b[i + 1:] == a for i in range(len(b))):
            return "omission"
    elif len(a) == len(b) + 1:
        if any(a[:i] + a[i + 1:] == b for i in range(len(a))):
            return "addition"
    return "other"


# --------------------------------------------------------------------------
# Result structures
# --------------------------------------------------------------------------
@dataclass
class OperatorRow:
    op: str
    qsos: int
    nil: int
    bad_call: int
    bad_exch: int
    errors: int
    rate: float
    vs_team: float = 0.0
    rank: Optional[int] = None          # None when below MIN_SAMPLE

    @property
    def ranked(self) -> bool:
        return self.rank is not None


@dataclass
class Coaching:
    """Per-operator notes for the Insights view (rule-based, not AI)."""
    op: str
    main_error: str
    main_error_share: float
    weakest_band: str
    weakest_band_rate: float
    bust_patterns: List[Tuple[str, int]]
    suggestions: List[str]


@dataclass
class Analysis:
    header: Dict[str, str]
    band_rows: List[dict]
    operators: List[OperatorRow]
    total_qsos: int
    total_errors: int
    team_rate: float
    type_counts: Dict[str, int]
    matrix: Dict[str, Dict[str, Tuple[int, int]]]       # op -> band -> (errors, qsos)
    team_band: Dict[str, Tuple[int, int]]               # band -> (errors, qsos)
    bands: List[str]
    blocks: List[dict]
    findings: List[str]
    coaching: Dict[str, Coaching] = field(default_factory=dict)

    @property
    def title(self) -> str:
        call, contest = self.header.get("call", ""), self.header.get("contest", "")
        return f"{call} · {contest}" if call and contest else (contest or call or "")


# --------------------------------------------------------------------------
# Computation
# --------------------------------------------------------------------------
def _operator_rows(ubn_result) -> Tuple[List[OperatorRow], int, int, float]:
    rows = []
    for op, s in ubn_result.operator_stats.items():
        rows.append(OperatorRow(op=op or "(blank)", qsos=s.total_qsos, nil=s.nil_errors,
                                bad_call=s.bad_call_errors, bad_exch=s.bad_exchange_errors,
                                errors=s.total_errors, rate=s.error_percentage))
    total_qsos = sum(r.qsos for r in rows)
    total_errors = sum(r.errors for r in rows)
    team_rate = total_errors / total_qsos * 100 if total_qsos else 0.0
    rows.sort(key=lambda r: (-r.rate, r.op))
    rank = 0
    for r in rows:
        r.vs_team = r.rate - team_rate
        if r.qsos >= MIN_SAMPLE:
            rank += 1
            r.rank = rank
    return rows, total_qsos, total_errors, team_rate


def _band_matrix(ubn_result):
    matrix: Dict[str, Dict[str, Tuple[int, int]]] = defaultdict(dict)
    team = defaultdict(lambda: [0, 0])
    for op, s in ubn_result.operator_stats.items():
        for band, bs in s.band_stats.items():
            matrix[op or "(blank)"][band] = (bs.total_errors, bs.total_qsos)
            team[band][0] += bs.total_errors
            team[band][1] += bs.total_qsos
    bands = sorted([b for b, (_, q) in team.items() if q > 0], key=band_key)
    return dict(matrix), {b: tuple(v) for b, v in team.items()}, bands


def time_blocks(qsos, error_qsos, hours: int = BLOCK_HOURS) -> List[dict]:
    """Team QSOs, errors and error rate per block of `hours` (UTC)."""
    uq = unique_qsos(qsos)
    if not uq:
        return []
    start = dt.datetime.combine(uq[0].date, uq[0].time).replace(minute=0, second=0)
    start = start.replace(hour=start.hour - start.hour % hours)
    span = hours * 3600
    qso_count, err_count = Counter(), Counter()
    for q in uq:
        qso_count[int((dt.datetime.combine(q.date, q.time) - start).total_seconds() // span)] += 1
    for e in error_qsos:
        try:
            t = dt.datetime.strptime(f"{e.date} {e.time}", "%Y-%m-%d %H%M")
        except ValueError:
            continue
        err_count[int((t - start).total_seconds() // span)] += 1
    blocks = []
    for idx in range(0, max(qso_count) + 1):
        n = qso_count.get(idx, 0)
        if n < MIN_SAMPLE:
            continue
        block_start = start + dt.timedelta(hours=idx * hours)
        blocks.append(dict(start=block_start, label=block_start.strftime("%a %H") + "Z",
                           qsos=n, errors=err_count.get(idx, 0),
                           rate=err_count.get(idx, 0) / n * 100))
    return blocks


def _findings(a: "Analysis", summary, lost_count: int) -> List[str]:
    items = []
    total_err = sum(a.type_counts.values())
    if total_err:
        main = max(a.type_counts, key=a.type_counts.get)
        items.append(f"<b>{main}</b> is the most frequent error type: {a.type_counts[main]} of "
                     f"{total_err} errors ({a.type_counts[main] / total_err * 100:.0f}%).")
    if summary and summary.raw_score and summary.final_score:
        red = (summary.raw_score - summary.final_score) / summary.raw_score * 100
        items.append(f"Log checking reduced the score by <b>{red:.1f}%</b> "
                     f"({summary.raw_score - summary.final_score:,} points).")
    ranked = [r for r in a.operators if r.ranked]
    if len(ranked) >= 2:
        hi, lo = ranked[0], ranked[-1]
        items.append(f"Highest operator error rate: <b>{hi.op}</b> with {hi.rate:.2f}% "
                     f"({hi.vs_team:+.2f} points vs. team). Lowest: <b>{lo.op}</b> with "
                     f"{lo.rate:.2f}%.")
    band_rates = {b: e / q * 100 for b, (e, q) in a.team_band.items() if q >= MIN_SAMPLE}
    if band_rates:
        wb = max(band_rates, key=band_rates.get)
        e, q = a.team_band[wb]
        items.append(f"Team error rate is highest on <b>{wb}</b>: {band_rates[wb]:.2f}% "
                     f"({e} errors in {q} QSOs).")
    cells = [(op, b, e, q) for op, d in a.matrix.items() for b, (e, q) in d.items()
             if q >= MIN_SAMPLE and e > 0]
    if cells:
        op, b, e, q = max(cells, key=lambda c: c[2] / c[3])
        items.append(f"Weakest operator-band combination: <b>{op} on {b}</b>, "
                     f"{e / q * 100:.1f}% ({e} errors in {q} QSOs).")
    if a.blocks:
        w = max(a.blocks, key=lambda b: b["rate"])
        items.append(f"Worst time block: <b>{w['label']}</b> with {w['rate']:.1f}% "
                     f"({w['errors']} errors in {w['qsos']} QSOs).")
    if lost_count:
        items.append(f"<b>{lost_count}</b> multiplier{'s' if lost_count != 1 else ''} "
                     f"lost because of errors.")
    listed = set(a.header.get("operators", "").split())
    if listed:
        extra = [(r.op, r.qsos) for r in a.operators if r.op not in listed]
        if extra:
            txt = ", ".join(f"{op} ({n} QSOs)" for op, n in extra)
            items.append(f"Data check: the ADIF has QSOs under operator names not listed "
                         f"in the UBN report: {txt}.")
    return items


def _coaching(a: "Analysis", error_qsos) -> Dict[str, Coaching]:
    busts = defaultdict(Counter)
    for e in error_qsos:
        if e.error_type == "Bad Call" and e.correct:
            busts[e.operator or "(blank)"][classify_bust(e.call, e.correct)] += 1

    result = {}
    for r in a.operators:
        counts = {"NIL": r.nil, "Bad Call": r.bad_call, "Bad Exchange": r.bad_exch}
        main = max(TYPE_ORDER, key=lambda t: counts[t]) if r.errors else "-"
        share = counts[main] / r.errors * 100 if r.errors else 0.0

        band_rates = [(b, e / q * 100) for b, (e, q) in a.matrix.get(r.op, {}).items()
                      if q >= MIN_SAMPLE]
        wb, wr = max(band_rates, key=lambda x: x[1]) if band_rates else ("-", 0.0)
        patterns = busts[r.op].most_common()

        tips = []
        if not r.ranked:
            tips.append(f"Too few QSOs ({r.qsos}) to compare with the team.")
        else:
            if r.vs_team >= 1.0:
                tips.append(f"Error rate {r.vs_team:.1f} points above the team average.")
            elif r.vs_team <= -0.5:
                tips.append("Below the team average: good accuracy.")
            if main == "Bad Call" and share >= 50:
                tip = "Most errors are busted calls"
                if patterns:
                    p, n = patterns[0]
                    tip += f", usually {CALL_PATTERNS[p]} ({n} of {sum(busts[r.op].values())})"
                tips.append(tip + ". Ask for a repeat when a call is unfamiliar.")
            elif main == "Bad Exchange" and share >= 50:
                tips.append("Most errors are in the exchange. Confirm it before logging.")
            elif main == "NIL" and share >= 40:
                tips.append("Many NILs: the other station did not log the QSO. "
                            "Make sure the QSO is complete before moving on.")
            if wb != "-" and r.rate > 0 and wr >= 2 * r.rate and wr - r.rate >= 2:
                tips.append(f"Error rate on {wb} ({wr:.1f}%) is well above "
                            f"your average ({r.rate:.1f}%).")
        result[r.op] = Coaching(op=r.op, main_error=main, main_error_share=share,
                                weakest_band=wb, weakest_band_rate=wr,
                                bust_patterns=patterns, suggestions=tips)
    return result


def analyze(ubn_result, ubn_summary, qsos, ubn_path: Optional[str] = None) -> Analysis:
    """Compute everything the app and the PDF report show."""
    operators, total_qsos, total_errors, team_rate = _operator_rows(ubn_result)
    matrix, team_band, bands = _band_matrix(ubn_result)
    type_counts = {
        "NIL": sum(r.nil for r in operators),
        "Bad Call": sum(r.bad_call for r in operators),
        "Bad Exchange": sum(r.bad_exch for r in operators),
    }
    a = Analysis(
        header=read_ubn_header(ubn_path), band_rows=read_band_results(ubn_path),
        operators=operators, total_qsos=total_qsos, total_errors=total_errors,
        team_rate=team_rate, type_counts=type_counts, matrix=matrix,
        team_band=team_band, bands=bands,
        blocks=time_blocks(qsos, ubn_result.error_qsos), findings=[],
    )
    a.findings = _findings(a, ubn_summary, len(ubn_result.lost_multipliers))
    a.coaching = _coaching(a, ubn_result.error_qsos)
    return a
