#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from dataclasses import dataclass

@dataclass
class LostMultiplier:
    operator: str       # operator who made the QSO (from ADIF match)
    band: str           # band derived from frequency
    date: str
    time: str
    mode: str
    logged_call: str    # what the operator logged
    correct_call: str   # correct call/value (empty when not provided)
    reason: str         # "Busted Call", "Incorrect Exchange", "Not in Log"
