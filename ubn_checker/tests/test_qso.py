#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tests for the Qso class.

Author: LW5HR
"""

import unittest
from datetime import date, time

import sys
import os

# Add the parent directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ubn_checker.app.models.qso import Qso

class TestQso(unittest.TestCase):
    """
    Test cases for the Qso class.
    """
    
    def setUp(self):
        """
        Set up test fixtures.
        """
        self.qso1 = Qso(
            call="W1AW",
            date=date(2023, 1, 1),
            time=time(12, 0, 0),
            band="20M",
            mode="CW",
            operator="N1MM"
        )
        
        self.qso2 = Qso(
            call="K1JT",
            date=date(2023, 1, 1),
            time=time(12, 30, 0),
            band="40M",
            mode="SSB",
            operator="N1MM",
            exchange_tx="599",
            exchange_rx="599"
        )
        
    def test_init(self):
        """
        Test that a Qso object can be created with the required attributes.
        """
        self.assertEqual(self.qso1.call, "W1AW")
        self.assertEqual(self.qso1.date, date(2023, 1, 1))
        self.assertEqual(self.qso1.time, time(12, 0, 0))
        self.assertEqual(self.qso1.band, "20M")
        self.assertEqual(self.qso1.mode, "CW")
        self.assertEqual(self.qso1.operator, "N1MM")
        self.assertIsNone(self.qso1.exchange_tx)
        self.assertIsNone(self.qso1.exchange_rx)
        
    def test_add_worked_also(self):
        """
        Test that QSOs can be added to the worked_also list.
        """
        # Initially, the worked_also list should be empty
        self.assertEqual(len(self.qso1.worked_also), 0)
        
        # Add qso2 to qso1's worked_also list
        self.qso1.add_worked_also(self.qso2)
        
        # Now, qso1's worked_also list should contain qso2
        self.assertEqual(len(self.qso1.worked_also), 1)
        self.assertEqual(self.qso1.worked_also[0], self.qso2)
        
    def test_str(self):
        """
        Test the string representation of a Qso object.
        """
        expected = "None,CW,2023-01-01,12:00:00,W1AW,N1MM"
        self.assertEqual(str(self.qso1), expected)
        
if __name__ == '__main__':
    unittest.main()
