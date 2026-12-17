#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from dataclasses import dataclass

BAND_ORDER = ["160M", "80M", "40M", "30M", "20M", "17M", "15M", "12M", "10M", "6M", "2M"]


@dataclass
class BandErrorStats:
    band: str
    total_qsos: int = 0
    nil_errors: int = 0
    bad_call_errors: int = 0
    bad_exchange_errors: int = 0
    total_errors: int = 0
    # Share of the operator's total error rate that comes from this band:
    # band errors / all of the operator's QSOs.
    error_percentage: float = 0.0
    # Error rate on the band itself: band errors / the operator's QSOs on this band.
    band_error_percentage: float = 0.0

    def recalculate(self, total_op_qsos: int = 0) -> None:
        self.total_errors = self.nil_errors + self.bad_call_errors + self.bad_exchange_errors
        denominator = total_op_qsos if total_op_qsos > 0 else self.total_qsos
        self.error_percentage = (self.total_errors / denominator * 100) if denominator > 0 else 0.0
        self.band_error_percentage = (
            (self.total_errors / self.total_qsos * 100) if self.total_qsos > 0 else 0.0
        )
