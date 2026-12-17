#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Main Window Controller

Loads the ADIF log and the UBN report, computes the statistics and hands an
Analysis to the view. Also handles exports, sharing, drag and drop and the
light/dark theme.

Author: LW5HR
"""

import os

import pandas as pd
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox

from ..models.band_error_stats import BandErrorStats
from ..models.operator_error_stats import OperatorErrorStats
from ..models.qso import unique_qsos
from ..parsers.adif_reader import AdifReader
from ..parsers.ubn_reader import UbnReader
from ..reports.insights import analyze
from ..utils.sharing import copy_to_clipboard, open_containing_folder, share_via_email
from ..version import APP_NAME, __version__
from ..views import theme as theme_mod
from ..views.main_window_ui import MainWindowUI

ADIF_EXTENSIONS = (".adi", ".adif")
UBN_EXTENSIONS = (".txt",)


class MainWindow(QMainWindow):
    """Main window controller for the UBN Checker application."""

    def __init__(self):
        super().__init__()
        self.ubn_result = None
        self.ubn_summary = None
        self.analysis = None
        self.current_file_path = None      # UBN file
        self.adif_file_path = None
        self.qsos = []
        self.last_exported_file = None

        self.settings = QSettings("LW5HR", "UBN Checker")
        self.theme_mode = self.settings.value("theme", theme_mod.THEME_SYSTEM)
        tokens = theme_mod.apply_theme(QApplication.instance(), self.theme_mode)

        self.ui = MainWindowUI()
        self.ui.setup_ui(self)
        self.ui.tokens = tokens
        self.ui.theme_actions.get(self.theme_mode,
                                  self.ui.theme_actions[theme_mod.THEME_SYSTEM]).setChecked(True)
        self.setAcceptDrops(True)
        self._update_title()
        geometry = self.settings.value("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        self.connect_signals()

    # ------------------------------------------------------------------
    # Wiring
    # ------------------------------------------------------------------
    def connect_signals(self):
        ui = self.ui
        ui.action_open_adif.triggered.connect(self.open_adif_file)
        ui.action_open_ubn.triggered.connect(self.open_ubn_file)
        ui.action_export_pdf.triggered.connect(self.export_to_pdf)
        ui.action_export_excel.triggered.connect(self.export_to_excel)
        ui.action_export_csv.triggered.connect(self.export_to_csv)
        ui.action_exit.triggered.connect(self.close)
        ui.action_share_email.triggered.connect(self.share_via_email)
        ui.action_copy_to_clipboard.triggered.connect(self.copy_to_clipboard)
        ui.action_open_folder.triggered.connect(self.open_containing_folder)
        ui.action_about.triggered.connect(self.show_about_dialog)
        ui.theme_group.triggered.connect(lambda act: self.set_theme(act.data()))

    def _update_title(self):
        title = f"{APP_NAME} {__version__}"
        if self.analysis and self.analysis.title:
            title = f"{self.analysis.title} — {title}"
        self.setWindowTitle(title)

    def closeEvent(self, event):
        self.settings.setValue("geometry", self.saveGeometry())
        super().closeEvent(event)

    def set_theme(self, mode):
        self.theme_mode = mode
        self.settings.setValue("theme", mode)
        tokens = theme_mod.apply_theme(QApplication.instance(), mode)
        self.ui.rerender(tokens)

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------
    def _last_dir(self):
        return self.settings.value("last_dir", "")

    def _remember_dir(self, path):
        self.settings.setValue("last_dir", os.path.dirname(path))

    def open_adif_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open ADIF log", self._last_dir(),
            "ADIF files (*.adi *.adif);;All files (*)")
        if path:
            self.load_adif_file(path)

    def open_ubn_file(self):
        if not self.qsos:
            QMessageBox.information(self, "Load the ADIF log first",
                                    "UBN Checker needs the ADIF log to know which operator "
                                    "made each QSO. Open the ADIF file first.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Open UBN report", self._last_dir(),
            "UBN reports (*.txt);;All files (*)")
        if path:
            self.load_ubn_file(path)

    def load_adif_file(self, file_path):
        """Read an ADIF log. Clears any UBN results from a previous log."""
        try:
            self.ui.show_progress("Reading ADIF log…")
            QApplication.processEvents()
            qsos = AdifReader(file_path).read()
        except Exception as e:  # noqa: BLE001 - shown to the user
            self.ui.hide_progress()
            QMessageBox.critical(self, "Could not read the ADIF file", str(e))
            return
        self.ui.hide_progress()
        if not qsos:
            QMessageBox.warning(self, "No QSOs found",
                                f"No QSOs could be read from {os.path.basename(file_path)}. "
                                f"Check that it is an ADIF file with OPERATOR fields.")
            return

        self.qsos = qsos
        self.adif_file_path = file_path
        self._remember_dir(file_path)
        self.ubn_result = self.ubn_summary = self.analysis = None
        self.current_file_path = None
        self.ui._data = None
        operators = len({q.operator for q in qsos})
        self.ui.show_welcome(
            adif_loaded=True,
            adif_text=f"{os.path.basename(file_path)}: {len(qsos):,} QSOs, "
                      f"{operators} operators.")
        self._update_title()
        self.ui.status_bar.showMessage("ADIF loaded. Now open the UBN report.", 6000)

    def load_ubn_file(self, file_path):
        """Read a UBN report, match it with the ADIF QSOs and show the results."""
        if not self.qsos:
            QMessageBox.information(self, "Load the ADIF log first",
                                    "Open the ADIF log before the UBN report.")
            return
        try:
            self.ui.show_progress("Matching the UBN report with the log…")
            QApplication.processEvents()
            self.ubn_result, self.ubn_summary = UbnReader().read_ubn_file(file_path, self.qsos)
            self.current_file_path = file_path
            self._remember_dir(file_path)
            self._fix_qso_counts()
            self.ubn_result.calculate_error_percentages()
            self.analysis = analyze(self.ubn_result, self.ubn_summary, self.qsos, file_path)
        except Exception as e:  # noqa: BLE001 - shown to the user
            self.ui.hide_progress()
            QMessageBox.critical(self, "Could not read the UBN report", str(e))
            return
        self.ui.hide_progress()

        if not self.ubn_result.error_qsos and not (self.ubn_summary and self.ubn_summary.raw_qso):
            QMessageBox.warning(self, "Nothing found in the UBN report",
                                f"{os.path.basename(file_path)} does not look like a UBN "
                                f"log-checking report: no errors or summary were found.")
        self._render()

    def _render(self):
        files = "  ·  ".join(os.path.basename(p) for p in
                             (self.adif_file_path, self.current_file_path) if p)
        self.ui.render(self.analysis, self.ubn_result, self.ubn_summary,
                       self._compute_station_stats(self.qsos), self.ui.tokens, files)
        self.ui.tab_widget.setCurrentIndex(0)
        self._update_title()

    # drag and drop ------------------------------------------------------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and any(
                u.toLocalFile().lower().endswith(ADIF_EXTENSIONS + UBN_EXTENSIONS)
                for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls()]
        adif = [p for p in paths if p.lower().endswith(ADIF_EXTENSIONS)]
        ubn = [p for p in paths if p.lower().endswith(UBN_EXTENSIONS)]
        if adif:
            self.load_adif_file(adif[0])
        if ubn:
            self.load_ubn_file(ubn[0])
        event.acceptProposedAction()

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------
    def _fix_qso_counts(self):
        """
        Set each operator's QSO count from the ADIF file, excluding dupes.

        The UBN report's "Raw QSO" count does not include duplicates, so the
        error percentage must use the same base: a dupe (same call, band and
        mode as an earlier QSO) is not counted for anyone. The first QSO in
        time order is the one that counts.
        """
        actual_qso_counts = {}
        band_qso_counts = {}  # {operator: {band: count}}
        for qso in unique_qsos(self.qsos):
            actual_qso_counts[qso.operator] = actual_qso_counts.get(qso.operator, 0) + 1
            band_qso_counts.setdefault(qso.operator, {})
            band = qso.band.upper() if qso.band else "UNK"
            band_qso_counts[qso.operator][band] = band_qso_counts[qso.operator].get(band, 0) + 1

        self.ubn_result.total_by_op = actual_qso_counts.copy()

        for operator, count in actual_qso_counts.items():
            if operator not in self.ubn_result.operator_stats:
                self.ubn_result.operator_stats[operator] = OperatorErrorStats(
                    operator=operator, total_qsos=count)
            else:
                self.ubn_result.operator_stats[operator].total_qsos = count

            op_stats = self.ubn_result.operator_stats[operator]
            for band, qso_count in band_qso_counts.get(operator, {}).items():
                if band not in op_stats.band_stats:
                    op_stats.band_stats[band] = BandErrorStats(band=band)
                op_stats.band_stats[band].total_qsos = qso_count
                op_stats.band_stats[band].recalculate(count)

    def _compute_station_stats(self, qsos):
        """Return {operator: {"Run": int, "Inband": int}} from ADIF station ids."""
        stats = {}
        for qso in qsos:
            sid = (qso.station_id or "").upper()
            if sid.startswith("INBAND"):
                kind = "Inband"
            elif sid.startswith("RUN"):
                kind = "Run"
            else:
                continue  # no Run/Inband station id in this log
            stats.setdefault(qso.operator, {"Run": 0, "Inband": 0})[kind] += 1
        # Only meaningful when the log has both kinds of station
        has_inband = any(v["Inband"] for v in stats.values())
        has_run = any(v["Run"] for v in stats.values())
        return stats if (has_inband and has_run) else {}

    # ------------------------------------------------------------------
    # Exports
    # ------------------------------------------------------------------
    def _require_results(self) -> bool:
        if self.ubn_result and self.analysis:
            return True
        QMessageBox.information(self, "Nothing to export",
                                "Load an ADIF log and its UBN report first.")
        return False

    def _default_path(self, suffix):
        if not self.current_file_path:
            return ""
        base = os.path.splitext(os.path.basename(self.current_file_path))[0]
        return os.path.join(os.path.dirname(self.current_file_path), f"{base}{suffix}")

    def _operator_frame(self):
        return pd.DataFrame([{
            "Rank": r.rank, "Operator": r.op, "QSOs": r.qsos, "NIL": r.nil,
            "Bad Call": r.bad_call, "Bad Exchange": r.bad_exch, "Errors": r.errors,
            "Error %": round(r.rate, 2), "vs. team": round(r.vs_team, 2) if r.ranked else None,
        } for r in self.analysis.operators])

    def _exported(self, path):
        self.last_exported_file = path
        self.ui.status_bar.showMessage(f"Exported to {path}", 8000)

    def export_to_pdf(self):
        if not self._require_results():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export PDF report",
                                              self._default_path("-report.pdf"),
                                              "PDF files (*.pdf)")
        if not path:
            return
        try:
            from ..reports import build_pdf_report
            self.ui.show_progress("Building PDF report…")
            QApplication.processEvents()
            build_pdf_report(path, self.ubn_result, self.ubn_summary, self.qsos,
                             ubn_path=self.current_file_path, adif_path=self.adif_file_path,
                             analysis=self.analysis)
        except Exception as e:  # noqa: BLE001 - shown to the user
            self.ui.hide_progress()
            QMessageBox.critical(self, "Could not export the PDF", str(e))
            return
        self.ui.hide_progress()
        self._exported(path)
        if QMessageBox.question(self, "PDF report exported",
                                f"Report saved to:\n{path}\n\nOpen it now?") \
                == QMessageBox.StandardButton.Yes:
            os.startfile(path) if hasattr(os, "startfile") else None

    def export_to_csv(self):
        if not self._require_results():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export operator statistics",
                                              self._default_path("-operators.csv"),
                                              "CSV files (*.csv)")
        if not path:
            return
        try:
            self._operator_frame().to_csv(path, index=False)
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "Could not export the CSV", str(e))
            return
        self._exported(path)

    def export_to_excel(self):
        if not self._require_results():
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export to Excel",
                                              self._default_path("-analysis.xlsx"),
                                              "Excel files (*.xlsx)")
        if not path:
            return
        a = self.analysis
        bands = pd.DataFrame([{
            "Operator": op or "(blank)", "Band": band, "QSOs": bs.total_qsos,
            "NIL": bs.nil_errors, "Bad Call": bs.bad_call_errors,
            "Bad Exchange": bs.bad_exchange_errors, "Errors": bs.total_errors,
            "Band Error %": round(bs.band_error_percentage, 2),
            "% of Op. Total": round(bs.error_percentage, 2),
        } for op, s in self.ubn_result.operator_stats.items() for band, bs in s.band_stats.items()])
        errors = pd.DataFrame([{
            "Date": e.date, "Time": e.time, "Operator": e.operator, "Band": e.band,
            "Mode": e.mode, "Type": e.error_type, "Logged call": e.call,
            "Exchange": e.exchange, "Correct": e.correct, "Station": e.station,
        } for e in self.ubn_result.error_qsos])
        lost = pd.DataFrame([{
            "Date": m.date, "Time": m.time, "Operator": m.operator, "Band": m.band,
            "Mode": m.mode, "Logged call": m.logged_call, "Correct": m.correct_call,
            "Reason": m.reason,
        } for m in self.ubn_result.lost_multipliers])
        timeline = pd.DataFrame([{
            "Block start (UTC)": b["start"].strftime("%Y-%m-%d %H:%M"), "QSOs": b["qsos"],
            "Errors": b["errors"], "Error %": round(b["rate"], 2)} for b in a.blocks])
        try:
            with pd.ExcelWriter(path, engine="openpyxl") as writer:
                self._operator_frame().to_excel(writer, sheet_name="Operators", index=False)
                bands.to_excel(writer, sheet_name="Bands", index=False)
                errors.to_excel(writer, sheet_name="Errors", index=False)
                if not lost.empty:
                    lost.to_excel(writer, sheet_name="Lost multipliers", index=False)
                if not timeline.empty:
                    timeline.to_excel(writer, sheet_name="Timeline", index=False)
        except Exception as e:  # noqa: BLE001
            QMessageBox.critical(self, "Could not export to Excel", str(e))
            return
        self._exported(path)

    # ------------------------------------------------------------------
    # Sharing and help
    # ------------------------------------------------------------------
    def share_via_email(self):
        share_via_email(self, self.last_exported_file)

    def copy_to_clipboard(self):
        copy_to_clipboard(self, self.last_exported_file)

    def open_containing_folder(self):
        open_containing_folder(self, self.last_exported_file)

    def show_about_dialog(self):
        QMessageBox.about(
            self, f"About {APP_NAME}",
            f"<b>{APP_NAME} {__version__}</b><br><br>"
            "Analyzes UBN (Unique, Bad, NIL) log-checking reports from amateur radio "
            "contests, matched with your ADIF log: error rates by operator, band and time, "
            "lost multipliers and a PDF report.<br><br>"
            "© 2025-2026 LW5HR<br>"
            "<a href='https://github.com/lw5hr/py-ubn'>github.com/lw5hr/py-ubn</a>")
