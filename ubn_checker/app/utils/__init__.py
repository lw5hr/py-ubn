#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Checker Utilities Package

This package contains utility functions and classes used throughout the application.

DEPRECATION NOTICE:
Several modules have been moved to more appropriate packages:
- adif_parser.py and adif_reader.py have been moved to the parsers package
- ubn_reader.py has been moved to the parsers package
- database.py has been moved to the persistence package

Please update your imports to use the new locations.

Author: LW5HR
"""

# Import from new locations to maintain backward compatibility
from ..parsers import AdifParser, AdifReader, UbnReader
from ..persistence import Database
from .ai_error_analyzer import AIErrorAnalyzer

# Define what's available when using "from utils import *"
__all__ = ['AdifParser', 'AdifReader', 'UbnReader', 'Database', 'AIErrorAnalyzer']
