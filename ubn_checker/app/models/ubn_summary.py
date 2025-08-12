#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Summary Model

This module defines the UbnSummary class, which represents the summary statistics of a UBN file.
UBN (Unique, Bad, NIL) is a format used in amateur radio contests to report errors in QSOs.

Author: LW5HR
"""

from dataclasses import dataclass, field

@dataclass
class UbnSummary:
    """Class to store UBN file summary statistics."""
    raw_qso: int = 0
    final_qso: int = 0
    raw_qso_points: int = 0
    final_qso_points: int = 0
    raw_mults: int = 0
    final_mults: int = 0
    raw_score: int = 0
    final_score: int = 0
    error_rate: float = 0.0
    score_reduction: float = 0.0
    not_in_log: int = 0
    incorrect_calls: int = 0
    incorrect_exchanges: int = 0
    missing_exchanges: int = 0
    duplicates_removed: int = 0
    calls_unique: int = 0
