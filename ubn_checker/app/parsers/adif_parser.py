#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ADIF Parser

This module defines the AdifParser class, which parses ADIF records and creates Qso objects.
ADIF (Amateur Data Interchange Format) is a standard format for exchanging amateur radio contact information.

Author: LW5HR
"""

import re
from datetime import datetime, date, time
from typing import Dict, Optional, Any

from ..models.qso import Qso

class AdifParser:
    """
    Parser for ADIF records.
    """
    
    def __init__(self):
        """
        Initialize the ADIF parser.
        """
        # Regular expression to match ADIF fields
        # Format: <FIELD_NAME:LENGTH>VALUE
        self.field_pattern = re.compile(r'<([^:]+):(\d+)(?::[^>]*)?>([^<]*)')
        
    def parse_line(self, line: str) -> Optional[Qso]:
        """
        Parse an ADIF record line and create a Qso object.
        
        Args:
            line: The ADIF record line to parse
            
        Returns:
            A Qso object if the line contains a valid ADIF record, None otherwise
        """
        if not line or "<EOR>" not in line.upper():
            return None
            
        # Extract all fields from the line
        fields = self._extract_fields(line)
        
        # Check if required fields are present
        required_fields = ['CALL', 'QSO_DATE', 'TIME_ON', 'BAND', 'MODE', 'OPERATOR']
        for field in required_fields:
            if field not in fields:
                print(f"Missing required field: {field}")
                return None
                
        # Parse date and time
        try:
            qso_date = self._parse_date(fields['QSO_DATE'])
            time_on = self._parse_time(fields['TIME_ON'])
        except ValueError as e:
            print(f"Error parsing date/time: {e}")
            return None
            
        # Create and return the Qso object
        return Qso(
            call=fields['CALL'],
            date=qso_date,
            time=time_on,
            band=fields['BAND'],
            freq=fields.get('FREQ'),
            mode=fields['MODE'],
            operator=fields['OPERATOR'],
            exchange_tx=fields.get('STX_STRING'),
            exchange_rx=fields.get('SRX_STRING'),
            frequency=fields.get('FREQ'),
            rst_received=fields.get('RST_RCVD'),
            rst_sent=fields.get('RST_SENT'),
            cq_zone=fields.get('MY_CQ_ZONE'),
            itu_zone=fields.get('MY_ITU_ZONE'),
            state=fields.get('STATE'),
            qth_locator=fields.get('MY_GRIDSQUARE'),
            contest_id=fields.get('CONTEST_ID'),
            station_id=fields.get('APP_DXLOG_STNID'),
        )
        
    def _extract_fields(self, line: str) -> Dict[str, str]:
        """
        Extract all fields from an ADIF record line.
        
        Args:
            line: The ADIF record line to parse
            
        Returns:
            A dictionary mapping field names to values
        """
        fields = {}
        for match in self.field_pattern.finditer(line):
            field_name, length, value = match.groups()
            fields[field_name.upper()] = value.strip()
        return fields
        
    def _parse_date(self, date_str: str) -> date:
        """
        Parse an ADIF date string (YYYYMMDD) into a date object.
        
        Args:
            date_str: The ADIF date string to parse
            
        Returns:
            A date object
            
        Raises:
            ValueError: If the date string is invalid
        """
        if len(date_str) != 8:
            raise ValueError(f"Invalid date format: {date_str}")
            
        year = int(date_str[0:4])
        month = int(date_str[4:6])
        day = int(date_str[6:8])
        
        return date(year, month, day)
        
    def _parse_time(self, time_str: str) -> time:
        """
        Parse an ADIF time string (HHMMSS) into a time object.
        
        Args:
            time_str: The ADIF time string to parse
            
        Returns:
            A time object
            
        Raises:
            ValueError: If the time string is invalid
        """
        # Handle both HHMM and HHMMSS formats
        if len(time_str) not in [4, 6]:
            raise ValueError(f"Invalid time format: {time_str}")
            
        hour = int(time_str[0:2])
        minute = int(time_str[2:4])
        second = int(time_str[4:6]) if len(time_str) == 6 else 0
        
        return time(hour, minute, second)
