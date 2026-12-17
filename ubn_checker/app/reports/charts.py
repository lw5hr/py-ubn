#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Chart drawing shared by the app (embedded matplotlib) and the PDF report.

Each function draws into a matplotlib Figure using a ChartTheme, so the same
chart looks right on the light and dark app themes and in print.

Colors follow a validated data-viz palette: the first three categorical slots
(blue, orange, aqua) are a colorblind-safe set; magnitude uses one blue ramp.

Author: LW5HR
"""

from dataclasses import dataclass, field
from typing import Dict, List

from matplotlib.transforms import blended_transform_factory

from .insights import TYPE_ORDER, MIN_SAMPLE, Analysis


@dataclass(frozen=True)
class ChartTheme:
    surface: str
    text: str
    text2: str
    grid: str
    rule: str
    accent: str
    neutral: str
    type_colors: Dict[str, str]
    seq_ramp: List[str]
    seq_ink: List[str]                 # readable text color on each ramp step
    seq_bins: List[float] = field(default_factory=lambda: [1, 2, 3, 4, 5, 6, 8])

    def heat_index(self, rate: float) -> int:
        return sum(1 for b in self.seq_bins if rate >= b)


LIGHT = ChartTheme(
    surface="#ffffff", text="#191919", text2="#666666", grid="#ececec", rule="#d9d9d9",
    accent="#257de0", neutral="#b8bcc4",
    type_colors={"NIL": "#257de0", "Bad Call": "#f47230", "Bad Exchange": "#00b894"},
    seq_ramp=["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1",
              "#338ced", "#2370cd", "#1757ac"],
    seq_ink=["#191919"] * 5 + ["#ffffff"] * 3,
)

DARK = ChartTheme(
    surface="#1f2023", text="#ececec", text2="#a0a4ab", grid="#2d2f33", rule="#3a3d42",
    accent="#338ced", neutral="#555a62",
    type_colors={"NIL": "#338ced", "Bad Call": "#e76624", "Bad Exchange": "#00a888"},
    seq_ramp=["#1c2b3d", "#1e3654", "#20426c", "#224f86", "#245ca0",
              "#2b6cbd", "#338ced", "#6aabf1"],
    seq_ink=["#ececec"] * 7 + ["#111111"],
)


def _style(fig, ax, t: ChartTheme, grid_axis: str = "y"):
    fig.set_facecolor(t.surface)
    ax.set_facecolor(t.surface)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(t.rule)
    ax.tick_params(colors=t.text2, labelsize=8, length=0)
    ax.grid(axis=grid_axis, color=t.grid, linewidth=0.7)
    ax.set_axisbelow(True)


def draw_message(fig, text: str, t: ChartTheme):
    fig.clear()
    fig.set_facecolor(t.surface)
    ax = fig.add_subplot(111)
    ax.set_facecolor(t.surface)
    ax.axis("off")
    ax.text(0.5, 0.5, text, ha="center", va="center", color=t.text2, fontsize=10,
            transform=ax.transAxes)


def draw_operator_rates(fig, a: Analysis, t: ChartTheme, show_title: bool = False):
    """Horizontal bars: each operator's error rate, split by error type."""
    fig.clear()
    rows = [r for r in a.operators if r.ranked]
    if not rows:
        draw_message(fig, "No operators with enough QSOs", t)
        return
    rows = sorted(rows, key=lambda r: r.rate)  # highest on top
    ax = fig.add_subplot(111)
    _style(fig, ax, t, grid_axis="x")

    y = list(range(len(rows)))
    left = [0.0] * len(rows)
    keys = {"NIL": "nil", "Bad Call": "bad_call", "Bad Exchange": "bad_exch"}
    for etype in TYPE_ORDER:
        vals = [getattr(r, keys[etype]) / r.qsos * 100 for r in rows]
        ax.barh(y, vals, left=left, height=0.58, color=t.type_colors[etype],
                edgecolor=t.surface, linewidth=1.2, label=etype)
        left = [l + v for l, v in zip(left, vals)]

    for yi, r in zip(y, rows):
        ax.text(r.rate + 0.06, yi, f"{r.rate:.2f}%", va="center", ha="left",
                fontsize=8, color=t.text)
    ax.axvline(a.team_rate, color=t.text2, linewidth=0.9, linestyle=(0, (3, 2)))
    ax.text(a.team_rate, len(rows) - 0.4, f" team {a.team_rate:.2f}%", fontsize=7.5,
            color=t.text2, va="bottom", ha="left")

    ax.set_yticks(y)
    ax.set_yticklabels([r.op for r in rows], fontsize=8.5, color=t.text)
    ax.set_xlim(0, max(r.rate for r in rows) * 1.2 + 0.2)
    ax.set_ylim(-0.6, len(rows) - 0.05)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    leg = ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, frameon=False,
                    fontsize=8, handlelength=1.2, handleheight=0.9)
    for txt in leg.get_texts():
        txt.set_color(t.text)
    fig.tight_layout(pad=0.5)


def draw_timeline(fig, a: Analysis, t: ChartTheme, hours: int = 3, with_qsos: bool = True):
    """Error rate per time block; optionally QSOs per block in a second chart above."""
    fig.clear()
    blocks = a.blocks
    if len(blocks) < 2:
        draw_message(fig, "Not enough QSOs for a timeline", t)
        return
    x = list(range(len(blocks)))
    labels, prev_day = [], None
    for b in blocks:
        day, hour = b["label"].split()
        labels.append(f"{hour}\n{day}" if day != prev_day else hour)
        prev_day = day

    if with_qsos:
        gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.6], hspace=0.35)
        axq = fig.add_subplot(gs[0])
        ax = fig.add_subplot(gs[1], sharex=axq)
        _style(fig, axq, t)
        axq.bar(x, [b["qsos"] for b in blocks], width=0.72, color=t.neutral,
                edgecolor=t.surface, linewidth=1.2)
        axq.set_ylabel(f"QSOs per {hours} h", fontsize=8, color=t.text2)
        axq.tick_params(labelbottom=False)
    else:
        ax = fig.add_subplot(111)
    _style(fig, ax, t)

    rates = [b["rate"] for b in blocks]
    ax.bar(x, rates, width=0.72, color=t.accent, edgecolor=t.surface, linewidth=1.2)
    ax.axhline(a.team_rate, color=t.text2, linewidth=0.9, linestyle=(0, (3, 2)))
    ax.text(1.005, a.team_rate, f"team\n{a.team_rate:.2f}%", fontsize=7.5, color=t.text2,
            va="center", ha="left", clip_on=False,
            transform=blended_transform_factory(ax.transAxes, ax.transData))
    worst = max(x, key=lambda i: rates[i])
    ax.text(worst, rates[worst], f"{rates[worst]:.1f}%", ha="center", va="bottom",
            fontsize=8, color=t.text)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5, color=t.text2)
    ax.set_xlim(-0.6, len(blocks) - 0.4)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:g}%")
    ax.set_ylabel(f"Error rate per {hours} h", fontsize=8, color=t.text2)
    ax.set_ylim(0, max(rates) * 1.2 + 0.2)
    fig.subplots_adjust(left=0.07, right=0.92, top=0.96, bottom=0.14)


def _fit_rows(ax, n_rows: int, max_value: float, min_slots: int = 3):
    """Keep bars thin when there are few rows, and leave room for value labels."""
    pad = max(min_slots - n_rows, 0) / 2
    ax.set_ylim(-0.6 - pad, n_rows - 0.4 + pad)
    ax.set_xlim(0, max_value * 1.15 or 1)


def _top_legend(ax, t: ChartTheme):
    """Legend in one row above the plot, so it never covers a bar."""
    leg = ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=4,
                    frameon=False, fontsize=8, handlelength=1.2, borderaxespad=0)
    for txt in leg.get_texts():
        txt.set_color(t.text)


def draw_lost_mults(fig, lost_multipliers, t: ChartTheme):
    """Horizontal stacked bars: lost multipliers per operator, by reason."""
    fig.clear()
    if not lost_multipliers:
        draw_message(fig, "No lost multipliers", t)
        return
    reasons = ["Busted Call", "Incorrect Exchange", "Not in Log"]
    colors = [t.type_colors["Bad Call"], t.type_colors["Bad Exchange"], t.type_colors["NIL"]]
    counts: Dict[str, Dict[str, int]] = {}
    for lm in lost_multipliers:
        op = lm.operator or "Unknown"
        reason = lm.reason if lm.reason in reasons else "Not in Log"
        counts.setdefault(op, {r: 0 for r in reasons})[reason] += 1
    ops = sorted(counts, key=lambda o: sum(counts[o].values()))
    ax = fig.add_subplot(111)
    _style(fig, ax, t, grid_axis="x")
    y = list(range(len(ops)))
    left = [0] * len(ops)
    for reason, color in zip(reasons, colors):
        vals = [counts[o][reason] for o in ops]
        if not any(vals):
            continue
        ax.barh(y, vals, left=left, height=0.58, color=color, edgecolor=t.surface,
                linewidth=1.2, label=reason)
        left = [l + v for l, v in zip(left, vals)]
    for yi, total in zip(y, left):
        ax.annotate(str(total), (total, yi), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=8, color=t.text)
    ax.set_yticks(y)
    ax.set_yticklabels(ops, fontsize=8.5, color=t.text)
    ax.xaxis.get_major_locator().set_params(integer=True)
    _fit_rows(ax, len(ops), max(left))
    _top_legend(ax, t)
    fig.tight_layout(pad=0.5)


def draw_station(fig, station_stats: Dict[str, Dict[str, int]], t: ChartTheme):
    """Horizontal stacked bars: Run and Inband QSOs per operator."""
    fig.clear()
    if not station_stats:
        draw_message(fig, "This log has no Run / Inband station information", t)
        return
    ops = sorted(station_stats, key=lambda o: sum(station_stats[o].values()))
    ax = fig.add_subplot(111)
    _style(fig, ax, t, grid_axis="x")
    y = list(range(len(ops)))
    run = [station_stats[o].get("Run", 0) for o in ops]
    inband = [station_stats[o].get("Inband", 0) for o in ops]
    ax.barh(y, run, height=0.58, color=t.type_colors["NIL"], edgecolor=t.surface,
            linewidth=1.2, label="Run")
    ax.barh(y, inband, left=run, height=0.58, color=t.type_colors["Bad Call"],
            edgecolor=t.surface, linewidth=1.2, label="Inband")
    for yi, r, i in zip(y, run, inband):
        ax.text(r + i, yi, f"  {r + i:,}", va="center", fontsize=8, color=t.text)
    ax.set_yticks(y)
    ax.set_yticklabels(ops, fontsize=8.5, color=t.text)
    _fit_rows(ax, len(ops), max(r + i for r, i in zip(run, inband)))
    _top_legend(ax, t)
    fig.tight_layout(pad=0.5)
