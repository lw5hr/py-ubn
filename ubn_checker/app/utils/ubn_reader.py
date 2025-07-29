#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
UBN Reader

This module defines the UbnReader class, which reads UBN files and analyzes QSOs for errors.
UBN (Unique, Bad, NIL) is a format used in amateur radio contests to report errors in QSOs.

Author: LW5HR
"""

import os
import re
from typing import List, Dict, Set, Optional

from ..models.qso import Qso
from ..models.ubn_result import UbnResult

class UbnReader:
    """
    Reader for UBN files.
    """
    
    def __init__(self):
        """
        Initialize the UBN reader.
        """
        # Regular expressions to match different sections of the UBN report
        self.nil_pattern = re.compile(r'^\s*(\d+)\s+PH\s+(\d{4}-\d{2}-\d{2})\s+(\d{4})\s+LP1H\s+(\d+)\s+(\S+)\s+(\d+)')
        self.incorrect_call_pattern = re.compile(r'^\s*(\d+)\s+PH\s+(\d{4}-\d{2}-\d{2})\s+(\d{4})\s+LP1H\s+(\d+)\s+(\S+)\s+(\d+)\s+correct\s+(\S+)')
        self.incorrect_exchange_pattern = re.compile(r'^\s*(\d+)\s+PH\s+(\d{4}-\d{2}-\d{2})\s+(\d{4})\s+LP1H\s+(\d+)\s+(\S+)\s+(\d+)\s+correct\s+(\d+)')
        
        # Patterns to extract operator information
        self.operators_pattern = re.compile(r'Operators:\s+(.*)')
        
        # Section markers
        self.nil_section = "Not In Log"
        self.incorrect_call_section = "Incorrect Call"
        self.incorrect_exchange_section = "Incorrect Exchange Information"
        
    def read_ubn_file(self, file_path: str, qsos: List[Qso]) -> UbnResult:
        """
        Read a UBN file and analyze QSOs for errors.
        
        Args:
            file_path: The path to the UBN file to read
            qsos: The list of QSOs to analyze
            
        Returns:
            A UbnResult object with the analysis results
        """
        result = UbnResult()
        
        # Create a dictionary of QSOs by callsign for faster lookup
        qso_dict = {}
        for qso in qsos:
            if qso.call not in qso_dict:
                qso_dict[qso.call] = []
            qso_dict[qso.call].append(qso)
            
            # Add the QSO to the total count for the operator
            result.add_qso(qso.operator)
        
        try:
            with open(file_path, 'r') as file:
                current_section = None
                operators = []
                
                for line in file:
                    line = line.strip()
                    
                    # Skip empty lines
                    if not line:
                        continue
                    
                    # Check for operators line
                    operators_match = self.operators_pattern.match(line)
                    if operators_match:
                        operators = operators_match.group(1).split()
                        print(f"Found operators: {operators}")
                        continue
                    
                    # Check for section headers
                    if self.nil_section in line:
                        current_section = "nil"
                        continue
                    elif self.incorrect_call_section in line:
                        current_section = "incorrect_call"
                        continue
                    elif self.incorrect_exchange_section in line:
                        current_section = "incorrect_exchange"
                        continue
                    
                    # Process lines based on current section
                    if current_section == "nil":
                        match = self.nil_pattern.match(line)
                        if match:
                            band, date, time, serial, call, exchange = match.groups()
                            # Determine which operator made this QSO
                            # For simplicity, we'll distribute errors evenly among operators
                            if operators:
                                operator = operators[hash(call) % len(operators)]
                                result.add_nil(operator)
                                result.add_invalid_call(call)
                    
                    elif current_section == "incorrect_call":
                        match = self.incorrect_call_pattern.match(line)
                        if match:
                            band, date, time, serial, call, exchange, correct_call = match.groups()
                            # Determine which operator made this QSO
                            if operators:
                                operator = operators[hash(call) % len(operators)]
                                result.add_bad_exchange(operator)
                                result.add_invalid_call(call)
                    
                    elif current_section == "incorrect_exchange":
                        match = self.incorrect_exchange_pattern.match(line)
                        if match:
                            band, date, time, serial, call, exchange, correct_exchange = match.groups()
                            # Determine which operator made this QSO
                            if operators:
                                operator = operators[hash(call) % len(operators)]
                                result.add_unique(operator)
                
                # If no operators were found in the file, use the operators from the QSOs
                if not operators:
                    operators = list(set(qso.operator for qso in qsos))
                
                # Make sure all operators have entries in the result
                for operator in operators:
                    if operator not in result.total_by_op:
                        result.add_qso(operator)
                
        except Exception as e:
            print(f"Error reading UBN file: {file_path}")
            print(e)
            
        # Calculate error percentages
        result.calculate_error_percentages()
        
        return result
