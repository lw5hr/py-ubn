#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from dataclasses import dataclass, field

@dataclass
class ErrorQso:
    operator: str
    call: str
    band: str
    date: str
    time: str
    mode: str
    error_type: str      # "NIL", "Bad Call", "Bad Exchange"
    exchange: str = ""
    correct: str = ""    # correct call or correct exchange (empty when not provided)
    station: str = ""    # "Run", "Inband", or "" if unknown
