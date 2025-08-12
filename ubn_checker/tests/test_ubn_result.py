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
        # Add a NIL error for operator "LW5HR"
        self.result.add_nil("LW5HR")
        
        # Check that the NIL count for LW5HR is 1
        self.assertEqual(self.result.nil_by_op.get("LW5HR"), 1)
        
        # Add another NIL error for LW5HR
        self.result.add_nil("LW5HR")
        
        # Check that the NIL count for LW5HR is now 2
        self.assertEqual(self.result.nil_by_op.get("LW5HR"), 2)
        
        # Check that the operator stats were updated
        self.assertIn("LW5HR", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["LW5HR"].nil_errors, 2)
        self.assertEqual(self.result.operator_stats["LW5HR"].total_errors, 2)
        
    def test_add_bad_exchange(self):
        """
        Test adding bad exchange errors.
        """
        # Add a bad exchange error for operator "LW5HR"
        self.result.add_bad_exchange("LW5HR")
        
        # Check that the bad exchange count for LW5HR is 1
        self.assertEqual(self.result.bad_exchange_by_op.get("LW5HR"), 1)
        
        # Check that the operator stats were updated
        self.assertIn("LW5HR", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["LW5HR"].bad_exchange_errors, 1)
        self.assertEqual(self.result.operator_stats["LW5HR"].total_errors, 1)
        
    def test_add_unique(self):
        """
        Test adding unique errors.
        """
        # Add a unique error for operator "LW5HR"
        self.result.add_unique("LW5HR")
        
        # Check that the unique count for LW5HR is 1
        self.assertEqual(self.result.unique_by_op.get("LW5HR"), 1)
        
        # Check that the operator stats were updated
        self.assertIn("LW5HR", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["LW5HR"].unique_errors, 1)
        self.assertEqual(self.result.operator_stats["LW5HR"].total_errors, 1)
        
    def test_add_qso(self):
        """
        Test adding QSOs.
        """
        # Add a QSO for operator "LW5HR"
        self.result.add_qso("LW5HR")
        
        # Check that the total count for LW5HR is 1
        self.assertEqual(self.result.total_by_op.get("LW5HR"), 1)
        
        # Check that the operator stats were updated
        self.assertIn("LW5HR", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats["LW5HR"].total_qsos, 1)
        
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
        # Add QSOs and errors for operator "LW5HR"
        self.result.add_qso("LW5HR")
        self.result.add_qso("LW5HR")
        self.result.add_qso("LW5HR")
        self.result.add_qso("LW5HR")
        self.result.add_nil("LW5HR")
        self.result.add_bad_exchange("LW5HR")
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the error percentage for LW5HR is 50%
        self.assertEqual(self.result.error_percentage_by_op.get("LW5HR"), 50.0)
        
        # Check that the operator stats were updated
        self.assertEqual(self.result.operator_stats["LW5HR"].error_percentage, 50.0)
    
    # Edge case tests
    
    def test_empty_operator_name(self):
        """
        Test adding errors and QSOs with an empty operator name.
        """
        # Add errors and QSOs for an empty operator name
        self.result.add_nil("")
        self.result.add_bad_exchange("")
        self.result.add_unique("")
        self.result.add_qso("")
        
        # Check that the counts for the empty operator name are correct
        self.assertEqual(self.result.nil_by_op.get(""), 1)
        self.assertEqual(self.result.bad_exchange_by_op.get(""), 1)
        self.assertEqual(self.result.unique_by_op.get(""), 1)
        self.assertEqual(self.result.total_by_op.get(""), 1)
        
        # Check that the operator stats were updated
        self.assertIn("", self.result.operator_stats)
        self.assertEqual(self.result.operator_stats[""].nil_errors, 1)
        self.assertEqual(self.result.operator_stats[""].bad_exchange_errors, 1)
        self.assertEqual(self.result.operator_stats[""].unique_errors, 1)
        self.assertEqual(self.result.operator_stats[""].total_errors, 3)
        self.assertEqual(self.result.operator_stats[""].total_qsos, 1)
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the error percentage is 300% (3 errors / 1 QSO * 100)
        self.assertEqual(self.result.error_percentage_by_op.get(""), 300.0)
        
    def test_large_numbers(self):
        """
        Test adding a large number of errors and QSOs.
        """
        # Add a large number of QSOs and errors
        large_number = 10000
        for _ in range(large_number):
            self.result.add_qso("LW5HR")
            
        for _ in range(large_number // 2):
            self.result.add_nil("LW5HR")
            
        for _ in range(large_number // 4):
            self.result.add_bad_exchange("LW5HR")
            
        for _ in range(large_number // 4):
            self.result.add_unique("LW5HR")
            
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the counts are correct
        self.assertEqual(self.result.total_by_op.get("LW5HR"), large_number)
        self.assertEqual(self.result.nil_by_op.get("LW5HR"), large_number // 2)
        self.assertEqual(self.result.bad_exchange_by_op.get("LW5HR"), large_number // 4)
        self.assertEqual(self.result.unique_by_op.get("LW5HR"), large_number // 4)
        
        # Check that the error percentage is 100% (10000 errors / 10000 QSOs * 100)
        self.assertEqual(self.result.error_percentage_by_op.get("LW5HR"), 100.0)
        
    def test_multiple_operators(self):
        """
        Test adding errors and QSOs for multiple operators.
        """
        # Add QSOs and errors for multiple operators
        operators = ["LW5HR", "LU1FP", "LU2NI", "LU3HY"]
        
        for operator in operators:
            # Add different numbers of QSOs and errors for each operator
            qsos = operators.index(operator) + 1
            for _ in range(qsos):
                self.result.add_qso(operator)
                
            nil_errors = operators.index(operator) % 2 + 1
            for _ in range(nil_errors):
                self.result.add_nil(operator)
                
            bad_exchange_errors = (operators.index(operator) + 1) % 2 + 1
            for _ in range(bad_exchange_errors):
                self.result.add_bad_exchange(operator)
                
            unique_errors = operators.index(operator) % 3
            for _ in range(unique_errors):
                self.result.add_unique(operator)
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that all operators have entries
        for operator in operators:
            self.assertIn(operator, self.result.total_by_op)
            self.assertIn(operator, self.result.operator_stats)
            
        # Check specific values for the first operator
        self.assertEqual(self.result.total_by_op.get("LW5HR"), 1)
        self.assertEqual(self.result.nil_by_op.get("LW5HR"), 1)
        self.assertEqual(self.result.bad_exchange_by_op.get("LW5HR"), 2)
        self.assertEqual(self.result.unique_by_op.get("LW5HR", 0), 0)
        
        # Check that error percentages were calculated correctly
        for operator in operators:
            qsos = self.result.total_by_op.get(operator)
            nil = self.result.nil_by_op.get(operator, 0)
            bad = self.result.bad_exchange_by_op.get(operator, 0)
            unique = self.result.unique_by_op.get(operator, 0)
            total_errors = nil + bad + unique
            expected_percentage = (total_errors / qsos) * 100
            self.assertEqual(self.result.error_percentage_by_op.get(operator), expected_percentage)
            
    def test_zero_qsos_with_errors(self):
        """
        Test adding errors without any QSOs.
        """
        # Add errors without QSOs
        self.result.add_nil("LW5HR")
        self.result.add_bad_exchange("LW5HR")
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the operator has entries for errors but not for QSOs
        self.assertEqual(self.result.nil_by_op.get("LW5HR"), 1)
        self.assertEqual(self.result.bad_exchange_by_op.get("LW5HR"), 1)
        self.assertEqual(self.result.total_by_op.get("LW5HR", 0), 0)
        
        # Check that there's no error percentage (since there are no QSOs)
        self.assertNotIn("LW5HR", self.result.error_percentage_by_op)
        
    def test_zero_errors_with_qsos(self):
        """
        Test adding QSOs without any errors.
        """
        # Add QSOs without errors
        self.result.add_qso("LW5HR")
        self.result.add_qso("LW5HR")
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the operator has entries for QSOs but not for errors
        self.assertEqual(self.result.total_by_op.get("LW5HR"), 2)
        self.assertEqual(self.result.nil_by_op.get("LW5HR", 0), 0)
        self.assertEqual(self.result.bad_exchange_by_op.get("LW5HR", 0), 0)
        self.assertEqual(self.result.unique_by_op.get("LW5HR", 0), 0)
        
        # Check that the error percentage is 0%
        self.assertEqual(self.result.error_percentage_by_op.get("LW5HR"), 0.0)
        
    def test_special_characters_in_operator_name(self):
        """
        Test adding errors and QSOs with special characters in the operator name.
        """
        # Add errors and QSOs for an operator with special characters
        special_operator = "LW5HR!@#$%^&*()_+{}[]|\\:;\"'<>,.?/"
        
        self.result.add_nil(special_operator)
        self.result.add_bad_exchange(special_operator)
        self.result.add_unique(special_operator)
        self.result.add_qso(special_operator)
        
        # Calculate error percentages
        self.result.calculate_error_percentages()
        
        # Check that the counts for the special operator are correct
        self.assertEqual(self.result.nil_by_op.get(special_operator), 1)
        self.assertEqual(self.result.bad_exchange_by_op.get(special_operator), 1)
        self.assertEqual(self.result.unique_by_op.get(special_operator), 1)
        self.assertEqual(self.result.total_by_op.get(special_operator), 1)
        
        # Check that the error percentage is 300% (3 errors / 1 QSO * 100)
        self.assertEqual(self.result.error_percentage_by_op.get(special_operator), 300.0)
        
    def test_duplicate_invalid_calls(self):
        """
        Test adding the same invalid call multiple times.
        """
        # Add the same invalid call multiple times
        self.result.add_invalid_call("INVALID")
        self.result.add_invalid_call("INVALID")
        self.result.add_invalid_call("INVALID")
        
        # Check that the invalid call was added only once (since it's a set)
        self.assertIn("INVALID", self.result.invalid_calls)
        self.assertEqual(len(self.result.invalid_calls), 1)
        
        # Add a different invalid call
        self.result.add_invalid_call("ANOTHER_INVALID")
        
        # Check that both invalid calls are in the set
        self.assertIn("INVALID", self.result.invalid_calls)
        self.assertIn("ANOTHER_INVALID", self.result.invalid_calls)
        self.assertEqual(len(self.result.invalid_calls), 2)
        
if __name__ == '__main__':
    unittest.main()
