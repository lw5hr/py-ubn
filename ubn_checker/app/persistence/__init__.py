#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Checker Persistence Package

This package contains modules for database operations and data persistence,
including ORM models and database connection management.

Author: LW5HR
"""

# Import classes to expose at the package level
from .database import Database, QsoModel, WorkedAlsoModel, OperatorErrorStatsModel
from .database import qso_to_model, model_to_qso, operator_error_stats_to_model, model_to_operator_error_stats

# Define what's available when using "from persistence import *"
__all__ = [
    'Database', 'QsoModel', 'WorkedAlsoModel', 'OperatorErrorStatsModel',
    'qso_to_model', 'model_to_qso', 'operator_error_stats_to_model', 'model_to_operator_error_stats'
]
