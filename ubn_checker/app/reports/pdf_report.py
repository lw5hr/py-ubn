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
import datetime as dt
from collections import Counter, defaultdict
from typing import Optional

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

from ..models.qso import unique_qsos
from . import charts
from .charts import LIGHT
from .insights import Analysis, TYPE_ORDER, MIN_SAMPLE, analyze

# --------------------------------------------------------------------------
# Palette (reference data-viz palette; first three categorical slots are
# validated as a colorblind-safe set on a white surface)
# --------------------------------------------------------------------------
TEXT = "#191919"
TEXT_2 = "#666666"
RULE = "#d9d9d9"
FILL = "#f4f5f7"
ACCENT = "#257de0"

TYPE_COLORS = LIGHT.type_colors


PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


def _c(hex_color: str) -> colors.Color:
    return colors.HexColor(hex_color)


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


# --------------------------------------------------------------------------
# Sections
# --------------------------------------------------------------------------
def _kpi_cards(st, summary, a: Analysis):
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
        card(f"{a.team_rate:.2f}%", "Error rate", f"{a.total_errors} errors"),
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


def _heat_legend(st):
    bins = LIGHT.seq_bins
    labels = ["< 1%"] + [f"{a}-{b}%" for a, b in zip(bins, bins[1:])] + [f">= {bins[-1]}%"]
    data = [labels]
    t = Table(data, colWidths=[16 * mm] * len(labels), rowHeights=[5 * mm])
    style = [("FONTSIZE", (0, 0), (-1, -1), 6.5), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 1),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]
    for i, color in enumerate(LIGHT.seq_ramp):
        style.append(("BACKGROUND", (i, 0), (i, 0), _c(color)))
        style.append(("TEXTCOLOR", (i, 0), (i, 0), _c(LIGHT.seq_ink[i])))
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


def _operator_table(a: Analysis):
    data = [["#", "Operator", "QSOs", "NIL", "Bad Call", "Bad Exch.", "Errors",
             "Error %", "vs. team"]]
    for r in a.operators:
        data.append([str(r.rank) if r.ranked else "", r.op, f"{r.qsos:,}", r.nil,
                     r.bad_call, r.bad_exch, r.errors, f"{r.rate:.2f}%",
                     f"{r.vs_team:+.2f}" if r.ranked else ""])
    data.append(["", "Team", f"{a.total_qsos:,}", a.type_counts["NIL"],
                 a.type_counts["Bad Call"], a.type_counts["Bad Exchange"], a.total_errors,
                 f"{a.team_rate:.2f}%", ""])
    widths = [8 * mm, 30 * mm, 20 * mm, 16 * mm, 18 * mm, 20 * mm, 18 * mm, 20 * mm]
    widths.append(CONTENT_W - sum(widths))
    t = Table(data, colWidths=widths, repeatRows=1)
    style = _table_style(numeric_from=2, total_row=True)
    style.add("ALIGN", (0, 0), (0, -1), "CENTER")
    style.add("FONTNAME", (7, 1), (7, -1), "Helvetica-Bold")
    for i, r in enumerate(a.operators, start=1):
        if not r.ranked:
            style.add("TEXTCOLOR", (0, i), (-1, i), _c(TEXT_2))
    t.setStyle(style)
    return t


def _heatmap_table(a: Analysis, st):
    ops = [r for r in a.operators if r.ranked]
    bands = a.bands
    data = [["Operator"] + bands + ["All"]]
    style = _table_style(numeric_from=1, total_row=True)
    style.add("ALIGN", (1, 0), (-1, -1), "CENTER")

    def cell(e, q, row, col, shade=True):
        if not q:
            return "-"
        rate = e / q * 100
        txt = f"<b>{rate:.1f}%</b><br/><font size=6.5>{e}/{q}</font>"
        if shade and q >= MIN_SAMPLE:
            i = LIGHT.heat_index(rate)
            style.add("BACKGROUND", (col, row), (col, row), _c(LIGHT.seq_ramp[i]))
            ink = LIGHT.seq_ink[i]
        else:
            ink = TEXT_2
        return Paragraph(f'<font color="{ink}">{txt}</font>', st["cell_c"])

    for ri, r in enumerate(ops, start=1):
        row = [r.op]
        for ci, b in enumerate(bands, start=1):
            e, q = a.matrix.get(r.op, {}).get(b, (0, 0))
            row.append(cell(e, q, ri, ci))
        row.append(cell(r.errors, r.qsos, ri, len(bands) + 1, shade=False))
        data.append(row)
    team_row = ["Team"]
    for ci, b in enumerate(bands, start=1):
        e, q = a.team_band[b]
        team_row.append(cell(e, q, len(ops) + 1, ci, shade=False))
    team_row.append(cell(a.total_errors, a.total_qsos, len(ops) + 1, len(bands) + 1,
                         shade=False))
    data.append(team_row)

    first = 30 * mm
    w = (CONTENT_W - first) / (len(bands) + 1)
    t = Table(data, colWidths=[first] + [w] * (len(bands) + 1), repeatRows=1)
    style.add("LINEBEFORE", (len(bands) + 1, 0), (len(bands) + 1, -1), 0.75, _c(TEXT_2))
    style.add("LINEBELOW", (0, 1), (-1, -1), 0.6, colors.white)   # gap between cells
    style.add("LINEAFTER", (1, 1), (len(bands), -2), 0.6, colors.white)
    t.setStyle(style)
    return t


def _chart_image(draw, height_in: float, *args, **kwargs) -> Image:
    fig = Figure(figsize=(6.85, height_in))
    draw(fig, *args, **kwargs)
    return _fig_to_image(fig, CONTENT_W)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def build_pdf_report(output_path: str, ubn_result, ubn_summary, qsos,
                     ubn_path: Optional[str] = None, adif_path: Optional[str] = None,
                     analysis: Optional[Analysis] = None) -> None:
    """
    Write the log-checking report to output_path.

    Args:
        output_path: Destination PDF file
        ubn_result: UbnResult after the controller fixed QSO counts and computed percentages
        ubn_summary: UbnSummary parsed from the UBN file
        qsos: QSOs from the ADIF file
        ubn_path: Path of the UBN file (for the header and results by band)
        adif_path: Path of the ADIF file (shown in the report)
        analysis: Precomputed Analysis (computed here when not given)
    """
    import os
    from ..version import __version__

    a = analysis or analyze(ubn_result, ubn_summary, qsos, ubn_path)
    st = _styles()
    generated = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    title = a.title or "Contest"

    doc = SimpleDocTemplate(
        output_path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=17 * mm,
        title=f"Log checking report - {title}", author=f"UBN Checker {__version__}",
    )
    flow = []

    # ---- Page 1: overview -------------------------------------------------
    flow.append(Paragraph("LOG CHECKING REPORT", st["kpi_label"]))
    flow.append(Spacer(1, 2))
    flow.append(Paragraph(title, st["title"]))
    meta = []
    if a.header.get("category"):
        meta.append(a.header["category"])
    if a.header.get("processed"):
        meta.append(f"UBN processed {a.header['processed']}")
    if meta:
        flow.append(Paragraph("  ·  ".join(meta), st["subtitle"]))
    flow.append(Spacer(1, 4))
    ops_line = a.header.get("operators") or ", ".join(r.op for r in a.operators)
    files = "  ·  ".join(os.path.basename(p) for p in (adif_path, ubn_path) if p)
    flow.append(Paragraph(f"<b>Operators:</b> {ops_line}", st["body"]))
    if files:
        flow.append(Paragraph(f"<b>Files:</b> {files}", st["small"]))
    flow.append(Spacer(1, 10))

    flow.append(_kpi_cards(st, ubn_summary, a))
    flow.append(Spacer(1, 12))

    flow.append(Paragraph("Key findings", st["h1"]))
    for item in a.findings:
        flow.append(Paragraph(item, st["bullet"], bulletText="•"))
    flow.append(Spacer(1, 8))

    flow.append(Paragraph("Errors by type", st["h1"]))
    flow.append(_error_mix_table(ubn_summary, ubn_result))
    flow.append(Spacer(1, 4))
    flow.append(Paragraph(
        f"Error rate = (NIL + Bad Call + Bad Exchange) / raw QSOs. Operator figures use QSOs "
        f"without dupes ({a.total_qsos:,} in the ADIF; the UBN reports "
        f"{ubn_summary.raw_qso:,} raw QSOs).", st["small"]))

    # ---- Page 2: operators --------------------------------------------------
    flow.append(PageBreak())
    flow.append(Paragraph("Operators", st["h1"]))
    flow.append(Paragraph("Ranked by error rate. Each operator's rate is their errors divided "
                          "by their own QSOs (dupes excluded).", st["small"]))
    flow.append(Spacer(1, 6))
    flow.append(_operator_table(a))
    if any(not r.ranked for r in a.operators):
        flow.append(Spacer(1, 3))
        flow.append(Paragraph(f"Grey rows: fewer than {MIN_SAMPLE} QSOs, not ranked.",
                              st["small"]))
    ranked = [r for r in a.operators if r.ranked]
    if ranked:
        flow.append(Spacer(1, 10))
        flow.append(Paragraph("Error rate by operator and type", st["h2"]))
        flow.append(_chart_image(charts.draw_operator_rates, 0.42 * len(ranked) + 0.9,
                                 a, LIGHT))

    station = _station_table(qsos, ubn_result)
    if station:
        flow.append(Paragraph("Run vs. Inband", st["h2"]))
        flow.append(station)

    # ---- Page 3: bands and time --------------------------------------------
    flow.append(PageBreak())
    flow.append(Paragraph("Bands", st["h1"]))
    if a.band_rows:
        flow.append(Paragraph("Results by band (from the UBN report)", st["h2"]))
        flow.append(_band_results_table(a.band_rows))
        flow.append(Spacer(1, 8))
    if a.bands:
        flow.append(KeepTogether([
            Paragraph("Error rate by operator and band", st["h2"]),
            Paragraph(f"Each cell: errors on the band / the operator's QSOs on that band. "
                      f"Cells with fewer than {MIN_SAMPLE} QSOs are not shaded.", st["small"]),
            Spacer(1, 4),
            _heatmap_table(a, st),
            Spacer(1, 4),
            _heat_legend(st),
        ]))
    if len(a.blocks) >= 2:
        flow.append(Spacer(1, 8))
        flow.append(KeepTogether([
            Paragraph("Error rate over the contest", st["h2"]),
            Paragraph(f"Team error rate in 3-hour blocks (UTC). Blocks with fewer than "
                      f"{MIN_SAMPLE} QSOs are left out.", st["small"]),
            Spacer(1, 4),
            _chart_image(charts.draw_timeline, 2.4, a, LIGHT, with_qsos=False),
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
                                                 f"{generated}  ·  v{__version__}"))
