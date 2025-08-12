#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Checker Parsers Package

This package contains modules for parsing different file formats used in amateur radio contests,
including ADIF (Amateur Data Interchange Format) and UBN (Unique, Bad, NIL) files.

Author: LW5HR
"""

# Import classes to expose at the package level
from .adif_parser import AdifParser
from .adif_reader import AdifReader
from .ubn_reader import UbnReader

# Define what's available when using "from parsers import *"
__all__ = ['AdifParser', 'AdifReader', 'UbnReader']
