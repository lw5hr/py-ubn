#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Operator Error Statistics Model

This module defines the OperatorErrorStats class, which represents the error statistics for an operator.

Author: LW5HR
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

@dataclass
class OperatorErrorStats:
    """
    Represents the error statistics for an operator.
    
    Attributes:
        operator: The callsign or name of the operator
        nil_errors: Number of NIL errors made by the operator
        bad_exchange_errors: Number of bad exchange errors made by the operator
        unique_errors: Number of unique errors made by the operator
        total_errors: Total number of errors made by the operator
        total_qsos: Total number of QSOs made by the operator
        error_percentage: Percentage of QSOs with errors
    """
    operator: str
    nil_errors: int = 0
    bad_exchange_errors: int = 0
    unique_errors: int = 0
    total_errors: int = 0
    total_qsos: int = 0
    error_percentage: float = 0.0
    
    def __str__(self) -> str:
        """
        Return a string representation of the operator's error statistics.
        
        Returns:
            A string representation of the operator's error statistics
        """
        return (f"Operator: {self.operator}, "
                f"NIL: {self.nil_errors}, "
                f"Bad Exchange: {self.bad_exchange_errors}, "
                f"Unique: {self.unique_errors}, "
                f"Total Errors: {self.total_errors}, "
                f"Total QSOs: {self.total_qsos}, "
                f"Error %: {self.error_percentage:.2f}%")
