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
from datetime import datetime
from typing import List, Dict, Set, Optional, Tuple

from ..models.qso import Qso
from ..models.ubn_result import UbnResult
from ..models.ubn_summary import UbnSummary

class UbnReader:
    """
    Reader for UBN files.
    """
    
    def _classify_station(self, station_id: Optional[str]) -> str:
        """Return 'Run', 'Inband', or '' based on APP_DXLOG_STNID value."""
        if not station_id:
            return ""
        sid = station_id.upper()
        if sid.startswith("INBAND"):
            return "Inband"
        if sid.startswith("RUN"):
            return "Run"
        return ""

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

    # Maximum difference (minutes) between the UBN time and the ADIF time
    # for a QSO to be considered the same contact.
    TIME_TOLERANCE_MINUTES = 2

    def _find_qso(self, qso_dict: Dict[str, List[Qso]], calls: List[str],
                  freq: str, band: str, date_str: str, time_str: str) -> Optional[Qso]:
        """
        Find the ADIF QSO that a UBN line refers to.

        For each candidate call (in order), prefer the QSO on the same band whose
        date/time is closest to the UBN line, within TIME_TOLERANCE_MINUTES.
        If none is that close, fall back to the closest QSO on the same band,
        then to the closest QSO on any band. Matching by time matters when the
        same call was worked more than once on a band (e.g. dupes by different
        operators): the first QSO found is not necessarily the right one.

        Args:
            qso_dict: QSOs indexed by call
            calls: Calls to try, in order (logged call, then correct call)
            freq: The frequency field from the UBN line (kHz)
            band: The band derived from that frequency
            date_str: UBN date, YYYY-MM-DD
            time_str: UBN time, HHMM

        Returns:
            The matching Qso, or None if no QSO with any of the calls exists
        """
        try:
            ubn_dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H%M")
        except ValueError:
            ubn_dt = None

        def distance(qso: Qso) -> float:
            if ubn_dt is None:
                return 0.0
            try:
                qso_dt = datetime.combine(qso.date, qso.time).replace(second=0, microsecond=0)
            except (TypeError, AttributeError):
                return float("inf")
            return abs((qso_dt - ubn_dt).total_seconds()) / 60

        tolerance = self.TIME_TOLERANCE_MINUTES
        fallback = None
        for call in calls:
            candidates = qso_dict.get(call) if call else None
            if not candidates:
                continue
            same_band = [q for q in candidates
                         if str(q.band).upper() in (band.upper(), str(freq).upper())]
            if same_band:
                best = min(same_band, key=distance)
                if distance(best) <= tolerance:
                    return best
                if fallback is None:
                    fallback = best
            elif fallback is None:
                fallback = min(candidates, key=distance)
        return fallback

    def __init__(self):
        """
        Initialize the UBN reader.
        """
        # Regular expressions to match different sections of the UBN report - Made more flexible
        # nil_pattern: freq mode date time our_call our_exchange their_call their_exchange
        # Exchange fields use (\S+) to support both numeric serials (WPX) and state/province codes (ARRL)
        self.nil_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\S+)\s+(\S+)\s+(\S+)')
        
        # incorrect_call_pattern: matches lines that have a known correct call at the end
        self.incorrect_call_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\S+)\s+(\S+)\s+(\S+)\s+(?:correct|should\s+be)\s+(\S+)')
        
        # incorrect_call_only_pattern: matches lines where no correct call is provided
        self.incorrect_call_only_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\S+)\s+(\S+)\s+(\S+)\s+incorrect\s+(?:call|exchange)')
        
        # incorrect_exchange_pattern: exchange fields use (\S+) to support both digits (WPX) and state codes (ARRL)
        self.incorrect_exchange_pattern = re.compile(r'^\s*(\d+)\s+\w+\s+(\S+)\s+(\d+)\s+\w+\s+(\S+)\s+(\S+)\s+(\S+)\s+(?:correct|should\s+be)\s+(\S+)')
        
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

        # Sections that appear AFTER the error sections (informational only).
        # When encountered, stop counting errors so they don't bleed into these sections.
        # Both ARRL and WPX have "Stations Copying ... Incorrectly" sections with
        # "correct XXX" lines that would otherwise match exchange/call patterns.
        self.non_error_section_markers = [
            "unique calls",           # "Unique Calls Receiving Credit"
            "multipliers by band",    # ARRL multiplier list
            "multipliers",            # WPX multiplier list (order matters: check longer first)
            "band change violations", # WPX multi-op rule
            "stations copying",       # "Stations Copying LP1H Exchange Incorrectly", etc.
            "stations receiving",     # "Stations Receiving Not In Log From LP1H"
        ]

        # Lost Multipliers section markers (handled separately from non_error_section_markers)
        self.lost_mult_section_markers = ["lost multipliers"]

        # Pattern for Lost Multiplier lines — same structure as error QSO lines
        # freq  mode  date  time  our_call  our_exchange  their_call  their_exchange  rest
        self.lost_mult_pattern = re.compile(
            r'^\s*(\d+)\s+(\w+)\s+(\S+)\s+(\d+)\s+\S+\s+(\S+)\s+(\S+)\s+(\S+)\s+(.*)'
        )
        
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
                ],
                'raw_mults': [
                    re.compile(r'(\d+)\s+Raw\s+mults', re.IGNORECASE)
                ],
                'final_mults': [
                    re.compile(r'(\d+)\s+Final\s+mults', re.IGNORECASE)
                ],
                'duplicates_removed': [
                    re.compile(r'(\d+)\s+\([^)]*\)\s+duplicates\s+removed', re.IGNORECASE)
                ],
                'calls_unique': [
                    re.compile(r'(\d+)\s+\([^)]*\)\s+calls\s+unique', re.IGNORECASE)
                ],
                'missing_exchanges': [
                    re.compile(r'(\d+)\s+\([^)]*\)\s+missing\s+exchanges', re.IGNORECASE)
                ],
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

                # Check for section markers - guard against data lines (ARRL lines with
                # "incorrect call" at the end would otherwise falsely re-trigger detection).
                # Also exclude "Stations Receiving Not In Log..." headers from nil detection.
                is_qso_line = bool(re.match(r'^\s*\d+\s+\w+\s+\d{4}-\d{2}-\d{2}', line))
                if not is_qso_line:
                    line_lower = line.lower()
                    # Nil: exclude lines that contain "stations" to avoid matching
                    # "Stations Receiving Not In Log From LP1H" section headers
                    if (any(marker.lower() in line_lower for marker in self.nil_section_markers)
                            and 'stations' not in line_lower):
                        current_section = "nil"
                        continue
                    elif any(marker.lower() in line_lower for marker in self.incorrect_call_section_markers):
                        current_section = "incorrect_call"
                        continue
                    elif any(marker.lower() in line_lower for marker in self.incorrect_exchange_section_markers):
                        current_section = "incorrect_exchange"
                        continue
                    elif any(marker.lower() in line_lower for marker in summary_markers):
                        current_section = "summary"
                        continue
                    elif any(marker in line_lower for marker in self.non_error_section_markers):
                        current_section = "other"
                        continue

                # Count errors in each section
                if current_section == "nil" and self.nil_pattern.match(line):
                    nil_count += 1
                elif current_section == "incorrect_call" and (
                        self.incorrect_call_pattern.match(line) or
                        self.incorrect_call_only_pattern.match(line)):
                    incorrect_call_count += 1
                elif current_section == "incorrect_exchange" and (
                        self.incorrect_exchange_pattern.match(line) or
                        self.incorrect_call_only_pattern.match(line)):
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
            # UBN files define error rate as errors / raw_qso (not final_qso)
            if summary.raw_qso > 0:
                total_errors = summary.not_in_log + summary.incorrect_calls + summary.incorrect_exchanges
                summary.error_rate = (total_errors / summary.raw_qso) * 100
                print(f"DEBUG: Calculated error rate: {summary.error_rate:.2f}%")

            # Score reduction is a percentage with decimals, e.g. "6.5% score reduction"
            m = re.search(r'(\d+(?:\.\d+)?)%\s+score\s+reduction', summary_section, re.IGNORECASE)
            if m:
                summary.score_reduction = float(m.group(1))
            elif summary.raw_score > 0 and summary.final_score > 0:
                summary.score_reduction = (summary.raw_score - summary.final_score) / summary.raw_score * 100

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
        from ..models.error_qso import ErrorQso
        from ..models.lost_multiplier import LostMultiplier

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
                    
                    # Check for section headers - only on non-data lines.
                    # Data lines start with a frequency (digits) + mode + date; they must not
                    # be mistaken for section headers even if they contain words like
                    # "incorrect call" at the end (ARRL format).
                    # Also exclude "Stations Receiving Not In Log..." from nil detection.
                    is_qso_line = bool(re.match(r'^\s*\d+\s+\w+\s+\d{4}-\d{2}-\d{2}', line))
                    if not is_qso_line:
                        line_lower = line.lower()
                        if (any(marker.lower() in line_lower for marker in self.nil_section_markers)
                                and 'stations' not in line_lower):
                            current_section = "nil"
                            print(f"DEBUG: Found NIL section: {line}")
                            continue
                        elif any(marker.lower() in line_lower for marker in self.incorrect_call_section_markers):
                            current_section = "incorrect_call"
                            print(f"DEBUG: Found incorrect call section: {line}")
                            continue
                        elif any(marker.lower() in line_lower for marker in self.incorrect_exchange_section_markers):
                            current_section = "incorrect_exchange"
                            print(f"DEBUG: Found incorrect exchange section: {line}")
                            continue
                        elif any(marker in line_lower for marker in self.lost_mult_section_markers):
                            current_section = "lost_multipliers"
                            print(f"DEBUG: Found lost multipliers section: {line}")
                            continue
                        elif any(marker in line_lower for marker in self.non_error_section_markers):
                            current_section = "other"
                            print(f"DEBUG: Non-error section, stopping error counting: {line}")
                            continue
                    
                    # Debug: Print current section and line if we're in a section
                    if current_section:
                        print(f"DEBUG: Processing line in section {current_section}: {line}")
                    
                    # Process lines based on current section
                    if current_section == "nil":
                        match = self.nil_pattern.match(line)
                        if match:
                            band, date, time, serial, call, exchange = match.groups()
                            mode = line.split()[1] if len(line.split()) > 1 else ""
                            band_from_freq = self._frequency_to_band(band)

                            found_qso = self._find_qso(qso_dict, [call], band, band_from_freq, date, time)
                            found_operator = found_qso.operator if found_qso else None

                            if found_operator:
                                result.add_nil(found_operator, band_from_freq)
                                result.add_invalid_call(call)
                                result.error_qsos.append(ErrorQso(
                                    operator=found_operator, call=call,
                                    band=band_from_freq, date=date, time=time,
                                    mode=mode, error_type="NIL", exchange=exchange,
                                    station=self._classify_station(found_qso.station_id if found_qso else None),
                                ))
                            else:
                                result.add_invalid_call(call)
                        else:
                            print(f"DEBUG: Failed to match NIL pattern: {line}")

                    elif current_section == "incorrect_call":
                        match = self.incorrect_call_pattern.match(line)
                        if match:
                            band, date, time, serial, call, exchange, correct_call = match.groups()
                            mode = line.split()[1] if len(line.split()) > 1 else ""
                            band_from_freq = self._frequency_to_band(band)

                            found_qso = self._find_qso(qso_dict, [call, correct_call], band,
                                                       band_from_freq, date, time)
                            found_operator = found_qso.operator if found_qso else None

                            if found_operator:
                                result.add_bad_call(found_operator, band_from_freq)
                                result.add_invalid_call(call)
                                result.error_qsos.append(ErrorQso(
                                    operator=found_operator, call=call,
                                    band=band_from_freq, date=date, time=time,
                                    mode=mode, error_type="Bad Call", exchange=exchange,
                                    correct=correct_call,
                                    station=self._classify_station(found_qso.station_id if found_qso else None),
                                ))
                            else:
                                result.add_invalid_call(call)
                        else:
                            # Try the "incorrect call" only pattern (no correct call provided).
                            match_only = self.incorrect_call_only_pattern.match(line)
                            if match_only:
                                band, date, time, serial, call, exchange = match_only.groups()
                                mode = line.split()[1] if len(line.split()) > 1 else ""
                                band_from_freq = self._frequency_to_band(band)
                                found_qso = self._find_qso(qso_dict, [call], band, band_from_freq, date, time)
                                found_operator = found_qso.operator if found_qso else None
                                if found_operator:
                                    result.add_bad_call(found_operator, band_from_freq)
                                    result.add_invalid_call(call)
                                    result.error_qsos.append(ErrorQso(
                                        operator=found_operator, call=call,
                                        band=band_from_freq, date=date, time=time,
                                        mode=mode, error_type="Bad Call", exchange=exchange,
                                        station=self._classify_station(found_qso.station_id if found_qso else None),
                                    ))
                                else:
                                    result.add_invalid_call(call)
                            else:
                                print(f"DEBUG: Failed to match incorrect call pattern: {line}")

                    elif current_section == "incorrect_exchange":
                        match = self.incorrect_exchange_pattern.match(line)
                        if match:
                            band, date, time, serial, call, exchange, correct_exchange = match.groups()
                            mode = line.split()[1] if len(line.split()) > 1 else ""
                            band_from_freq = self._frequency_to_band(band)

                            found_qso = self._find_qso(qso_dict, [call], band, band_from_freq, date, time)
                            found_operator = found_qso.operator if found_qso else None

                            if found_operator:
                                result.add_bad_exchange(found_operator, band_from_freq)
                                result.error_qsos.append(ErrorQso(
                                    operator=found_operator, call=call,
                                    band=band_from_freq, date=date, time=time,
                                    mode=mode, error_type="Bad Exchange", exchange=exchange,
                                    correct=correct_exchange,
                                    station=self._classify_station(found_qso.station_id if found_qso else None),
                                ))
                            else:
                                print(f"DEBUG: Could not find operator for incorrect exchange QSO with call {call}, skipping error assignment")
                        else:
                            # Try the "incorrect exchange" only pattern (no correct value provided).
                            match_only = self.incorrect_call_only_pattern.match(line)
                            if match_only:
                                band, date, time, serial, call, exchange = match_only.groups()
                                mode = line.split()[1] if len(line.split()) > 1 else ""
                                band_from_freq = self._frequency_to_band(band)
                                found_qso = self._find_qso(qso_dict, [call], band, band_from_freq, date, time)
                                found_operator = found_qso.operator if found_qso else None
                                if found_operator:
                                    result.add_bad_exchange(found_operator, band_from_freq)
                                    result.error_qsos.append(ErrorQso(
                                        operator=found_operator, call=call,
                                        band=band_from_freq, date=date, time=time,
                                        mode=mode, error_type="Bad Exchange", exchange=exchange,
                                        station=self._classify_station(found_qso.station_id if found_qso else None),
                                    ))
                            else:
                                print(f"DEBUG: Failed to match incorrect exchange pattern: {line}")

                    elif current_section == "lost_multipliers":
                        match = self.lost_mult_pattern.match(line)
                        if match:
                            freq, mode, date, time, our_exchange, logged_call, their_exchange, rest = match.groups()
                            band_from_freq = self._frequency_to_band(freq)
                            rest = rest.strip()

                            # Parse reason and correct value from the trailing text
                            rest_lower = rest.lower()
                            if rest_lower.startswith("correct "):
                                correct_call = rest[8:].strip()
                                # A numeric correct value is a serial/zone, i.e. the
                                # exchange was wrong, not the call.
                                reason = "Incorrect Exchange" if correct_call.isdigit() else "Busted Call"
                            elif "incorrect exchange" in rest_lower:
                                reason = "Incorrect Exchange"
                                correct_call = ""
                            elif "not in log" in rest_lower:
                                reason = "Not in Log"
                                correct_call = ""
                            else:
                                reason = rest
                                correct_call = ""

                            # Find operator via ADIF lookup
                            found_qso = self._find_qso(qso_dict, [logged_call, correct_call], freq,
                                                       band_from_freq, date, time)
                            found_operator = found_qso.operator if found_qso else None

                            result.lost_multipliers.append(LostMultiplier(
                                operator=found_operator or "",
                                band=band_from_freq,
                                date=date,
                                time=time,
                                mode=mode,
                                logged_call=logged_call,
                                correct_call=correct_call,
                                reason=reason,
                            ))

        except Exception as e:
            print(f"Error reading UBN file: {e}")
            import traceback
            traceback.print_exc()

        return result, summary
