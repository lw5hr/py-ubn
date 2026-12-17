#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
PDF log-checking report.

Builds a multi-page report from a UBN analysis: contest header, score and error
summary, key findings, operator ranking, per-band results and heatmap, error
rate over the contest, lost multipliers, and the error detail per operator.

The module has no Qt dependency so it can be used (and tested) on its own.

Author: LW5HR
"""

import io
import re
import datetime as dt
from collections import Counter, defaultdict
from typing import Dict, List, Optional

from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    PageBreak, KeepTogether, CondPageBreak,
)

from ..models.band_error_stats import BAND_ORDER
from ..models.qso import unique_qsos

# --------------------------------------------------------------------------
# Palette (reference data-viz palette; first three categorical slots are
# validated as a colorblind-safe set on a white surface)
# --------------------------------------------------------------------------
TEXT = "#191919"
TEXT_2 = "#666666"
RULE = "#d9d9d9"
FILL = "#f4f5f7"
ACCENT = "#257de0"

TYPE_COLORS = {            # error type -> categorical slot (fixed order)
    "NIL": "#257de0",          # slot 1 blue
    "Bad Call": "#f47230",     # slot 2 orange
    "Bad Exchange": "#00b894", # slot 3 aqua
}
TYPE_ORDER = ["NIL", "Bad Call", "Bad Exchange"]

# Sequential blue ramp (light -> dark) for the band heatmap
SEQ_RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1",
            "#338ced", "#2370cd", "#1757ac"]
SEQ_BINS = [1, 2, 3, 4, 5, 6, 8]  # % thresholds between ramp steps
MIN_SAMPLE = 20                    # QSOs below which a band rate is not shaded

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


def _c(hex_color: str) -> colors.Color:
    return colors.HexColor(hex_color)


# --------------------------------------------------------------------------
# UBN file extras (header and results by band)
# --------------------------------------------------------------------------
def read_ubn_header(path: Optional[str]) -> Dict[str, str]:
    """Return Contest, Call, Operators, Category and Processed from the UBN header."""
    header = {}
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
    QSO points and multipliers. The column set differs by contest, but QSO and
    QSO points always come first and the multiplier total last.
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
    result.sort(key=lambda r: BAND_ORDER.index(r["band"]) if r["band"] in BAND_ORDER else 99)
    return result


# --------------------------------------------------------------------------
# Styles
# --------------------------------------------------------------------------
def _styles():
    base = dict(fontName="Helvetica", textColor=_c(TEXT), leading=12, fontSize=9)
    return {
        "title": ParagraphStyle("title", **{**base, "fontName": "Helvetica-Bold",
                                            "fontSize": 20, "leading": 24}),
        "subtitle": ParagraphStyle("subtitle", **{**base, "fontSize": 11, "leading": 14,
                                                  "textColor": _c(TEXT_2)}),
        "h1": ParagraphStyle("h1", **{**base, "fontName": "Helvetica-Bold", "fontSize": 13,
                                      "leading": 16, "spaceBefore": 4, "spaceAfter": 6}),
        "h2": ParagraphStyle("h2", **{**base, "fontName": "Helvetica-Bold", "fontSize": 10.5,
                                      "leading": 13, "spaceBefore": 8, "spaceAfter": 4}),
        "body": ParagraphStyle("body", **base),
        "small": ParagraphStyle("small", **{**base, "fontSize": 7.5, "leading": 9.5,
                                            "textColor": _c(TEXT_2)}),
        "bullet": ParagraphStyle("bullet", **{**base, "leftIndent": 10, "bulletIndent": 0,
                                              "spaceAfter": 3}),
        "kpi_value": ParagraphStyle("kpi_value", **{**base, "fontName": "Helvetica-Bold",
                                                    "fontSize": 17, "leading": 20}),
        "kpi_label": ParagraphStyle("kpi_label", **{**base, "fontSize": 7.5, "leading": 9,
                                                    "textColor": _c(TEXT_2)}),
        "kpi_sub": ParagraphStyle("kpi_sub", **{**base, "fontSize": 7.5, "leading": 9,
                                                "textColor": _c(TEXT_2)}),
        "cell": ParagraphStyle("cell", **{**base, "fontSize": 8, "leading": 9.5}),
        "cell_c": ParagraphStyle("cell_c", **{**base, "fontSize": 8, "leading": 9.5,
                                              "alignment": TA_CENTER}),
    }


def _table_style(numeric_from: int = 1, header_rows: int = 1, total_row: bool = False):
    """Shared look for data tables: light header fill, hairline rules, no grid."""
    cmds = [
        ("FONTNAME", (0, 0), (-1, header_rows - 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 0), (-1, -1), _c(TEXT)),
        ("TEXTCOLOR", (0, 0), (-1, header_rows - 1), _c(TEXT_2)),
        ("BACKGROUND", (0, 0), (-1, header_rows - 1), _c(FILL)),
        ("LINEBELOW", (0, header_rows - 1), (-1, header_rows - 1), 0.75, _c(TEXT_2)),
        ("LINEBELOW", (0, header_rows), (-1, -1), 0.25, _c(RULE)),
        ("ALIGN", (numeric_from, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if total_row:
        cmds += [
            ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ("LINEABOVE", (0, -1), (-1, -1), 0.75, _c(TEXT_2)),
        ]
    return TableStyle(cmds)


# --------------------------------------------------------------------------
# Page decoration: running header/footer with "Page X of Y"
# --------------------------------------------------------------------------
def _numbered_canvas(header_text: str, generated: str):
    class NumberedCanvas(rl_canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_pages = []

        def showPage(self):
            self._saved_pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._saved_pages)
            for state in self._saved_pages:
                self.__dict__.update(state)
                self._decorate(total)
                super().showPage()
            super().save()

        def _decorate(self, total):
            page = self._pageNumber
            self.saveState()
            self.setFont("Helvetica", 7.5)
            self.setFillColor(_c(TEXT_2))
            self.setStrokeColor(_c(RULE))
            self.setLineWidth(0.5)
            # footer
            self.line(MARGIN, 12 * mm, PAGE_W - MARGIN, 12 * mm)
            self.drawString(MARGIN, 8 * mm, f"UBN Checker  ·  generated {generated}")
            self.drawRightString(PAGE_W - MARGIN, 8 * mm, f"Page {page} of {total}")
            # running header (not on the cover page)
            if page > 1:
                self.drawString(MARGIN, PAGE_H - 11 * mm, header_text)
                self.line(MARGIN, PAGE_H - 13 * mm, PAGE_W - MARGIN, PAGE_H - 13 * mm)
            self.restoreState()

    return NumberedCanvas


# --------------------------------------------------------------------------
# Charts (static images, light surface)
# --------------------------------------------------------------------------
def _fig_to_image(fig: Figure, width: float) -> Image:
    buf = io.BytesIO()
    FigureCanvasAgg(fig)
    fig.savefig(buf, format="png", dpi=200, facecolor="white")
    buf.seek(0)
    w_in, h_in = fig.get_size_inches()
    return Image(buf, width=width, height=width * h_in / w_in)


def _style_axes(ax):
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.tick_params(colors=TEXT_2, labelsize=7.5, length=0)
    ax.set_axisbelow(True)


def _operator_chart(op_rows: List[dict], team_rate: float) -> Optional[Image]:
    rows = [r for r in op_rows if r["qsos"] >= MIN_SAMPLE]
    if not rows:
        return None
    rows = sorted(rows, key=lambda r: r["rate"])  # highest ends up on top
    height = 0.42 * len(rows) + 0.9
    fig = Figure(figsize=(6.85, height))
    ax = fig.add_subplot(111)
    _style_axes(ax)
    ax.grid(axis="x", color="#ececec", linewidth=0.6)

    y = range(len(rows))
    left = [0.0] * len(rows)
    for etype in TYPE_ORDER:
        key = {"NIL": "nil", "Bad Call": "bad_call", "Bad Exchange": "bad_exch"}[etype]
        vals = [r[key] / r["qsos"] * 100 for r in rows]
        ax.barh(list(y), vals, left=left, height=0.58, color=TYPE_COLORS[etype],
                edgecolor="white", linewidth=1.2, label=etype)
        left = [l + v for l, v in zip(left, vals)]

    for yi, r in zip(y, rows):
        ax.text(r["rate"] + 0.06, yi, f"{r['rate']:.2f}%", va="center", ha="left",
                fontsize=7.5, color=TEXT)
    ax.axvline(team_rate, color=TEXT_2, linewidth=0.9, linestyle=(0, (3, 2)))
    ax.text(team_rate, len(rows) - 0.35, f" team {team_rate:.2f}%", fontsize=7,
            color=TEXT_2, va="bottom", ha="left")

    ax.set_yticks(list(y))
    ax.set_yticklabels([r["op"] for r in rows], fontsize=8, color=TEXT)
    ax.set_xlim(0, max(r["rate"] for r in rows) * 1.18 + 0.2)
    ax.set_ylim(-0.6, len(rows) - 0.1)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False,
              fontsize=7.5, handlelength=1.2, handleheight=0.9, labelcolor=TEXT)
    fig.tight_layout(pad=0.4)
    return _fig_to_image(fig, CONTENT_W)


def _time_chart(blocks: List[dict], team_rate: float, hours: int) -> Optional[Image]:
    if len(blocks) < 2:
        return None
    fig = Figure(figsize=(6.85, 2.3))
    ax = fig.add_subplot(111)
    _style_axes(ax)
    ax.grid(axis="y", color="#ececec", linewidth=0.6)
    x = list(range(len(blocks)))
    rates = [b["rate"] for b in blocks]
    ax.bar(x, rates, width=0.72, color=ACCENT, edgecolor="white", linewidth=1.2)
    ax.axhline(team_rate, color=TEXT_2, linewidth=0.9, linestyle=(0, (3, 2)))
    from matplotlib.transforms import blended_transform_factory
    ax.text(1.005, team_rate, f"team\n{team_rate:.2f}%", fontsize=7, color=TEXT_2,
            va="center", ha="left", clip_on=False,
            transform=blended_transform_factory(ax.transAxes, ax.transData))
    worst = max(range(len(blocks)), key=lambda i: rates[i])
    ax.text(worst, rates[worst], f"{rates[worst]:.1f}%", ha="center", va="bottom",
            fontsize=7.5, color=TEXT)
    ax.set_xticks(x)
    # "Sat 00Z" -> two lines; show the day only where it changes
    labels, prev_day = [], None
    for b in blocks:
        day, hour = b["label"].split()
        labels.append(f"{hour}\n{day}" if day != prev_day else hour)
        prev_day = day
    ax.set_xticklabels(labels, fontsize=7, color=TEXT_2)
    ax.set_xlim(-0.6, len(blocks) - 0.4)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.set_ylabel(f"Error rate per {hours} h", fontsize=7.5, color=TEXT_2)
    ax.set_ylim(0, max(rates) * 1.2 + 0.2)
    fig.tight_layout(pad=0.4)
    return _fig_to_image(fig, CONTENT_W)


# --------------------------------------------------------------------------
# Data preparation
# --------------------------------------------------------------------------
def _operator_rows(ubn_result) -> List[dict]:
    rows = []
    for op, s in ubn_result.operator_stats.items():
        rows.append(dict(op=op or "(blank)", qsos=s.total_qsos, nil=s.nil_errors,
                         bad_call=s.bad_call_errors, bad_exch=s.bad_exchange_errors,
                         errors=s.total_errors, rate=s.error_percentage, stats=s))
    rows.sort(key=lambda r: (-r["rate"], r["op"]))
    return rows


def _band_matrix(ubn_result):
    """Per operator and band: (errors, qsos). Plus team totals per band."""
    matrix = defaultdict(dict)
    team = defaultdict(lambda: [0, 0])
    for op, s in ubn_result.operator_stats.items():
        for band, bs in s.band_stats.items():
            matrix[op or "(blank)"][band] = (bs.total_errors, bs.total_qsos)
            team[band][0] += bs.total_errors
            team[band][1] += bs.total_qsos
    bands = sorted([b for b, (_, q) in team.items() if q > 0],
                   key=lambda b: BAND_ORDER.index(b) if b in BAND_ORDER else 99)
    return matrix, team, bands


def _time_blocks(qsos, error_qsos, hours: int = 3) -> List[dict]:
    uq = unique_qsos(qsos)
    if not uq:
        return []
    start = dt.datetime.combine(uq[0].date, uq[0].time).replace(minute=0, second=0)
    start = start.replace(hour=start.hour - start.hour % hours)
    qso_count, err_count = Counter(), Counter()
    for q in uq:
        idx = int((dt.datetime.combine(q.date, q.time) - start).total_seconds() // (hours * 3600))
        qso_count[idx] += 1
    for e in error_qsos:
        try:
            t = dt.datetime.strptime(f"{e.date} {e.time}", "%Y-%m-%d %H%M")
        except ValueError:
            continue
        err_count[int((t - start).total_seconds() // (hours * 3600))] += 1
    blocks = []
    for idx in range(0, max(qso_count) + 1):
        n = qso_count.get(idx, 0)
        block_start = start + dt.timedelta(hours=idx * hours)
        if n < MIN_SAMPLE:
            continue
        blocks.append(dict(label=block_start.strftime("%a %H") + "Z", qsos=n,
                           errors=err_count.get(idx, 0),
                           rate=err_count.get(idx, 0) / n * 100))
    return blocks


def _heat_color(rate: float) -> str:
    step = sum(1 for b in SEQ_BINS if rate >= b)
    return SEQ_RAMP[step]


# --------------------------------------------------------------------------
# Sections
# --------------------------------------------------------------------------
def _kpi_cards(st, summary, team_rate, total_errors):
    def card(value, label, sub=""):
        return [Paragraph(label.upper(), st["kpi_label"]),
                Paragraph(value, st["kpi_value"]),
                Paragraph(sub, st["kpi_sub"])]

    raw_s, fin_s = summary.raw_score, summary.final_score
    score_red = (raw_s - fin_s) / raw_s * 100 if raw_s else 0
    cards = [
        card(f"{fin_s:,}" if fin_s else "-", "Final score",
             f"raw {raw_s:,}  ·  -{score_red:.1f}%" if raw_s else ""),
        card(f"{summary.final_qso:,}" if summary.final_qso else "-", "Final QSOs",
             f"raw {summary.raw_qso:,}  ·  -{summary.raw_qso - summary.final_qso:,}"
             if summary.raw_qso else ""),
        card(f"{team_rate:.2f}%", "Error rate", f"{total_errors} errors"),
        card(f"{summary.final_mults:,}" if summary.final_mults else "-", "Final mults",
             f"raw {summary.raw_mults:,}  ·  -{summary.raw_mults - summary.final_mults}"
             if summary.raw_mults else ""),
    ]
    gap = 4 * mm
    w = (CONTENT_W - 3 * gap) / 4
    data = [[cards[0], "", cards[1], "", cards[2], "", cards[3]]]
    t = Table(data, colWidths=[w, gap, w, gap, w, gap, w])
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
             ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]
    for col in (0, 2, 4, 6):
        style += [("BACKGROUND", (col, 0), (col, 0), _c(FILL)),
                  ("LINEABOVE", (col, 0), (col, 0), 2, _c(ACCENT))]
    t.setStyle(TableStyle(style))
    return t


def _error_mix_table(summary, ubn_result):
    raw = summary.raw_qso or 1
    rows = [["Error type", "Count", "% of raw QSOs", "What it means"]]
    meanings = {
        "NIL": "Not in the other station's log",
        "Bad Call": "Call copied incorrectly (removed with penalty)",
        "Bad Exchange": "Exchange copied incorrectly",
    }
    counts = {"NIL": summary.not_in_log, "Bad Call": summary.incorrect_calls,
              "Bad Exchange": summary.incorrect_exchanges}
    for etype in TYPE_ORDER:
        rows.append([etype, f"{counts[etype]}", f"{counts[etype] / raw * 100:.2f}%",
                     meanings[etype]])
    rows.append(["Dupes removed", f"{summary.duplicates_removed}",
                 f"{summary.duplicates_removed / raw * 100:.2f}%", "Not counted as errors"])
    rows.append(["Unique calls", f"{summary.calls_unique}",
                 f"{summary.calls_unique / raw * 100:.2f}%",
                 "Only in this log; kept, not removed"])
    t = Table(rows, colWidths=[32 * mm, 18 * mm, 26 * mm, CONTENT_W - 76 * mm])
    style = _table_style(numeric_from=1)
    style.add("ALIGN", (3, 0), (3, -1), "LEFT")
    for i, etype in enumerate(TYPE_ORDER, start=1):
        # colored key beside the label carries the identity used in the charts
        style.add("LINEBEFORE", (0, i), (0, i), 3, _c(TYPE_COLORS[etype]))
    style.add("TEXTCOLOR", (0, 4), (-1, 5), _c(TEXT_2))
    t.setStyle(style)
    return t


def _findings(op_rows, team_rate, matrix, team_band, bands, blocks, summary,
              ubn_result, header_ops):
    items = []
    total_err = summary.not_in_log + summary.incorrect_calls + summary.incorrect_exchanges
    counts = {"NIL": summary.not_in_log, "Bad Call": summary.incorrect_calls,
              "Bad Exchange": summary.incorrect_exchanges}
    if total_err:
        main = max(counts, key=counts.get)
        items.append(f"<b>{main}</b> is the most frequent error type: {counts[main]} of "
                     f"{total_err} errors ({counts[main] / total_err * 100:.0f}%).")
    if summary.raw_score and summary.final_score:
        red = (summary.raw_score - summary.final_score) / summary.raw_score * 100
        items.append(f"Log checking reduced the score by <b>{red:.1f}%</b> "
                     f"({summary.raw_score - summary.final_score:,} points).")

    ranked = [r for r in op_rows if r["qsos"] >= MIN_SAMPLE]
    if len(ranked) >= 2:
        hi, lo = ranked[0], ranked[-1]
        items.append(f"Highest operator error rate: <b>{hi['op']}</b> with "
                     f"{hi['rate']:.2f}% ({hi['rate'] - team_rate:+.2f} points vs. team). "
                     f"Lowest: <b>{lo['op']}</b> with {lo['rate']:.2f}%.")

    band_rates = {b: e / q * 100 for b, (e, q) in team_band.items() if q >= MIN_SAMPLE}
    if band_rates:
        worst_band = max(band_rates, key=band_rates.get)
        e, q = team_band[worst_band]
        items.append(f"Team error rate is highest on <b>{worst_band}</b>: "
                     f"{band_rates[worst_band]:.2f}% ({e} errors in {q} QSOs).")

    cells = [(op, b, e, q) for op, d in matrix.items() for b, (e, q) in d.items()
             if q >= MIN_SAMPLE and e > 0]
    if cells:
        op, b, e, q = max(cells, key=lambda c: c[2] / c[3])
        items.append(f"Weakest operator-band combination: <b>{op} on {b}</b>, "
                     f"{e / q * 100:.1f}% ({e} errors in {q} QSOs).")

    if blocks:
        worst = max(blocks, key=lambda b: b["rate"])
        items.append(f"Worst time block: <b>{worst['label']}</b> with {worst['rate']:.1f}% "
                     f"({worst['errors']} errors in {worst['qsos']} QSOs).")

    if ubn_result.lost_multipliers:
        n = len(ubn_result.lost_multipliers)
        items.append(f"<b>{n}</b> multiplier{'s' if n != 1 else ''} lost because of errors "
                     f"(see Lost multipliers).")

    if header_ops:
        extra = [(r["op"], r["qsos"]) for r in op_rows if r["op"] not in header_ops]
        if extra:
            txt = ", ".join(f"{op} ({n} QSOs)" for op, n in extra)
            items.append(f"Data check: the ADIF has QSOs under operator names not listed "
                         f"in the UBN report: {txt}.")
    return items


def _operator_table(op_rows, team_rate, st):
    head = ["#", "Operator", "QSOs", "NIL", "Bad Call", "Bad Exch.", "Errors",
            "Error %", "vs. team"]
    data = [head]
    rank = 0
    for r in op_rows:
        ranked = r["qsos"] >= MIN_SAMPLE
        rank += 1 if ranked else 0
        data.append([str(rank) if ranked else "", r["op"], f"{r['qsos']:,}", r["nil"],
                     r["bad_call"], r["bad_exch"], r["errors"], f"{r['rate']:.2f}%",
                     f"{r['rate'] - team_rate:+.2f}" if ranked else ""])
    tq = sum(r["qsos"] for r in op_rows)
    data.append(["", "Team", f"{tq:,}", sum(r["nil"] for r in op_rows),
                 sum(r["bad_call"] for r in op_rows), sum(r["bad_exch"] for r in op_rows),
                 sum(r["errors"] for r in op_rows), f"{team_rate:.2f}%", ""])
    widths = [8 * mm, 30 * mm, 20 * mm, 16 * mm, 18 * mm, 20 * mm, 18 * mm, 20 * mm]
    widths.append(CONTENT_W - sum(widths))
    t = Table(data, colWidths=widths, repeatRows=1)
    style = _table_style(numeric_from=2, total_row=True)
    style.add("ALIGN", (0, 0), (0, -1), "CENTER")
    style.add("FONTNAME", (7, 1), (7, -1), "Helvetica-Bold")
    for i, r in enumerate(op_rows, start=1):
        if r["qsos"] < MIN_SAMPLE:
            style.add("TEXTCOLOR", (0, i), (-1, i), _c(TEXT_2))
    t.setStyle(style)
    return t


def _band_results_table(band_rows):
    head = ["Band", "Raw QSOs", "Final QSOs", "QSOs lost", "Loss %", "Raw mults",
            "Final mults", "Mults lost"]
    data = [head]
    tot = Counter()
    for r in band_rows:
        lost = r["raw_qso"] - r["final_qso"]
        mlost = r["raw_mult"] - r["final_mult"]
        data.append([r["band"], f"{r['raw_qso']:,}", f"{r['final_qso']:,}", lost,
                     f"{lost / r['raw_qso'] * 100:.2f}%", r["raw_mult"], r["final_mult"], mlost])
        for k in ("raw_qso", "final_qso", "raw_mult", "final_mult"):
            tot[k] += r[k]
    lost = tot["raw_qso"] - tot["final_qso"]
    data.append(["All", f"{tot['raw_qso']:,}", f"{tot['final_qso']:,}", lost,
                 f"{lost / tot['raw_qso'] * 100:.2f}%" if tot["raw_qso"] else "-",
                 tot["raw_mult"], tot["final_mult"], tot["raw_mult"] - tot["final_mult"]])
    w = CONTENT_W / 8
    t = Table(data, colWidths=[w] * 8, repeatRows=1)
    t.setStyle(_table_style(numeric_from=1, total_row=True))
    return t


def _heatmap_table(op_rows, matrix, team_band, bands, st):
    ops = [r["op"] for r in op_rows if r["qsos"] >= MIN_SAMPLE]
    head = ["Operator"] + bands + ["All"]
    data = [head]
    style = _table_style(numeric_from=1, total_row=True)
    style.add("ALIGN", (1, 0), (-1, -1), "CENTER")

    def cell(e, q, row, col, shade=True):
        if not q:
            return "-"
        rate = e / q * 100
        txt = f"<b>{rate:.1f}%</b><br/><font size=6.5>{e}/{q}</font>"
        if shade and q >= MIN_SAMPLE:
            color = _heat_color(rate)
            style.add("BACKGROUND", (col, row), (col, row), _c(color))
            ink = "#ffffff" if SEQ_RAMP.index(color) >= 5 else TEXT
        else:
            ink = TEXT_2
        return Paragraph(f'<font color="{ink}">{txt}</font>', st["cell_c"])

    by_op = {r["op"]: r for r in op_rows}
    for ri, op in enumerate(ops, start=1):
        row = [op]
        for ci, b in enumerate(bands, start=1):
            e, q = matrix.get(op, {}).get(b, (0, 0))
            row.append(cell(e, q, ri, ci))
        r = by_op[op]
        row.append(cell(r["errors"], r["qsos"], ri, len(bands) + 1, shade=False))
        data.append(row)
    team_row = ["Team"]
    te = tq = 0
    for ci, b in enumerate(bands, start=1):
        e, q = team_band[b]
        te, tq = te + e, tq + q
        team_row.append(cell(e, q, len(ops) + 1, ci, shade=False))
    team_row.append(cell(te, tq, len(ops) + 1, len(bands) + 1, shade=False))
    data.append(team_row)

    first = 30 * mm
    w = (CONTENT_W - first) / (len(bands) + 1)
    t = Table(data, colWidths=[first] + [w] * (len(bands) + 1), repeatRows=1)
    style.add("LINEBEFORE", (len(bands) + 1, 0), (len(bands) + 1, -1), 0.75, _c(TEXT_2))
    style.add("LINEBELOW", (0, 1), (-1, -1), 0.6, colors.white)  # gap between cells
    style.add("LINEAFTER", (1, 1), (len(bands), -2), 0.6, colors.white)
    t.setStyle(style)
    return t


def _heat_legend(st):
    labels = ["< 1%"] + [f"{a}-{b}%" for a, b in zip(SEQ_BINS, SEQ_BINS[1:])] + [f">= {SEQ_BINS[-1]}%"]
    data = [labels]
    t = Table(data, colWidths=[16 * mm] * len(labels), rowHeights=[5 * mm])
    style = [("FONTSIZE", (0, 0), (-1, -1), 6.5), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 1),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]
    for i, color in enumerate(SEQ_RAMP):
        style.append(("BACKGROUND", (i, 0), (i, 0), _c(color)))
        style.append(("TEXTCOLOR", (i, 0), (i, 0),
                      colors.white if i >= 5 else _c(TEXT)))
    t.setStyle(TableStyle(style))
    t.hAlign = "LEFT"
    return t


def _station_table(qsos, ubn_result):
    """Run vs Inband error rates, only when the log has both kinds."""
    def kind(sid):
        sid = (sid or "").upper()
        return "Inband" if sid.startswith("INBAND") else "Run" if sid.startswith("RUN") else ""

    q_count = Counter(kind(q.station_id) for q in unique_qsos(qsos))
    e_count = Counter(e.station for e in ubn_result.error_qsos)
    if not (q_count.get("Run") and q_count.get("Inband")):
        return None
    data = [["Station", "QSOs", "Errors", "Error %"]]
    for k in ("Run", "Inband"):
        data.append([k, f"{q_count[k]:,}", e_count.get(k, 0),
                     f"{e_count.get(k, 0) / q_count[k] * 100:.2f}%"])
    t = Table(data, colWidths=[40 * mm, 30 * mm, 30 * mm, 30 * mm])
    t.setStyle(_table_style(numeric_from=1))
    t.hAlign = "LEFT"
    return t


def _lost_mults_table(lost):
    data = [["UTC", "Band", "Operator", "Logged", "Correct", "Reason"]]
    for m in sorted(lost, key=lambda m: (m.date, m.time)):
        data.append([f"{m.date} {m.time}", m.band, m.operator or "-", m.logged_call,
                     m.correct_call or "-", m.reason])
    widths = [30 * mm, 16 * mm, 24 * mm, 26 * mm, 26 * mm]
    widths.append(CONTENT_W - sum(widths))
    t = Table(data, colWidths=widths, repeatRows=1)
    style = _table_style(numeric_from=99)
    t.setStyle(style)
    return t


def _error_detail_tables(ubn_result, st):
    flow = []
    by_op = defaultdict(list)
    for e in ubn_result.error_qsos:
        by_op[e.operator or "(blank)"].append(e)
    for op in sorted(by_op):
        errs = sorted(by_op[op], key=lambda e: (e.date, e.time))
        counts = Counter(e.error_type for e in errs)
        mix = "  ·  ".join(f"{t} {counts[t]}" for t in TYPE_ORDER if counts.get(t))
        data = [["UTC", "Band", "Type", "Logged call", "Exch.", "Correct", "Station"]]
        for e in errs:
            data.append([f"{e.date} {e.time}", e.band, e.error_type, e.call, e.exchange,
                         e.correct or "-", e.station or "-"])
        widths = [30 * mm, 15 * mm, 26 * mm, 28 * mm, 18 * mm, 28 * mm]
        widths.append(CONTENT_W - sum(widths))
        t = Table(data, colWidths=widths, repeatRows=1)
        style = _table_style(numeric_from=99)
        for i, e in enumerate(errs, start=1):
            color = TYPE_COLORS.get(e.error_type)
            if color:
                style.add("LINEBEFORE", (2, i), (2, i), 2.5, _c(color))
        t.setStyle(style)
        heading = Paragraph(f"{op}  <font size=8 color='{TEXT_2}'>{len(errs)} errors  ·  "
                            f"{mix}</font>", st["h2"])
        flow.append(CondPageBreak(40 * mm))
        flow.append(heading)
        flow.append(t)
    return flow


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def build_pdf_report(output_path: str, ubn_result, ubn_summary, qsos,
                     ubn_path: Optional[str] = None, adif_path: Optional[str] = None) -> None:
    """
    Write the log-checking report to output_path.

    Args:
        output_path: Destination PDF file
        ubn_result: UbnResult after the controller fixed QSO counts and computed percentages
        ubn_summary: UbnSummary parsed from the UBN file
        qsos: QSOs from the ADIF file
        ubn_path: Path of the UBN file (for the header and results by band)
        adif_path: Path of the ADIF file (shown in the report)
    """
    import os

    st = _styles()
    header = read_ubn_header(ubn_path)
    band_rows = read_band_results(ubn_path)
    call = header.get("call", "")
    contest = header.get("contest", "Contest")
    generated = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    op_rows = _operator_rows(ubn_result)
    total_qsos = sum(r["qsos"] for r in op_rows)
    total_errors = sum(r["errors"] for r in op_rows)
    team_rate = total_errors / total_qsos * 100 if total_qsos else 0.0
    matrix, team_band, bands = _band_matrix(ubn_result)
    blocks = _time_blocks(qsos, ubn_result.error_qsos, hours=3)
    header_ops = set(header.get("operators", "").split())

    title = f"{call}  ·  {contest}" if call else contest
    doc = SimpleDocTemplate(
        output_path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=17 * mm,
        title=f"Log checking report - {title}", author="UBN Checker",
    )
    flow = []

    # ---- Page 1: overview -------------------------------------------------
    flow.append(Paragraph("LOG CHECKING REPORT", st["kpi_label"]))
    flow.append(Spacer(1, 2))
    flow.append(Paragraph(title, st["title"]))
    meta = []
    if header.get("category"):
        meta.append(header["category"])
    if header.get("processed"):
        meta.append(f"UBN processed {header['processed']}")
    if meta:
        flow.append(Paragraph("  ·  ".join(meta), st["subtitle"]))
    flow.append(Spacer(1, 4))
    ops_line = header.get("operators") or ", ".join(r["op"] for r in op_rows)
    files = "  ·  ".join(os.path.basename(p) for p in (adif_path, ubn_path) if p)
    flow.append(Paragraph(f"<b>Operators:</b> {ops_line}", st["body"]))
    if files:
        flow.append(Paragraph(f"<b>Files:</b> {files}", st["small"]))
    flow.append(Spacer(1, 10))

    flow.append(_kpi_cards(st, ubn_summary, team_rate, total_errors))
    flow.append(Spacer(1, 12))

    flow.append(Paragraph("Key findings", st["h1"]))
    for item in _findings(op_rows, team_rate, matrix, team_band, bands, blocks,
                          ubn_summary, ubn_result, header_ops):
        flow.append(Paragraph(item, st["bullet"], bulletText="•"))
    flow.append(Spacer(1, 8))

    flow.append(Paragraph("Errors by type", st["h1"]))
    flow.append(_error_mix_table(ubn_summary, ubn_result))
    flow.append(Spacer(1, 4))
    flow.append(Paragraph(
        f"Error rate = (NIL + Bad Call + Bad Exchange) / raw QSOs. Operator figures use QSOs "
        f"without dupes ({total_qsos:,} in the ADIF; the UBN reports {ubn_summary.raw_qso:,} "
        f"raw QSOs).", st["small"]))

    # ---- Page 2: operators --------------------------------------------------
    flow.append(PageBreak())
    flow.append(Paragraph("Operators", st["h1"]))
    flow.append(Paragraph("Ranked by error rate. Each operator's rate is their errors divided "
                          "by their own QSOs (dupes excluded).", st["small"]))
    flow.append(Spacer(1, 6))
    flow.append(_operator_table(op_rows, team_rate, st))
    if any(r["qsos"] < MIN_SAMPLE for r in op_rows):
        flow.append(Spacer(1, 3))
        flow.append(Paragraph(f"Grey rows: fewer than {MIN_SAMPLE} QSOs, not ranked.",
                              st["small"]))
    chart = _operator_chart(op_rows, team_rate)
    if chart:
        flow.append(Spacer(1, 10))
        flow.append(Paragraph("Error rate by operator and type", st["h2"]))
        flow.append(chart)

    station = _station_table(qsos, ubn_result)
    if station:
        flow.append(Paragraph("Run vs. Inband", st["h2"]))
        flow.append(station)

    # ---- Page 3: bands and time --------------------------------------------
    flow.append(PageBreak())
    flow.append(Paragraph("Bands", st["h1"]))
    if band_rows:
        flow.append(Paragraph("Results by band (from the UBN report)", st["h2"]))
        flow.append(_band_results_table(band_rows))
        flow.append(Spacer(1, 8))
    if bands:
        flow.append(KeepTogether([
            Paragraph("Error rate by operator and band", st["h2"]),
            Paragraph(f"Each cell: errors on the band / the operator's QSOs on that band. "
                      f"Cells with fewer than {MIN_SAMPLE} QSOs are not shaded.", st["small"]),
            Spacer(1, 4),
            _heatmap_table(op_rows, matrix, team_band, bands, st),
            Spacer(1, 4),
            _heat_legend(st),
        ]))
    time_chart = _time_chart(blocks, team_rate, 3)
    if time_chart:
        flow.append(Spacer(1, 8))
        flow.append(KeepTogether([
            Paragraph("Error rate over the contest", st["h2"]),
            Paragraph(f"Team error rate in 3-hour blocks (UTC). Blocks with fewer than "
                      f"{MIN_SAMPLE} QSOs are left out.", st["small"]),
            Spacer(1, 4),
            time_chart,
        ]))

    # ---- Lost multipliers --------------------------------------------------
    if ubn_result.lost_multipliers:
        flow.append(Spacer(1, 8))
        flow.append(CondPageBreak(50 * mm))
        flow.append(Paragraph("Lost multipliers", st["h1"]))
        flow.append(_lost_mults_table(ubn_result.lost_multipliers))

    # ---- Appendix: error detail --------------------------------------------
    if ubn_result.error_qsos:
        flow.append(PageBreak())
        flow.append(Paragraph("Appendix: errors by operator", st["h1"]))
        flow.append(Paragraph("Every NIL, Bad Call and Bad Exchange from the UBN report, "
                              "matched to the operator who made the QSO.", st["small"]))
        flow.extend(_error_detail_tables(ubn_result, st))

    doc.build(flow, canvasmaker=_numbered_canvas(f"{title}  ·  Log checking report",
                                                 generated))
