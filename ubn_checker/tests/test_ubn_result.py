#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Tests for the UbnResult class.

Author: LW5HR
"""

import unittest
import sys
import os

# Add the parent directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ubn_checker.app.models.ubn_result import UbnResult
from ubn_checker.app.models.operator_error_stats import OperatorErrorStats

class TestUbnResult(unittest.TestCase):
    """
    Test cases for the UbnResult class.
    """
    
    def setUp(self):
        """
        Set up test fixtures.
        """
        self.result = UbnResult()
        
    def test_init(self):
        """
        Test that a UbnResult object can be created with default attributes.
        """
        self.assertEqual(len(self.result.nil_by_op), 0)
        self.assertEqual(len(self.result.bad_exchange_by_op), 0)
        self.assertEqual(len(self.result.unique_by_op), 0)
        self.assertEqual(len(self.result.total_by_op), 0)
        self.assertEqual(len(self.result.error_percentage_by_op), 0)
        self.assertEqual(len(self.result.invalid_calls), 0)
        self.assertEqual(len(self.result.operator_stats), 0)
        
    def test_add_nil(self):
        """
        Test adding NIL errors.
        """
        # Add a NIL error for operator "N1MM"
        self.result.add_nil("N1MM")
        
        # Check that the NIL count for N1MM is 1
        self.assertEqual(self.result.nil_by_op.get("N1MM"), 1)
        
        # Add another NIL error for N1MM
        self.result.add_nil("N1MM")
        
        # Check that the NIL count for N1MM is now 2
        self.assertEqual(self.result.nil_by_op.get("N1MM"), 2)
        
        # Check that the operator stats were updated
        self.assertIn("N1MM", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["N1MM"].nil_errors, 2)
        self.assertEqual(self.result.operator_stats["N1MM"].total_errors, 2)
        
    def test_add_bad_exchange(self):
        """
        Test adding bad exchange errors.
        """
        # Add a bad exchange error for operator "N1MM"
        self.result.add_bad_exchange("N1MM")
        
        # Check that the bad exchange count for N1MM is 1
        self.assertEqual(self.result.bad_exchange_by_op.get("N1MM"), 1)
        
        # Check that the operator stats were updated
        self.assertIn("N1MM", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["N1MM"].bad_exchange_errors, 1)
        self.assertEqual(self.result.operator_stats["N1MM"].total_errors, 1)
        
    def test_add_unique(self):
        """
        Test adding unique errors.
        """
        # Add a unique error for operator "N1MM"
        self.result.add_unique("N1MM")
        
        # Check that the unique count for N1MM is 1
        self.assertEqual(self.result.unique_by_op.get("N1MM"), 1)
        
        # Check that the operator stats were updated
        self.assertIn("N1MM", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["N1MM"].unique_errors, 1)
        self.assertEqual(self.result.operator_stats["N1MM"].total_errors, 1)
        
    def test_add_qso(self):
        """
        Test adding QSOs.
        """
        # Add a QSO for operator "N1MM"
        self.result.add_qso("N1MM")
        
        # Check that the total count for N1MM is 1
        self.assertEqual(self.result.total_by_op.get("N1MM"), 1)
        
        # Check that the operator stats were updated
        self.assertIn("N1MM", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["N1MM"].total_qsos, 1)
        
    def test_add_invalid_call(self):
        """
        Test adding invalid calls.
        """
        # Add an invalid call
        self.result.add_invalid_call("INVALID")
        
        # Check that the invalid call was added
        self.assertIn("INVALID", self.result.invalid_calls)
        
    def test_calculate_error_percentages(self):
        """
        Test calculating error percentages.
        """
        # Add QSOs and errors for operator "N1MM"
        self.result.add_qso("N1MM")
        self.result.add_qso("N1MM")
        self.result.add_qso("N1MM")
        self.result.add_qso("N1MM")
        self.result.add_nil("N1MM")
        self.result.add_bad_exchange("N1MM")
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the error percentage for N1MM is 50%
        self.assertEqual(self.result.error_percentage_by_op.get("N1MM"), 50.0)
        
        # Check that the operator stats were updated
        self.assertEqual(self.result.operator_stats["N1MM"].error_percentage, 50.0)
        
if __name__ == '__main__':
    unittest.main()
