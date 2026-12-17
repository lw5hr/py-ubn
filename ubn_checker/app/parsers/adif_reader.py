#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ADIF Reader

This module defines the AdifReader class, which reads ADIF files and creates a list of Qso objects.
ADIF (Amateur Data Interchange Format) is a standard format for exchanging amateur radio contact information.

Author: LW5HR
"""

import os
from typing import Dict, List, Optional

from ..models.qso import Qso
from .adif_parser import AdifParser

class AdifReader:
    """
    Reader for ADIF files.
    """
    
    def __init__(self, file_path: str):
        """
        Initialize the ADIF reader.
        
        Args:
            file_path: The path to the ADIF file to read
        """
        self.file_path = file_path
        self.list = []
        
    def read(self) -> List[Qso]:
        """
        Read the ADIF file and create a list of Qso objects.
        
        Returns:
            A list of Qso objects
        """
        parser = AdifParser()
        
        try:
            with open(self.file_path, 'r') as file:
                read_flag = False
                got_record = False
                record = ""
                
                for line in file:
                    line = line.strip()
                    
                    # Skip lines until we find the end of header
                    if "<EOH>" in line.upper():
                        read_flag = True
                    elif read_flag:
                        record += line
                        if "<EOR>" in line.upper():
                            got_record = True
                    
                    if got_record:
                        try:
                            qso = parser.parse_line(record.replace("\n", "\\n").upper())
                            if qso:
                                self.list.append(qso)
                                self._set_other_bands_if_exist(qso)
                        except Exception as e:
                            print(f"Error parsing record: {record}")
                            print(e)
                        finally:
                            record = ""
                            got_record = False
        except Exception as e:
            print(f"Error reading ADIF file: {self.file_path}")
            print(e)
            
        return self.list
    
    def _set_other_bands_if_exist(self, qso: Qso) -> None:
        """
        Check if the station has been worked on other bands and update the worked_also list.
        
        Args:
            qso: The QSO to check
        """
        # Compare only with QSOs of the same call (a full scan of self.list is
        # O(n^2) and took seconds on big logs).
        for existing_qso in self._qsos_by_call().get(qso.call.upper(), []):
            if existing_qso is not qso and existing_qso.band and qso.band != existing_qso.band:
                existing_qso.add_worked_also(qso)
                qso.add_worked_also(existing_qso)

    def _qsos_by_call(self) -> Dict[str, List[Qso]]:
        """
        QSOs in self.list indexed by call. The index follows self.list: QSOs
        appended since the last call are added, and it is rebuilt if the list
        was replaced or shortened.
        """
        if (getattr(self, "_indexed_list", None) is not self.list
                or self._indexed_count > len(self.list)):
            self._indexed_list = self.list
            self._indexed_count = 0
            self._by_call = {}
        for qso in self.list[self._indexed_count:]:
            self._by_call.setdefault(qso.call.upper(), []).append(qso)
        self._indexed_count = len(self.list)
        return self._by_call
