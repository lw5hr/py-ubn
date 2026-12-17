#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Result Model

This module defines the UbnResult class, which represents the results of analyzing a UBN file.
UBN (Unique, Bad, NIL) is a format used in amateur radio contests to report errors in QSOs.

Author: LW5HR
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional
from .operator_error_stats import OperatorErrorStats
from .band_error_stats import BandErrorStats
from .error_qso import ErrorQso
from .lost_multiplier import LostMultiplier

@dataclass
class UbnResult:
    """
    Represents the results of analyzing a UBN file.
    
    Attributes:
        nil_by_op: Dictionary mapping operators to their NIL errors count
        bad_exchange_by_op: Dictionary mapping operators to their bad exchange errors count
        unique_by_op: Dictionary mapping operators to their unique errors count
        total_by_op: Dictionary mapping operators to their total QSO count
        error_percentage_by_op: Dictionary mapping operators to their error percentage
        invalid_calls: Set of invalid callsigns found in the UBN file
        operator_stats: Dictionary mapping operators to their error statistics
    """
    error_qsos: List[ErrorQso] = field(default_factory=list)
    lost_multipliers: List[LostMultiplier] = field(default_factory=list)
    nil_by_op: Dict[str, int] = field(default_factory=dict)
    bad_call_by_op: Dict[str, int] = field(default_factory=dict)
    bad_exchange_by_op: Dict[str, int] = field(default_factory=dict)
    unique_by_op: Dict[str, int] = field(default_factory=dict)
    total_by_op: Dict[str, int] = field(default_factory=dict)
    error_percentage_by_op: Dict[str, float] = field(default_factory=dict)
    invalid_calls: Set[str] = field(default_factory=set)
    operator_stats: Dict[str, OperatorErrorStats] = field(default_factory=dict)
    
    def add_nil(self, operator: str, band: Optional[str] = None) -> None:
        self.nil_by_op[operator] = self.nil_by_op.get(operator, 0) + 1
        self._update_operator_stats(operator, "nil", band)

    def add_bad_call(self, operator: str, band: Optional[str] = None) -> None:
        self.bad_call_by_op[operator] = self.bad_call_by_op.get(operator, 0) + 1
        self._update_operator_stats(operator, "bad_call", band)

    def add_bad_exchange(self, operator: str, band: Optional[str] = None) -> None:
        self.bad_exchange_by_op[operator] = self.bad_exchange_by_op.get(operator, 0) + 1
        self._update_operator_stats(operator, "bad_exchange", band)
        
    def add_unique(self, operator: str) -> None:
        """
        Increment the unique count for an operator.
        
        Args:
            operator: The operator who made the unique error
        """
        self.unique_by_op[operator] = self.unique_by_op.get(operator, 0) + 1
        self._update_operator_stats(operator, "unique")
        
    def add_qso(self, operator: str) -> None:
        """
        Increment the total QSO count for an operator.
        
        Args:
            operator: The operator who made the QSO
        """
        self.total_by_op[operator] = self.total_by_op.get(operator, 0) + 1
        if operator not in self.operator_stats:
            self.operator_stats[operator] = OperatorErrorStats(operator=operator)
        self.operator_stats[operator].total_qsos += 1
        
    def add_invalid_call(self, call: str) -> None:
        """
        Add an invalid callsign to the set of invalid calls.
        
        Args:
            call: The invalid callsign
        """
        self.invalid_calls.add(call)
        
    def calculate_error_percentages(self) -> None:
        """
        Calculate the error percentage for each operator.
        """
        for operator, total in self.total_by_op.items():
            if total > 0:
                # Use the total_errors from operator_stats instead of recalculating
                if operator in self.operator_stats:
                    errors = self.operator_stats[operator].total_errors
                    self.error_percentage_by_op[operator] = (errors / total) * 100
                    self.operator_stats[operator].error_percentage = (errors / total) * 100
                else:
                    # Fallback to calculating from individual error types if operator_stats is missing
                    nil = self.nil_by_op.get(operator, 0)
                    bad_call = self.bad_call_by_op.get(operator, 0)
                    bad = self.bad_exchange_by_op.get(operator, 0)
                    unique = self.unique_by_op.get(operator, 0)
                    errors = nil + bad_call + bad + unique
                    self.error_percentage_by_op[operator] = (errors / total) * 100
                    
    def _update_operator_stats(self, operator: str, error_type: str, band: Optional[str] = None) -> None:
        if operator not in self.operator_stats:
            self.operator_stats[operator] = OperatorErrorStats(operator=operator)

        stats = self.operator_stats[operator]

        if error_type == "nil":
            stats.nil_errors += 1
        elif error_type == "bad_call":
            stats.bad_call_errors += 1
        elif error_type == "bad_exchange":
            stats.bad_exchange_errors += 1
        elif error_type == "unique":
            stats.unique_errors += 1

        stats.total_errors = (
            stats.nil_errors + stats.bad_call_errors +
            stats.bad_exchange_errors + stats.unique_errors
        )

        if band:
            if band not in stats.band_stats:
                stats.band_stats[band] = BandErrorStats(band=band)
            bs = stats.band_stats[band]
            if error_type == "nil":
                bs.nil_errors += 1
            elif error_type == "bad_call":
                bs.bad_call_errors += 1
            elif error_type == "bad_exchange":
                bs.bad_exchange_errors += 1
            bs.total_errors = bs.nil_errors + bs.bad_call_errors + bs.bad_exchange_errors
