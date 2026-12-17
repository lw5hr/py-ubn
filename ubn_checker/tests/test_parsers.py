#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tests for the ADIF and UBN parsers.

Author: LW5HR
"""

import unittest
import sys
import os
import tempfile
from datetime import date, time

# Add the parent directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ubn_checker.app.models.qso import Qso, unique_qsos
from ubn_checker.app.parsers.adif_parser import AdifParser
from ubn_checker.app.parsers.adif_reader import AdifReader
from ubn_checker.app.parsers.ubn_reader import UbnReader

class TestAdifParser(unittest.TestCase):
    """
    Test cases for the AdifParser class.
    """
    
    def setUp(self):
        """
        Set up test fixtures.
        """
        self.parser = AdifParser()
        
    def test_parse_line(self):
        """
        Test parsing an ADIF record line.
        """
        # Create a sample ADIF record
        adif_record = "<CALL:4>W1AW<QSO_DATE:8>20230101<TIME_ON:6>120000<BAND:3>20M<MODE:2>CW<OPERATOR:4>N1MM<EOR>"
        
        # Parse the record
        qso = self.parser.parse_line(adif_record)
        
        # Check that the QSO was parsed correctly
        self.assertIsNotNone(qso)
        self.assertEqual(qso.call, "W1AW")
        self.assertEqual(qso.date, date(2023, 1, 1))
        self.assertEqual(qso.time, time(12, 0, 0))
        self.assertEqual(qso.band, "20M")
        self.assertEqual(qso.mode, "CW")
        self.assertEqual(qso.operator, "N1MM")
        
    def test_parse_line_with_missing_fields(self):
        """
        Test parsing an ADIF record line with missing required fields.
        """
        # Create a sample ADIF record with missing fields
        adif_record = "<CALL:4>W1AW<QSO_DATE:8>20230101<TIME_ON:6>120000<EOR>"
        
        # Parse the record
        qso = self.parser.parse_line(adif_record)
        
        # Check that the QSO was not parsed (missing required fields)
        self.assertIsNone(qso)
        
class TestAdifReader(unittest.TestCase):
    """
    Test cases for the AdifReader class.
    """
    
    def setUp(self):
        """
        Set up test fixtures.
        """
        # Create a temporary ADIF file
        self.adif_file = tempfile.NamedTemporaryFile(delete=False, mode='w')
        self.adif_file.write("ADIF Export\n")
        self.adif_file.write("<EOH>\n")
        self.adif_file.write("<CALL:4>W1AW<QSO_DATE:8>20230101<TIME_ON:6>120000<BAND:3>20M<MODE:2>CW<OPERATOR:4>N1MM<EOR>\n")
        self.adif_file.write("<CALL:4>K1JT<QSO_DATE:8>20230101<TIME_ON:6>123000<BAND:3>40M<MODE:3>SSB<OPERATOR:4>N1MM<EOR>\n")
        self.adif_file.close()
        
        self.reader = AdifReader(self.adif_file.name)
        
    def tearDown(self):
        """
        Clean up test fixtures.
        """
        os.unlink(self.adif_file.name)
        
    def test_read(self):
        """
        Test reading an ADIF file.
        """
        # Read the ADIF file
        qsos = self.reader.read()
        
        # Check that the QSOs were read correctly
        self.assertEqual(len(qsos), 2)
        self.assertEqual(qsos[0].call, "W1AW")
        self.assertEqual(qsos[0].band, "20M")
        self.assertEqual(qsos[0].mode, "CW")
        self.assertEqual(qsos[1].call, "K1JT")
        self.assertEqual(qsos[1].band, "40M")
        self.assertEqual(qsos[1].mode, "SSB")
        
    def test_set_other_bands_if_exist(self):
        """
        Test setting worked_also relationships.
        """
        # Create QSOs on different bands
        qso1 = Qso(
            call="W1AW",
            date=date(2023, 1, 1),
            time=time(12, 0, 0),
            band="20M",
            mode="CW",
            operator="N1MM"
        )
        
        qso2 = Qso(
            call="W1AW",
            date=date(2023, 1, 1),
            time=time(12, 30, 0),
            band="40M",
            mode="SSB",
            operator="N1MM"
        )
        
        # Add the QSOs to the reader's list
        self.reader.list = [qso1]
        
        # Set worked_also relationships
        self.reader._set_other_bands_if_exist(qso2)
        
        # Check that the relationships were set correctly
        self.assertEqual(len(qso1.worked_also), 1)
        self.assertEqual(qso1.worked_also[0], qso2)
        self.assertEqual(len(qso2.worked_also), 1)
        self.assertEqual(qso2.worked_also[0], qso1)
        
# A UBN report in the sponsor's real format, trimmed to the sections the reader uses.
# Times and calls are chosen so each error belongs to a known operator.
SAMPLE_UBN = """\
         Contest:  CQ-WPX-CW
            Call:  LP1H
       Operators:  LW5HR LU5DX

************************** Summary ***************************

       6 Raw    QSO before checking (does not include duplicates or missing exchanges)
       3 Final  QSO after  checking reductions

    50.0% error rate based on raw and final qso counts
       1  (16.7%) not in log
       1  (16.7%) incorrect calls
       1  (16.7%) incorrect exchanges
       1  (16.7%) duplicates removed

************************* Not In Log *************************

14013 CW 2026-05-30 0102 LP1H    007   W9XYZ   012

*********************** Incorrect Call ***********************

21026 CW 2026-05-30 0010 LP1H    002   W4JKL   004  correct W4JKM

*************** Incorrect Exchange Information ***************

14013 CW 2026-05-30 0020 LP1H    003   W7STU   007  correct 008

********************** Lost Multipliers **********************

21026 CW 2026-05-30 0010 LP1H    002   W4JKL   004  correct W4JKM

********* Stations Copying LP1H Exchange Incorrectly *********

 7067 CW 2026-05-30 0005 W1AW   0002   LP1H   0020  correct 10
"""


def _qso(call, hhmm, band, operator):
    return Qso(call=call, date=date(2026, 5, 30), time=time(int(hhmm[:2]), int(hhmm[2:])),
               band=band, mode="CW", operator=operator)


class TestUbnReader(unittest.TestCase):
    """
    Test cases for the UbnReader the app uses (app/parsers/ubn_reader.py).
    """

    def setUp(self):
        self.ubn_file = tempfile.NamedTemporaryFile(delete=False, mode='w', suffix='.txt',
                                                    encoding='utf-8')
        self.ubn_file.write(SAMPLE_UBN)
        self.ubn_file.close()

        self.qsos = [
            _qso("W4JKM", "0010", "15M", "LW5HR"),   # logged as W4JKL: bad call
            _qso("W7STU", "0020", "20M", "LW5HR"),   # bad exchange
            _qso("K1ABC", "0030", "20M", "LW5HR"),   # clean
            # W9XYZ worked twice on 20M by different operators. The NIL line says
            # 0102, so the error belongs to LU5DX, not to the first QSO in the log.
            _qso("W9XYZ", "0001", "20M", "LW5HR"),
            _qso("W9XYZ", "0102", "20M", "LU5DX"),
            _qso("N2DEF", "0110", "20M", "LU5DX"),   # clean
        ]
        self.reader = UbnReader()

    def tearDown(self):
        os.unlink(self.ubn_file.name)

    def test_read_ubn_file(self):
        """Each error is counted once and credited to the operator who made the QSO."""
        result, summary = self.reader.read_ubn_file(self.ubn_file.name, self.qsos)

        self.assertEqual(result.bad_call_by_op, {"LW5HR": 1})
        self.assertEqual(result.bad_exchange_by_op, {"LW5HR": 1})
        self.assertEqual(result.nil_by_op, {"LU5DX": 1})
        self.assertEqual(len(result.error_qsos), 3)

        # The "Stations Copying ... Incorrectly" line is informational, not an error.
        self.assertNotIn("W1AW", [e.call for e in result.error_qsos])

        bad_call = next(e for e in result.error_qsos if e.error_type == "Bad Call")
        self.assertEqual((bad_call.call, bad_call.correct, bad_call.band), ("W4JKL", "W4JKM", "15M"))

        self.assertEqual(result.operator_stats["LW5HR"].band_stats["15M"].bad_call_errors, 1)
        self.assertEqual(result.operator_stats["LU5DX"].band_stats["20M"].nil_errors, 1)

        self.assertEqual(len(result.lost_multipliers), 1)
        lost = result.lost_multipliers[0]
        self.assertEqual((lost.operator, lost.reason), ("LW5HR", "Busted Call"))

        self.assertEqual((summary.raw_qso, summary.final_qso), (6, 3))
        self.assertEqual((summary.not_in_log, summary.incorrect_calls,
                          summary.incorrect_exchanges), (1, 1, 1))
        self.assertEqual(summary.duplicates_removed, 1)

    def test_error_percentage_excludes_dupes(self):
        """The rate divides by the operator's QSOs without dupes, as the app does."""
        result, _ = self.reader.read_ubn_file(self.ubn_file.name, self.qsos)
        for op in result.total_by_op:
            result.total_by_op[op] = 0
        for qso in unique_qsos(self.qsos):
            result.total_by_op[qso.operator] += 1

        # The later W9XYZ QSO on 20M is the dupe, so LU5DX keeps 1 QSO out of 2.
        self.assertEqual(result.total_by_op, {"LW5HR": 4, "LU5DX": 1})

        result.calculate_error_percentages()
        self.assertAlmostEqual(result.error_percentage_by_op["LW5HR"], 50.0)   # 2 / 4
        self.assertAlmostEqual(result.error_percentage_by_op["LU5DX"], 100.0)  # 1 / 1


if __name__ == '__main__':
    unittest.main()
