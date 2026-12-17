#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
AI Error Analyzer

This module provides AI-enhanced error analysis for operator mistakes in amateur radio logging.
It identifies patterns in errors and provides actionable insights.

Author: LW5HR
"""

from collections import Counter, defaultdict
from typing import List, Dict, Tuple, Optional
from difflib import SequenceMatcher
import re


class AIErrorAnalyzer:
    """AI-enhanced error detection and analysis for operator mistakes."""

    # Common error type classifications
    ERROR_TYPES = {
        'NIL': 'Not in Log',
        'BAD_EXCHANGE': 'Bad Exchange',
        'UNIQUE': 'Unique/Not Worked',
        'DUPLICATE': 'Duplicate QSO',
        'CALLSIGN_TYPO': 'Callsign Transcription Error',
        'TIMING': 'Time/Date Error'
    }

    def __init__(self):
        """Initialize the AI error analyzer."""
        self.error_patterns = defaultdict(list)
        self.operator_insights = {}

    def analyze_operator_errors(self, operator_stats: Dict, ubn_result) -> Dict:
        """
        Analyze error patterns for all operators.

        Args:
            operator_stats: Dictionary mapping operators to their error statistics
            ubn_result: UBN result object containing error details

        Returns:
            Dictionary containing detailed error analysis for each operator
        """
        analysis_results = {}

        for operator, stats in operator_stats.items():
            operator_analysis = {
                'operator': operator,
                'total_errors': stats.total_errors,
                'total_qsos': stats.total_qsos,
                'error_rate': stats.error_percentage,
                'error_breakdown': {
                    'NIL': stats.nil_errors,
                    'Bad Exchange': stats.bad_exchange_errors,
                    'Unique': stats.unique_errors
                },
                'dominant_error_type': self._get_dominant_error_type(stats),
                'severity_level': self._calculate_severity(stats.error_percentage),
                'recommendations': self._generate_recommendations(stats),
                'error_patterns': self._identify_patterns(stats)
            }

            analysis_results[operator] = operator_analysis

        return analysis_results

    def _get_dominant_error_type(self, stats) -> str:
        """Identify the most common error type for an operator."""
        error_counts = {
            'NIL': stats.nil_errors,
            'Bad Exchange': stats.bad_exchange_errors,
            'Unique': stats.unique_errors
        }

        if sum(error_counts.values()) == 0:
            return 'None'

        max_error = max(error_counts.items(), key=lambda x: x[1])
        return max_error[0] if max_error[1] > 0 else 'None'

    def _calculate_severity(self, error_percentage: float) -> str:
        """
        Calculate severity level based on error percentage.

        Args:
            error_percentage: Error percentage

        Returns:
            Severity level string
        """
        if error_percentage == 0:
            return 'Excellent'
        elif error_percentage < 5:
            return 'Good'
        elif error_percentage < 10:
            return 'Moderate'
        elif error_percentage < 20:
            return 'High'
        else:
            return 'Critical'

    def _generate_recommendations(self, stats) -> List[str]:
        """
        Generate AI-powered recommendations based on error patterns.

        Args:
            stats: Operator error statistics

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Check for high NIL errors
        if stats.nil_errors > 5:
            recommendations.append(
                "⚠ High NIL error rate - Ensure QSOs are logged immediately and double-check callsigns during pileups"
            )
        elif stats.nil_errors > 2:
            recommendations.append(
                "✓ Review your logging procedure to reduce NIL errors"
            )

        # Check for bad exchange errors
        if stats.bad_exchange_errors > 5:
            recommendations.append(
                "⚠ High bad exchange error rate - Verify contest exchange format and confirm received exchanges"
            )
        elif stats.bad_exchange_errors > 2:
            recommendations.append(
                "✓ Pay closer attention to exchange information during QSOs"
            )

        # Check for unique errors
        if stats.unique_errors > 5:
            recommendations.append(
                "⚠ High unique error rate - Be cautious of logging stations you haven't actually worked"
            )
        elif stats.unique_errors > 2:
            recommendations.append(
                "✓ Verify callsigns are confirmed before logging"
            )

        # Overall error rate
        if stats.error_percentage > 20:
            recommendations.append(
                "🚨 Critical: Error rate exceeds 20% - Consider additional training and review contest rules"
            )
        elif stats.error_percentage > 10:
            recommendations.append(
                "⚠ Consider slowing down to improve accuracy over speed"
            )
        elif stats.error_percentage < 5:
            recommendations.append(
                "✅ Excellent performance! Keep up the good work"
            )

        # Add generic recommendation if none specific
        if not recommendations:
            recommendations.append(
                "✓ Continue following best practices for accurate logging"
            )

        return recommendations

    def _identify_patterns(self, stats) -> Dict[str, any]:
        """
        Identify error patterns using AI techniques.

        Args:
            stats: Operator error statistics

        Returns:
            Dictionary of identified patterns
        """
        patterns = {
            'consistency': self._assess_consistency(stats),
            'error_distribution': self._analyze_error_distribution(stats),
            'risk_factors': self._identify_risk_factors(stats)
        }

        return patterns

    def _assess_consistency(self, stats) -> str:
        """Assess operator consistency based on error distribution."""
        total_errors = stats.total_errors
        if total_errors == 0:
            return 'Highly Consistent'

        # Calculate variance in error types
        errors = [stats.nil_errors, stats.bad_exchange_errors, stats.unique_errors]
        max_error = max(errors) if errors else 0

        if total_errors > 0 and max_error / total_errors > 0.7:
            return 'Single Error Type Dominant'
        elif total_errors > 0:
            return 'Mixed Error Types'
        else:
            return 'Consistent'

    def _analyze_error_distribution(self, stats) -> Dict[str, float]:
        """Analyze the distribution of error types."""
        total = stats.total_errors
        if total == 0:
            return {'NIL': 0.0, 'Bad Exchange': 0.0, 'Unique': 0.0}

        return {
            'NIL': (stats.nil_errors / total) * 100,
            'Bad Exchange': (stats.bad_exchange_errors / total) * 100,
            'Unique': (stats.unique_errors / total) * 100
        }

    def _identify_risk_factors(self, stats) -> List[str]:
        """Identify risk factors that might lead to errors."""
        risk_factors = []

        if stats.error_percentage > 15:
            risk_factors.append('High overall error rate')

        if stats.nil_errors > stats.total_qsos * 0.1:
            risk_factors.append('Frequent logging omissions')

        if stats.bad_exchange_errors > stats.total_qsos * 0.1:
            risk_factors.append('Exchange validation issues')

        if stats.unique_errors > stats.total_qsos * 0.1:
            risk_factors.append('QSO confirmation problems')

        return risk_factors if risk_factors else ['No significant risk factors identified']

    def generate_summary_report(self, analysis_results: Dict) -> Dict:
        """
        Generate a summary report from all operator analyses.

        Args:
            analysis_results: Dictionary of operator analyses

        Returns:
            Summary report dictionary
        """
        if not analysis_results:
            return {
                'total_operators': 0,
                'total_errors': 0,
                'average_error_rate': 0.0,
                'most_common_error': 'None',
                'operators_by_severity': {}
            }

        total_errors = sum(a['total_errors'] for a in analysis_results.values())
        total_qsos = sum(a['total_qsos'] for a in analysis_results.values())

        # Count error types across all operators
        error_type_counts = Counter()
        for analysis in analysis_results.values():
            error_type_counts['NIL'] += analysis['error_breakdown']['NIL']
            error_type_counts['Bad Exchange'] += analysis['error_breakdown']['Bad Exchange']
            error_type_counts['Unique'] += analysis['error_breakdown']['Unique']

        # Group operators by severity
        severity_groups = defaultdict(list)
        for operator, analysis in analysis_results.items():
            severity_groups[analysis['severity_level']].append(operator)

        return {
            'total_operators': len(analysis_results),
            'total_errors': total_errors,
            'total_qsos': total_qsos,
            'average_error_rate': (total_errors / total_qsos * 100) if total_qsos > 0 else 0.0,
            'most_common_error': error_type_counts.most_common(1)[0][0] if error_type_counts else 'None',
            'error_type_distribution': dict(error_type_counts),
            'operators_by_severity': dict(severity_groups)
        }

    def analyze_callsign_similarity(self, logged_call: str, actual_call: str) -> Dict:
        """
        Analyze similarity between logged and actual callsigns.

        Args:
            logged_call: The callsign as logged
            actual_call: The actual/correct callsign

        Returns:
            Dictionary with similarity analysis
        """
        if not logged_call or not actual_call:
            return {'similarity': 0.0, 'error_type': 'unknown'}

        similarity = SequenceMatcher(None, logged_call.upper(), actual_call.upper()).ratio()

        error_type = 'unknown'
        if self._is_transposition(logged_call, actual_call):
            error_type = 'transposition'
        elif self._is_substitution(logged_call, actual_call):
            error_type = 'substitution'
        elif self._is_omission(logged_call, actual_call):
            error_type = 'omission'
        elif self._is_addition(logged_call, actual_call):
            error_type = 'addition'

        return {
            'similarity': similarity * 100,
            'error_type': error_type,
            'description': self._get_error_description(error_type)
        }

    def _is_transposition(self, s1: str, s2: str) -> bool:
        """Check if error is character transposition (e.g., AB -> BA)."""
        if len(s1) != len(s2):
            return False

        diffs = [(i, c1, c2) for i, (c1, c2) in enumerate(zip(s1.upper(), s2.upper())) if c1 != c2]
        if len(diffs) == 2:
            i1, c1_1, c2_1 = diffs[0]
            i2, c1_2, c2_2 = diffs[1]
            return i2 == i1 + 1 and c1_1 == c2_2 and c1_2 == c2_1
        return False

    def _is_substitution(self, s1: str, s2: str) -> bool:
        """Check if error is single character substitution."""
        if len(s1) != len(s2):
            return False
        return sum(c1 != c2 for c1, c2 in zip(s1.upper(), s2.upper())) == 1

    def _is_omission(self, s1: str, s2: str) -> bool:
        """Check if error is character omission."""
        if len(s1) != len(s2) - 1:
            return False
        # Check if s1 can be obtained by removing one character from s2
        for i in range(len(s2)):
            if s2[:i] + s2[i+1:] == s1:
                return True
        return False

    def _is_addition(self, s1: str, s2: str) -> bool:
        """Check if error is character addition."""
        if len(s1) != len(s2) + 1:
            return False
        # Check if s2 can be obtained by removing one character from s1
        for i in range(len(s1)):
            if s1[:i] + s1[i+1:] == s2:
                return True
        return False

    def _get_error_description(self, error_type: str) -> str:
        """Get human-readable description of error type."""
        descriptions = {
            'transposition': 'Adjacent characters swapped',
            'substitution': 'Single character replaced',
            'omission': 'Character missing',
            'addition': 'Extra character added',
            'unknown': 'Multiple or complex changes'
        }
        return descriptions.get(error_type, 'Unknown error pattern')

