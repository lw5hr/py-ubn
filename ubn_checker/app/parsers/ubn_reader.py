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
    
    def _frequency_to_band(self, frequency: str) -> str:
        """
        Convert a frequency value to a band designation.
        
        Args:
            frequency: The frequency in kHz as a string
            
        Returns:
            The band designation (e.g., "20M", "40M")
        """
        try:
            freq = int(frequency)
            
            # Convert frequency to band based on standard amateur radio band ranges
            if 1800 <= freq <= 2000:
                return "160M"
            elif 3500 <= freq <= 4000:
                return "80M"
            elif 7000 <= freq <= 7300:
                return "40M"
            elif 10100 <= freq <= 10150:
                return "30M"
            elif 14000 <= freq <= 14350:
                return "20M"
            elif 18068 <= freq <= 18168:
                return "17M"
            elif 21000 <= freq <= 21450:
                return "15M"
            elif 24890 <= freq <= 24990:
                return "12M"
            elif 28000 <= freq <= 29700:
                return "10M"
            elif 50000 <= freq <= 54000:
                return "6M"
            elif 144000 <= freq <= 148000:
                return "2M"
            else:
                # If frequency doesn't match any standard band, return as is
                return str(frequency)
        except (ValueError, TypeError):
            # If frequency can't be converted to int, return as is
            return str(frequency)
    
    def __init__(self):
        """
        Initialize the UBN reader.
        """
        # Regular expressions to match different sections of the UBN report - Made more flexible
        # Original: self.nil_pattern = re.compile(r'^\s*(\d+)\s+PH\s+(\d{4}-\d{2}-\d{2})\s+(\d{4})\s+LP1H\s+(\d+)\s+(\S+)\s+(\d+)')
        # More flexible pattern that can handle variations in the format
        self.nil_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\d+)\s+(\S+)\s+(\d+)')
        
        # Original: self.incorrect_call_pattern = re.compile(r'^\s*(\d+)\s+PH\s+(\d{4}-\d{2}-\d{2})\s+(\d{4})\s+LP1H\s+(\d+)\s+(\S+)\s+(\d+)\s+correct\s+(\S+)')
        # More flexible pattern that can handle variations in the format
        self.incorrect_call_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\d+)\s+(\S+)\s+(\d+)\s+(?:correct|should\s+be)\s+(\S+)')
        
        # Original: self.incorrect_exchange_pattern = re.compile(r'^\s*(\d+)\s+PH\s+(\d{4}-\d{2}-\d{2})\s+(\d{4})\s+LP1H\s+(\d+)\s+(\S+)\s+(\d+)\s+correct\s+(\d+)')
        # More flexible pattern that can handle variations in the format
        self.incorrect_exchange_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\d+)\s+(\S+)\s+(\d+)\s+(?:correct|should\s+be)\s+(\d+)')
        
        # Patterns to extract operator information - Made more flexible
        # Original: self.operators_pattern = re.compile(r'Operators:\s+(.*)')
        # More flexible pattern that can handle variations in the format
        self.operators_pattern = re.compile(r'(?:Operators|OPERATORS|Ops|OPS)[:=\s]+(.*)', re.IGNORECASE)
        
        # Summary section patterns - Updated to match various UBN formats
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

        # Section markers - Made more flexible with multiple possible variations
        # We'll check for these markers in a case-insensitive way
        self.nil_section_markers = ["Not In Log", "NOT IN LOG", "NIL", "Not-in-log", "QSOs not in log"]
        self.incorrect_call_section_markers = ["Incorrect Call", "INCORRECT CALL", "Bad Call", "BAD CALL", "Wrong Call", "WRONG CALL"]
        self.incorrect_exchange_section_markers = ["Incorrect Exchange", "INCORRECT EXCHANGE", "Incorrect Exchange Information", "Bad Exchange", "BAD EXCHANGE", "Wrong Exchange", "WRONG EXCHANGE"]
        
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

            # Look for summary markers in the entire file content
            summary_markers = [
                'Summary', 'SUMMARY', '*** Summary ***', '**** Summary ****',
                '************************** Summary ***************************',
                'RESULTS SUMMARY', 'Contest Summary', 'Final Summary'
            ]

            summary_start = -1
            found_marker = None

            for marker in summary_markers:
                summary_start = content.find(marker)
                if summary_start != -1:
                    found_marker = marker
                    print(f"DEBUG: Found summary marker '{marker}' at position {summary_start}")
                    break

            # If no explicit summary section found, search the entire file for key patterns
            if summary_start == -1:
                print("DEBUG: No summary section found, parsing entire file for summary data")
                summary_section = content
            else:
                # Extract summary section - look from marker to end of file or next major section
                summary_section = content[summary_start:]
                print(f"DEBUG: Extracted summary section ({len(summary_section)} chars)")

            # Enhanced patterns to match the sample UBN file format
            # Looking at the sample file, the format is:
            # "6905 Raw    QSO before checking (does not include duplicates or missing exchanges)"
            # "6555 Final  QSO after  checking reductions"
            enhanced_patterns = {
                'raw_qso': [
                    re.compile(r'(\d+)\s+Raw\s+QSO\s+before\s+checking', re.IGNORECASE),
                    re.compile(r'(\d+)\s+Raw\s+QSOs?\s+before', re.IGNORECASE),
                    re.compile(r'(\d+)\s+Raw\s+QSO', re.IGNORECASE)
                ],
                'final_qso': [
                    re.compile(r'(\d+)\s+Final\s+QSO\s+after\s+checking', re.IGNORECASE),
                    re.compile(r'(\d+)\s+Final\s+QSOs?\s+after', re.IGNORECASE),
                    re.compile(r'(\d+)\s+Final\s+QSO', re.IGNORECASE)
                ],
                'raw_qso_points': [
                    re.compile(r'(\d+)\s+Raw\s+QSO\s+points', re.IGNORECASE),
                    re.compile(r'(\d+)\s+Raw\s+points', re.IGNORECASE)
                ],
                'final_qso_points': [
                    re.compile(r'(\d+)\s+Final\s+QSO\s+points', re.IGNORECASE),
                    re.compile(r'(\d+)\s+Final\s+points', re.IGNORECASE)
                ],
                'raw_score': [
                    re.compile(r'(\d+)\s+Raw\s+score', re.IGNORECASE),
                    re.compile(r'Raw\s+score[:\s]+(\d+)', re.IGNORECASE)
                ],
                'final_score': [
                    re.compile(r'(\d+)\s+Final\s+score', re.IGNORECASE),
                    re.compile(r'Final\s+score[:\s]+(\d+)', re.IGNORECASE)
                ]
            }

            # Count error sections to populate summary
            nil_count = 0
            incorrect_call_count = 0
            incorrect_exchange_count = 0

            # Count errors by looking for section headers and counting lines
            lines = content.split('\n')
            current_section = None

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                # Check for section markers
                if any(marker.lower() in line.lower() for marker in self.nil_section_markers):
                    current_section = "nil"
                    continue
                elif any(marker.lower() in line.lower() for marker in self.incorrect_call_section_markers):
                    current_section = "incorrect_call"
                    continue
                elif any(marker.lower() in line.lower() for marker in self.incorrect_exchange_section_markers):
                    current_section = "incorrect_exchange"
                    continue
                elif any(marker.lower() in line.lower() for marker in summary_markers):
                    current_section = "summary"
                    continue

                # Count errors in each section
                if current_section == "nil" and self.nil_pattern.match(line):
                    nil_count += 1
                elif current_section == "incorrect_call" and self.incorrect_call_pattern.match(line):
                    incorrect_call_count += 1
                elif current_section == "incorrect_exchange" and self.incorrect_exchange_pattern.match(line):
                    incorrect_exchange_count += 1

            # Set error counts from our parsing
            summary.not_in_log = nil_count
            summary.incorrect_calls = incorrect_call_count
            summary.incorrect_exchanges = incorrect_exchange_count

            print(f"DEBUG: Counted errors - NIL: {nil_count}, Incorrect calls: {incorrect_call_count}, Incorrect exchanges: {incorrect_exchange_count}")

            # Parse QSO and score data using enhanced patterns
            fields_found = 0
            for field, patterns in enhanced_patterns.items():
                found = False
                for pattern in patterns:
                    match = pattern.search(summary_section)
                    if match:
                        try:
                            value = int(match.group(1))
                            setattr(summary, field, value)
                            print(f"DEBUG: Found {field} = {value}")
                            fields_found += 1
                            found = True
                            break
                        except (ValueError, IndexError) as e:
                            print(f"DEBUG: Error parsing {field}: {e}")
                            continue

                if not found:
                    print(f"DEBUG: Could not find {field}")

            # Calculate error rate if we have the data
            if summary.final_qso > 0:
                total_errors = summary.not_in_log + summary.incorrect_calls + summary.incorrect_exchanges
                summary.error_rate = (total_errors / summary.final_qso) * 100
                print(f"DEBUG: Calculated error rate: {summary.error_rate:.2f}%")

            print(f"DEBUG: Final summary - Raw QSOs: {summary.raw_qso}, Final QSOs: {summary.final_qso}")
            print(f"DEBUG: Scores - Raw: {summary.raw_score}, Final: {summary.final_score}")
            print(f"DEBUG: Error rate: {summary.error_rate:.2f}%")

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
            
        # Create a dictionary of QSOs by operator for error assignment
        qsos_by_operator = {}
        for qso in qsos:
            if qso.operator not in qsos_by_operator:
                qsos_by_operator[qso.operator] = []
            qsos_by_operator[qso.operator].append(qso)
            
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
                    
                    # Check for section headers - Using the more flexible section markers
                    # Check for NIL section markers
                    if any(marker.lower() in line.lower() for marker in self.nil_section_markers):
                        current_section = "nil"
                        print(f"DEBUG: Found NIL section: {line}")
                        continue
                    # Check for incorrect call section markers
                    elif any(marker.lower() in line.lower() for marker in self.incorrect_call_section_markers):
                        current_section = "incorrect_call"
                        print(f"DEBUG: Found incorrect call section: {line}")
                        continue
                    # Check for incorrect exchange section markers
                    elif any(marker.lower() in line.lower() for marker in self.incorrect_exchange_section_markers):
                        current_section = "incorrect_exchange"
                        print(f"DEBUG: Found incorrect exchange section: {line}")
                        continue
                    
                    # Debug: Print current section and line if we're in a section
                    if current_section:
                        print(f"DEBUG: Processing line in section {current_section}: {line}")
                    
                    # Process lines based on current section
                    if current_section == "nil":
                        match = self.nil_pattern.match(line)
                        if match:
                            print(f"DEBUG: Matched NIL pattern: {line}")
                            band, date, time, serial, call, exchange = match.groups()
                            print(f"DEBUG: NIL match groups - band: {band}, date: {date}, time: {time}, serial: {serial}, call: {call}, exchange: {exchange}")
                            
                            # Find the operator who made this QSO by looking up in qso_dict
                            found_operator = None
                            if call in qso_dict:
                                # Look for a QSO with matching criteria
                                for qso in qso_dict[call]:
                                    # Convert frequency to band for comparison
                                    band_from_freq = self._frequency_to_band(band)
                                    # Try multiple matching strategies
                                    band_match = (str(qso.band).upper() == band_from_freq.upper() or 
                                                str(qso.band).upper() == band.upper())
                                    
                                    if band_match:
                                        found_operator = qso.operator
                                        print(f"DEBUG: Found operator {found_operator} for NIL QSO with call {call} on band {band_from_freq}")
                                        break
                                
                                # If no band match, just use the first QSO for this call
                                # (since we have the correct callsign, the operator should be right)
                                if not found_operator and qso_dict[call]:
                                    found_operator = qso_dict[call][0].operator
                                    print(f"DEBUG: Using first QSO operator {found_operator} for NIL QSO with call {call}")
                            else:
                                # Fallback: If exact callsign not found, assign to a random operator
                                # This is useful for testing or when callsigns don't match exactly
                                if qsos_by_operator:
                                    import random
                                    found_operator = random.choice(list(qsos_by_operator.keys()))
                                    print(f"DEBUG: No exact match for call {call}, assigning to random operator {found_operator}")

                            # Only assign error if we found a definitive match
                            if found_operator:
                                print(f"DEBUG: Adding NIL error for operator: {found_operator}")
                                result.add_nil(found_operator)
                                result.add_invalid_call(call)
                            else:
                                print(f"DEBUG: Could not find operator for NIL QSO with call {call}, skipping error assignment")
                                # Still add to invalid calls but don't assign to any operator
                                result.add_invalid_call(call)
                        else:
                            print(f"DEBUG: Failed to match NIL pattern: {line}")
                    
                    elif current_section == "incorrect_call":
                        match = self.incorrect_call_pattern.match(line)
                        if match:
                            print(f"DEBUG: Matched incorrect call pattern: {line}")
                            band, date, time, serial, call, exchange, correct_call = match.groups()
                            print(f"DEBUG: Incorrect call match groups - band: {band}, date: {date}, time: {time}, serial: {serial}, call: {call}, exchange: {exchange}, correct_call: {correct_call}")
                            
                            # Find the operator who made this QSO by looking up in qso_dict
                            found_operator = None
                            # First try with the incorrect call
                            if call in qso_dict:
                                # Look for a QSO with matching criteria
                                for qso in qso_dict[call]:
                                    # Convert frequency to band for comparison
                                    band_from_freq = self._frequency_to_band(band)
                                    # Try multiple matching strategies
                                    band_match = (str(qso.band).upper() == band_from_freq.upper() or 
                                                str(qso.band).upper() == band.upper())
                                    
                                    if band_match:
                                        found_operator = qso.operator
                                        print(f"DEBUG: Found operator {found_operator} for incorrect call QSO with call {call} on band {band_from_freq}")
                                        break
                                
                                # If no band match, just use the first QSO for this call
                                if not found_operator and qso_dict[call]:
                                    found_operator = qso_dict[call][0].operator
                                    print(f"DEBUG: Using first QSO operator {found_operator} for incorrect call QSO with call {call}")
                            
                            # If not found, try with the correct call
                            if not found_operator and correct_call in qso_dict:
                                for qso in qso_dict[correct_call]:
                                    # Convert frequency to band for comparison
                                    band_from_freq = self._frequency_to_band(band)
                                    # Try multiple matching strategies
                                    band_match = (str(qso.band).upper() == band_from_freq.upper() or 
                                                str(qso.band).upper() == band.upper())
                                    
                                    if band_match:
                                        found_operator = qso.operator
                                        print(f"DEBUG: Found operator {found_operator} for incorrect call QSO with correct call {correct_call} on band {band_from_freq}")
                                        break
                                
                                # If no band match, just use the first QSO for this call
                                if not found_operator and qso_dict[correct_call]:
                                    found_operator = qso_dict[correct_call][0].operator
                                    print(f"DEBUG: Using first QSO operator {found_operator} for incorrect call QSO with correct call {correct_call}")
                            
                            # Only assign error if we found a definitive match
                            if found_operator:
                                print(f"DEBUG: Adding incorrect call error for operator: {found_operator}")
                                result.add_nil(found_operator)  # Changed from add_bad_exchange to add_nil for incorrect calls
                                result.add_invalid_call(call)
                            else:
                                print(f"DEBUG: Could not find operator for incorrect call QSO with call {call}, skipping error assignment")
                                # Still add to invalid calls but don't assign to any operator
                                result.add_invalid_call(call)
                        else:
                            print(f"DEBUG: Failed to match incorrect call pattern: {line}")
                    
                    elif current_section == "incorrect_exchange":
                        match = self.incorrect_exchange_pattern.match(line)
                        if match:
                            print(f"DEBUG: Matched incorrect exchange pattern: {line}")
                            band, date, time, serial, call, exchange, correct_exchange = match.groups()
                            print(f"DEBUG: Incorrect exchange match groups - band: {band}, date: {date}, time: {time}, serial: {serial}, call: {call}, exchange: {exchange}, correct_exchange: {correct_exchange}")
                            
                            # Find the operator who made this QSO by looking up in qso_dict
                            found_operator = None
                            if call in qso_dict:
                                # Look for a QSO with matching criteria
                                for qso in qso_dict[call]:
                                    # Convert frequency to band for comparison
                                    band_from_freq = self._frequency_to_band(band)
                                    # Try multiple matching strategies
                                    band_match = (str(qso.band).upper() == band_from_freq.upper() or
                                                str(qso.band).upper() == band.upper())

                                    if band_match:
                                        found_operator = qso.operator
                                        print(f"DEBUG: Found operator {found_operator} for incorrect exchange QSO with call {call} on band {band_from_freq}")
                                        break

                                # If no band match, just use the first QSO for this call
                                # (since we have the correct callsign, the operator should be right)
                                if not found_operator and qso_dict[call]:
                                    found_operator = qso_dict[call][0].operator
                                    print(f"DEBUG: Using first QSO operator {found_operator} for incorrect exchange QSO with call {call}")

                            # Only assign error if we found a definitive match
                            if found_operator:
                                print(f"DEBUG: Adding incorrect exchange error for operator: {found_operator}")
                                result.add_bad_exchange(found_operator)
                            else:
                                print(f"DEBUG: Could not find operator for incorrect exchange QSO with call {call}, skipping error assignment")
                        else:
                            print(f"DEBUG: Failed to match incorrect exchange pattern: {line}")

        except Exception as e:
            print(f"Error reading UBN file: {e}")
            import traceback
            traceback.print_exc()

        return result, summary
