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

from ubn_checker.app.models.qso import Qso
from ubn_checker.app.utils.adif_parser import AdifParser
from ubn_checker.app.utils.adif_reader import AdifReader
from ubn_checker.app.utils.ubn_reader import UbnReader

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
        
class TestUbnReader(unittest.TestCase):
    """
    Test cases for the UbnReader class.
    """
    
    def setUp(self):
        """
        Set up test fixtures.
        """
        # Create a temporary UBN file
        self.ubn_file = tempfile.NamedTemporaryFile(delete=False, mode='w')
        self.ubn_file.write("W1AW,20M,CW,2023-01-01,12:00:00,N1MM,NIL\n")
        self.ubn_file.write("K1JT,40M,SSB,2023-01-01,12:30:00,N1MM,BAD\n")
        self.ubn_file.write("INVALID,20M,CW,2023-01-01,13:00:00,N1MM,UNIQUE\n")
        self.ubn_file.close()
        
        # Create QSOs for testing
        self.qsos = [
            Qso(
                call="W1AW",
                date=date(2023, 1, 1),
                time=time(12, 0, 0),
                band="20M",
                mode="CW",
                operator="N1MM"
            ),
            Qso(
                call="K1JT",
                date=date(2023, 1, 1),
                time=time(12, 30, 0),
                band="40M",
                mode="SSB",
                operator="N1MM"
            )
        ]
        
        self.reader = UbnReader()
        
    def tearDown(self):
        """
        Clean up test fixtures.
        """
        os.unlink(self.ubn_file.name)
        
    def test_read_ubn_file(self):
        """
        Test reading a UBN file.
        """
        # Read the UBN file
        result = self.reader.read_ubn_file(self.ubn_file.name, self.qsos)
        
        # Check that the errors were counted correctly
        self.assertEqual(result.nil_by_op.get("N1MM"), 1)
        self.assertEqual(result.bad_exchange_by_op.get("N1MM"), 1)
        self.assertEqual(result.unique_by_op.get("N1MM"), 1)
        self.assertEqual(result.total_by_op.get("N1MM"), 2)
        
        # Check that the invalid call was detected
        self.assertIn("INVALID", result.invalid_calls)
        
        # Check that the error percentage was calculated correctly
        self.assertEqual(result.error_percentage_by_op.get("N1MM"), 150.0)  # 3 errors / 2 QSOs * 100
        
if __name__ == '__main__':
    unittest.main()
