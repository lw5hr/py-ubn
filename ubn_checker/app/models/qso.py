#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
QSO Model

This module defines the Qso class, which represents a QSO (contact) in amateur radio.

Author: LW5HR
"""

from dataclasses import dataclass, field
from datetime import date, time
from typing import List, Dict, Optional

@dataclass
class Qso:
    """
    Represents a QSO (contact) in amateur radio.
    
    Attributes:
        call: The callsign of the contacted station
        date: The date of the QSO
        time: The time of the QSO
        band: The frequency band used for the QSO
        mode: The mode used for the QSO (e.g., CW, SSB, FT8)
        operator: The operator who made the QSO
        exchange_tx: The exchange sent to the contacted station
        exchange_rx: The exchange received from the contacted station
        frequency: The exact frequency of the QSO
        rst_received: The RST report received from the contacted station
        rst_sent: The RST report sent to the contacted station
        cq_zone: The CQ zone of the contacted station
        itu_zone: The ITU zone of the contacted station
        state: The state of the contacted station
        qth_locator: The grid locator of the contacted station
        contest_id: The ID of the contest this QSO was made during
        worked_also: List of other QSOs with the same station on different bands
    """
    call: str
    date: date
    time: time
    band: str
    mode: str
    operator: str
    exchange_tx: Optional[str] = None
    exchange_rx: Optional[str] = None
    frequency: Optional[str] = None
    rst_received: Optional[str] = None
    rst_sent: Optional[str] = None
    cq_zone: Optional[str] = None
    itu_zone: Optional[str] = None
    state: Optional[str] = None
    qth_locator: Optional[str] = None
    contest_id: Optional[str] = None
    station_id: Optional[str] = None   # e.g. RUN1, RUN2, INBAND1
    worked_also: List["Qso"] = field(default_factory=list)
    freq: Optional[str] = None
    
    def add_worked_also(self, qso: "Qso") -> None:
        """
        Add a QSO to the worked_also list.
        
        Args:
            qso: The QSO to add to the worked_also list
        """
        self.worked_also.append(qso)
        
    def __str__(self) -> str:
        """
        Return a string representation of the QSO.
        
        Returns:
            A string representation of the QSO
        """
        return f"{self.frequency},{self.mode},{self.date},{self.time},{self.call},{self.operator}"


def unique_qsos(qsos: List["Qso"]) -> List["Qso"]:
    """
    Return the QSOs without dupes, in time order.

    A dupe is a QSO with the same call, band and mode as an earlier one; only the
    first QSO counts. This matches the UBN report's "Raw QSO" count, which does
    not include duplicates.
    """
    seen = set()
    result = []
    for qso in sorted(qsos, key=lambda q: (q.date, q.time)):
        key = (qso.call.upper(), str(qso.band).upper(), str(qso.mode).upper())
        if key in seen:
            continue
        seen.add(key)
        result.append(qso)
    return result
