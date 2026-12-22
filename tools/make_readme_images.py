#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Make the README screenshots and the sample PDF report from made-up data.

Nothing here comes from a real contest: the station (N0CALL), the operators
(ALFA ... FOXTROT), the worked calls and the errors are generated with a fixed
random seed, so the images look the same every time.

Usage, from the project root:
    python tools/make_readme_images.py

Writes docs/images/*.png and docs/sample-report.pdf. The PDF preview image
needs PyMuPDF (pip install pymupdf); without it that image is skipped.
Your own UBN Checker settings (theme, window size, last folder) are not changed.
"""

import os
import random
import sys
import tempfile
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "ubn_checker"))

IMAGES = os.path.join(ROOT, "docs", "images")
SAMPLE_PDF = os.path.join(ROOT, "docs", "sample-report.pdf")
WINDOW_SIZE = (1280, 820)

STATION = "N0CALL"
CONTEST = "DEMO-CONTEST-CW"
OPERATORS = ["ALFA", "BRAVO", "CHARLIE", "DELTA", "ECHO", "FOXTROT"]
# Base error rate per operator, so the ranking and the findings have something to show
ERROR_RATE = {"ALFA": 0.034, "BRAVO": 0.016, "CHARLIE": 0.026,
              "DELTA": 0.021, "ECHO": 0.030, "FOXTROT": 0.018}
BAND_FREQ = {"80M": 3530, "40M": 7030, "20M": 14030, "15M": 21030, "10M": 28030}
PREFIXES = ["K", "W", "N", "AA", "DL", "G", "F", "I", "EA", "JA", "VE", "PY", "LU",
            "ON", "OK", "SP", "YU", "OH", "SM", "HA", "UA", "ZS", "VK", "CE", "XE"]
START = datetime(2026, 11, 28, 0, 0)
HOURS = 48


# ----------------------------------------------------------------------------
# Made-up log and UBN report
# ----------------------------------------------------------------------------
def _random_call(rng):
    suffix = "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(rng.choice((2, 3, 3))))
    return f"{rng.choice(PREFIXES)}{rng.randint(0, 9)}{suffix}"


def _bust(rng, call):
    """A copying error: one character changed, or two swapped."""
    chars = list(call)
    i = rng.randrange(1, len(chars))
    if rng.random() < 0.2 and i < len(chars) - 1:
        chars[i], chars[i + 1] = chars[i + 1], chars[i]
    else:
        pool = "0123456789" if chars[i].isdigit() else "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        chars[i] = rng.choice([c for c in pool if c != chars[i]])
    busted = "".join(chars)
    return busted if busted != call else _bust(rng, call)


def _band_for(rng, hour):
    if 11 <= hour < 21:
        return rng.choices(["20M", "15M", "10M"], weights=[3, 4, 3])[0]
    return rng.choices(["80M", "40M", "20M"], weights=[2, 5, 2])[0]


def make_demo_files(folder):
    """Write demo-contest.adi and demo-contest-UBN.txt; return their paths."""
    rng = random.Random(2026)
    qsos = []           # dicts: when, band, op, stn, call (as logged), sent, rcvd
    worked = []
    serial = 0
    for minute in range(HOURS * 60):
        when = START + timedelta(minutes=minute)
        shift = (when.hour // 4) % len(OPERATORS)
        for stn, rate in (("RUN1", 1.15), ("INBAND1", 0.35)):
            n = int(rate) + (1 if rng.random() < rate % 1 else 0)
            for _ in range(n):
                serial += 1
                op = OPERATORS[shift if stn == "RUN1" else (shift + 3) % len(OPERATORS)]
                call = rng.choice(worked) if worked and rng.random() < 0.004 else _random_call(rng)
                worked.append(call)
                qsos.append({"when": when + timedelta(seconds=rng.randint(0, 59)),
                             "band": _band_for(rng, when.hour), "op": op, "stn": stn,
                             "call": call, "true_call": call, "sent": serial,
                             "rcvd": rng.randint(1, 1800)})

    # Dupes: same call, band and mode, keep the first in time order
    seen, unique, dupe_keys = set(), [], set()
    for q in sorted(qsos, key=lambda q: q["when"]):
        key = (q["call"], q["band"])
        if key in seen:
            q["dupe"] = True
            dupe_keys.add(key)
        else:
            seen.add(key)
            unique.append(q)

    # Errors on unique QSOs
    errors = []
    for q in unique:
        rate = ERROR_RATE[q["op"]]
        if q["band"] == "80M":
            rate += 0.02
        if 6 <= q["when"].hour < 9 and q["when"].day == START.day + 1:
            rate += 0.02
        if rng.random() >= rate:
            continue
        kind = rng.choices(["NIL", "Bad Call", "Bad Exchange"], weights=[2, 6, 3])[0]
        if kind == "Bad Call" and (q["call"], q["band"]) in dupe_keys:
            kind = "Bad Exchange"  # a busted call would turn its dupe into a new QSO
        q["error"] = kind
        if kind == "Bad Call":
            q["call"] = _bust(rng, q["true_call"])
        elif kind == "Bad Exchange":
            q["true_rcvd"] = q["rcvd"] + rng.choice([1, 10, 100])
        errors.append(q)

    adif_path = os.path.join(folder, "demo-contest.adi")
    with open(adif_path, "w", encoding="utf-8") as fh:
        fh.write("Made-up log for the UBN Checker README\n<ADIF_VER:5>3.1.4\n<EOH>\n")
        for q in sorted(qsos, key=lambda q: q["when"]):
            fields = {
                "CALL": q["call"], "QSO_DATE": q["when"].strftime("%Y%m%d"),
                "TIME_ON": q["when"].strftime("%H%M%S"), "BAND": q["band"], "MODE": "CW",
                "FREQ": f"{BAND_FREQ[q['band']] / 1000:.3f}", "OPERATOR": q["op"],
                "STX_STRING": f"{q['sent']:03d}", "SRX_STRING": f"{q['rcvd']:03d}",
                "APP_DXLOG_STNID": q["stn"],
            }
            fh.write("".join(f"<{k}:{len(v)}>{v} " for k, v in fields.items()) + "<EOR>\n")

    ubn_path = os.path.join(folder, "demo-contest-UBN.txt")
    with open(ubn_path, "w", encoding="utf-8") as fh:
        fh.write(_ubn_report(rng, unique, errors, sum(1 for q in qsos if q.get("dupe"))))
    return adif_path, ubn_path


def _line(q, tail=""):
    return (f"{BAND_FREQ[q['band']]:5d} CW {q['when']:%Y-%m-%d %H%M} {STATION:<7}"
            f"{q['sent']:5d}   {q['call']:<8}{q['rcvd']:4d}{tail}")


def _ubn_report(rng, unique, errors, dupes):
    nil = [q for q in errors if q["error"] == "NIL"]
    bad_call = [q for q in errors if q["error"] == "Bad Call"]
    bad_exch = [q for q in errors if q["error"] == "Bad Exchange"]
    lost = sorted(rng.sample(bad_call, 6) + rng.sample(nil, 2), key=lambda q: q["when"])

    raw = len(unique)
    final = raw - len(errors)
    raw_pts, final_pts = raw * 3, final * 3 - 3 * len(nil)
    raw_mult = 812
    final_mult = raw_mult - len(lost)
    raw_score, final_score = raw_pts * raw_mult, final_pts * final_mult

    def pct(n, d):
        return f"({n / d * 100:.1f}%)"

    out = [
        f"Contest:     {CONTEST}",
        f"Call:        {STATION}",
        f"Operators:   {' '.join(OPERATORS)}",
        "Category:    Multi-Two",
        "Processed:   2026-12-15 12:00:00",
        "",
        "Made-up log checking report for the UBN Checker README. Not real data.",
        "",
        "************************** Summary ***************************",
        "",
        f"{raw:8d} Raw    QSO before checking (does not include duplicates or missing exchanges)",
        f"{final:8d} Final  QSO after  checking reductions",
        "",
        f"{raw_pts:8d} Raw    QSO points",
        f"{final_pts:8d} Final  QSO points",
        "",
        f"{raw_mult:8d} Raw    mults",
        f"{final_mult:8d} Final  mults",
        "",
        f"{raw_score:8d} Raw    score",
        f"{final_score:8d} Final  score",
        "",
        f"{(raw - final) / raw * 100:8.1f}% error rate based on raw and final qso counts",
        f"{(raw_score - final_score) / raw_score * 100:8.1f}% score reduction",
        f"{len(nil):7d}  {pct(len(nil), raw)} not in log",
        f"{len(bad_call):7d}  {pct(len(bad_call), raw)} incorrect calls",
        f"{len(bad_exch):7d}  {pct(len(bad_exch), raw)} incorrect exchanges",
        f"{0:7d}  (0.0%) missing exchanges",
        f"{dupes:7d}  {pct(dupes, raw)} duplicates removed",
        "",
        "********************** Results By Band ***********************",
        "",
        "            Band   QSO   QPts  Mult",
        "",
    ]
    mult_share = {"80M": 0.08, "40M": 0.22, "20M": 0.30, "15M": 0.22, "10M": 0.18}
    for band in ["80M", "40M", "20M", "15M", "10M"]:
        b_raw = sum(1 for q in unique if q["band"] == band)
        b_err = sum(1 for q in errors if q["band"] == band)
        b_lost = sum(1 for q in lost if q["band"] == band)
        m = round(raw_mult * mult_share[band])
        out.append(f"   Raw     {band:>4} {b_raw:5d} {b_raw * 3:6d} {m:5d}")
        out.append(f"   Final   {band:>4} {b_raw - b_err:5d} {(b_raw - b_err) * 3:6d} {m - b_lost:5d}")
        out.append("")
    out += [f"  Raw        All {raw:5d} {raw_pts:6d} {raw_mult:5d} {raw_score}",
            f"  Final      All {final:5d} {final_pts:6d} {final_mult:5d} {final_score}", ""]

    out += ["************************* Not In Log *************************", ""]
    out += [_line(q) for q in nil] + [""]
    out += ["*********************** Incorrect Call ***********************", ""]
    out += [_line(q, f"  correct {q['true_call']}") for q in bad_call] + [""]
    out += ["*************** Incorrect Exchange Information ***************", ""]
    out += [_line(q, f"  correct {q['true_rcvd']:03d}") for q in bad_exch] + [""]
    out += ["********************** Lost Multipliers **********************", ""]
    out += [_line(q, f"  correct {q['true_call']}" if q["error"] == "Bad Call" else "  not in log")
            for q in lost] + [""]
    return "\n".join(out) + "\n"


# ----------------------------------------------------------------------------
# Screenshots
# ----------------------------------------------------------------------------
def main():
    from PyQt6.QtCore import QSettings, Qt
    from PyQt6.QtWidgets import QApplication

    from app.controllers.main_window import MainWindow
    from app.reports.pdf_report import build_pdf_report
    from app.views import theme as theme_mod

    os.makedirs(IMAGES, exist_ok=True)
    app = QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as tmp:
        adif_path, ubn_path = make_demo_files(tmp)

        window = MainWindow()
        # Keep the user's real settings untouched: write to a throwaway file instead.
        window.settings = QSettings(os.path.join(tmp, "settings.ini"), QSettings.Format.IniFormat)
        # Draw with the normal Windows platform (it has the system fonts; the
        # "offscreen" platform does not) but never put the window on the screen.
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        window.resize(*WINDOW_SIZE)
        window.show()

        def use_theme(mode):
            window.ui.rerender(theme_mod.apply_theme(app, mode))
            app.processEvents()

        def shoot(name, tab=None, mode=theme_mod.THEME_LIGHT):
            use_theme(mode)
            if tab is not None:
                window.ui.tab_widget.setCurrentIndex(tab)
            for _ in range(3):
                app.processEvents()
            path = os.path.join(IMAGES, name)
            window.grab().save(path)
            print("wrote", os.path.relpath(path, ROOT))

        window.load_adif_file(adif_path)
        window.load_ubn_file(ubn_path)
        tabs = {window.ui.tab_widget.tabText(i): i for i in range(window.ui.tab_widget.count())}
        shoot("summary.png", tabs["Summary"])
        shoot("bands-dark.png", tabs["Bands"], theme_mod.THEME_DARK)
        shoot("insights.png", tabs["Insights"])

        build_pdf_report(SAMPLE_PDF, window.ubn_result, window.ubn_summary, window.qsos,
                         ubn_path=ubn_path, adif_path=adif_path, analysis=window.analysis)
        print("wrote", os.path.relpath(SAMPLE_PDF, ROOT))
        window.close()

    try:
        import pymupdf
    except ImportError:
        print("PyMuPDF is not installed: skipping docs/images/pdf-report.png")
        return
    with pymupdf.open(SAMPLE_PDF) as doc:
        doc[0].get_pixmap(dpi=110).save(os.path.join(IMAGES, "pdf-report.png"))
    print("wrote", os.path.join("docs", "images", "pdf-report.png"))


if __name__ == "__main__":
    main()
