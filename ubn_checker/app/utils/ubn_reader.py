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
from typing import List, Dict, Set, Optional, Tuple

from ..models.qso import Qso
from ..models.ubn_result import UbnResult
from ..models.ubn_summary import UbnSummary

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
        
        # Summary section patterns - Updated to match exact UBN format
        self.summary_patterns = {
            'raw_qso': re.compile(r'\s*(\d+)\s+Raw\s+QSO\s+before\s+checking'),
            'final_qso': re.compile(r'\s*(\d+)\s+Final\s+QSO\s+after\s+checking'),
            'raw_qso_points': re.compile(r'\s*(\d+)\s+Raw\s+QSO\s+points'),
            'final_qso_points': re.compile(r'\s*(\d+)\s+Final\s+QSO\s+points'),
            'raw_mults': re.compile(r'\s*(\d+)\s+Raw\s+mults'),
            'final_mults': re.compile(r'\s*(\d+)\s+Final\s+mults'),
            'raw_score': re.compile(r'\s*(\d+)\s+Raw\s+score'),
            'final_score': re.compile(r'\s*(\d+)\s+Final\s+score'),
            'error_rate': re.compile(r'\s*(\d+\.?\d*)\%\s+error\s+rate'),
            'score_reduction': re.compile(r'\s*(\d+\.?\d*)\%\s+score\s+reduction'),
            'not_in_log': re.compile(r'\s*(\d+)\s+\([^)]*\)\s+not\s+in\s+log'),
            'incorrect_calls': re.compile(r'\s*(\d+)\s+\([^)]*\)\s+incorrect\s+calls'),
            'incorrect_exchanges': re.compile(r'\s*(\d+)\s+\([^)]*\)\s+incorrect\s+exchanges'),
            'missing_exchanges': re.compile(r'\s*(\d+)\s+\([^)]*\)\s+missing\s+exchanges'),
            'duplicates_removed': re.compile(r'\s*(\d+)\s+\([^)]*\)\s+duplicates\s+removed'),
            'calls_unique': re.compile(r'\s*(\d+)\s+\([^)]*\)\s+calls\s+unique')
        }

        # Section markers
        self.nil_section = "Not In Log"
        self.incorrect_call_section = "Incorrect Call"
        self.incorrect_exchange_section = "Incorrect Exchange Information"
        
    def parse_summary_section(self, file_path: str) -> UbnSummary:
        """
        Parse the summary section of a UBN file.

        Args:
            file_path: Path to the UBN file

        Returns:
            UbnSummary object with parsed statistics
        """
        summary = UbnSummary()

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
                content = file.read()

            print(f"DEBUG: Parsing UBN file: {file_path}")
            print(f"DEBUG: File size: {len(content)} characters")

            # Find summary section - look for various possible markers
            summary_markers = [
                'Summary', 'SUMMARY', '*** Summary ***', '**** Summary ****',
                '************************** Summary ***************************',
                'RESULTS SUMMARY', 'Contest Summary', 'Final Summary',
                'Raw QSO', 'Final QSO'  # Look for these key indicators
            ]

            summary_start = -1
            found_marker = None

            for marker in summary_markers:
                summary_start = content.find(marker)
                if summary_start != -1:
                    found_marker = marker
                    print(f"DEBUG: Found summary marker '{marker}' at position {summary_start}")
                    break

            if summary_start == -1:
                print("DEBUG: No summary section found, trying to parse entire file")
                summary_section = content
            else:
                # Extract summary section (look for next major section or end of file)
                summary_section = content[summary_start:summary_start + 5000]
                print(f"DEBUG: Extracted summary section ({len(summary_section)} chars)")

            # More flexible patterns that can handle various UBN formats
            flexible_patterns = {
                'raw_qso': [
                    re.compile(r'(\d+)\s+Raw\s+QSO', re.IGNORECASE),
                    re.compile(r'Raw\s+QSO[:\s]+(\d+)', re.IGNORECASE),
                    re.compile(r'(\d+)\s+raw\s+qso', re.IGNORECASE)
                ],
                'final_qso': [
                    re.compile(r'(\d+)\s+Final\s+QSO', re.IGNORECASE),
                    re.compile(r'Final\s+QSO[:\s]+(\d+)', re.IGNORECASE),
                    re.compile(r'(\d+)\s+final\s+qso', re.IGNORECASE)
                ],
                'raw_score': [
                    re.compile(r'(\d+)\s+Raw\s+score', re.IGNORECASE),
                    re.compile(r'Raw\s+score[:\s]+(\d+)', re.IGNORECASE),
                    re.compile(r'(\d+)\s+raw\s+score', re.IGNORECASE)
                ],
                'final_score': [
                    re.compile(r'(\d+)\s+Final\s+score', re.IGNORECASE),
                    re.compile(r'Final\s+score[:\s]+(\d+)', re.IGNORECASE),
                    re.compile(r'(\d+)\s+final\s+score', re.IGNORECASE)
                ],
                'error_rate': [
                    re.compile(r'(\d+\.?\d*)\%?\s+error\s+rate', re.IGNORECASE),
                    re.compile(r'error\s+rate[:\s]+(\d+\.?\d*)\%?', re.IGNORECASE)
                ],
                'not_in_log': [
                    re.compile(r'(\d+)\s+\([^)]*\)\s+not\s+in\s+log', re.IGNORECASE),
                    re.compile(r'(\d+)\s+not\s+in\s+log', re.IGNORECASE),
                    re.compile(r'not\s+in\s+log[:\s]+(\d+)', re.IGNORECASE)
                ],
                'incorrect_calls': [
                    re.compile(r'(\d+)\s+\([^)]*\)\s+incorrect\s+calls?', re.IGNORECASE),
                    re.compile(r'(\d+)\s+incorrect\s+calls?', re.IGNORECASE),
                    re.compile(r'incorrect\s+calls?[:\s]+(\d+)', re.IGNORECASE)
                ],
                'incorrect_exchanges': [
                    re.compile(r'(\d+)\s+\([^)]*\)\s+incorrect\s+exchanges?', re.IGNORECASE),
                    re.compile(r'(\d+)\s+incorrect\s+exchanges?', re.IGNORECASE),
                    re.compile(r'incorrect\s+exchanges?[:\s]+(\d+)', re.IGNORECASE)
                ]
            }

            # Parse each field with multiple pattern attempts
            fields_found = 0
            for field, patterns in flexible_patterns.items():
                found = False
                for pattern in patterns:
                    match = pattern.search(summary_section)
                    if match:
                        try:
                            value = match.group(1)
                            if field in ['error_rate', 'score_reduction']:
                                setattr(summary, field, float(value))
                            else:
                                setattr(summary, field, int(value))
                            print(f"DEBUG: Found {field} = {value}")
                            fields_found += 1
                            found = True
                            break
                        except (ValueError, IndexError) as e:
                            print(f"DEBUG: Error parsing {field}: {e}")
                            continue

                if not found:
                    print(f"DEBUG: Could not find {field}")

            print(f"DEBUG: Total fields found: {fields_found}")

            # If we found very few fields, try to extract any numbers from the file
            if fields_found < 3:
                print("DEBUG: Few fields found, attempting fallback parsing")
                lines = summary_section.split('\n')
                for line in lines:
                    line = line.strip()
                    if 'qso' in line.lower() and any(char.isdigit() for char in line):
                        print(f"DEBUG: Potential QSO line: {line}")
                    if 'error' in line.lower() and any(char.isdigit() for char in line):
                        print(f"DEBUG: Potential error line: {line}")

        except Exception as e:
            print(f"Error parsing summary section: {e}")
            import traceback
            traceback.print_exc()

        return summary

    def read_ubn_file(self, file_path: str, qsos: List[Qso]) -> Tuple[UbnResult, UbnSummary]:
        """
        Read a UBN file and analyze QSOs for errors.
        
        Args:
            file_path: The path to the UBN file to read
            qsos: The list of QSOs to analyze
            
        Returns:
            A tuple of (UbnResult object with analysis results, UbnSummary with file statistics)
        """
        result = UbnResult()
        summary = self.parse_summary_section(file_path)

        # Create a dictionary of QSOs by callsign for faster lookup
        qso_dict = {}
        for qso in qsos:
            if qso.call not in qso_dict:
                qso_dict[qso.call] = []
            qso_dict[qso.call].append(qso)
            
            # Add the QSO to the total count for the operator
            result.add_qso(qso.operator)
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as file:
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
        
        return result, summary
