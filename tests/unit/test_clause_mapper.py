"""Unit tests: Clause Mapper."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import unittest

from policies.clause_mapper import ClauseMapper
from domain.models import PolicyClause, Regulation


class TestClauseMapper(unittest.TestCase):
    def setUp(self):
        self.mapper = ClauseMapper()
        self.aml_reg = Regulation(
            code="31 CFR 1020", title="Bank Secrecy Act", body="money laundering and sanctions screening requirements."
        )
        self.hipaa_reg = Regulation(
            code="45 CFR 164", title="HIPAA Privacy Rule", body="protected health information privacy protections."
        )
        self.regs = [self.aml_reg, self.hipaa_reg]

    def _clause(self, text):
        return PolicyClause(text=text)

    def test_aml_clause_maps_to_aml_regulation(self):
        clause = self._clause("All transactions must be screened for money laundering risk.")
        result = self.mapper.map_clause(clause, self.regs)
        self.assertIsNotNone(result)
        self.assertEqual(result.mapped_regulation_id, self.aml_reg.id)

    def test_hipaa_clause_maps_to_hipaa_regulation(self):
        clause = self._clause("Protected health information must not be disclosed without consent.")
        result = self.mapper.map_clause(clause, self.regs)
        self.assertIsNotNone(result)
        self.assertEqual(result.mapped_regulation_id, self.hipaa_reg.id)

    def test_unrelated_clause_no_match(self):
        clause = self._clause("Parking rules for the office building.")
        result = self.mapper.map_clause(clause, self.regs)
        self.assertIsNone(result)

    def test_map_all(self):
        clauses = [
            self._clause("Screen customers for money laundering."),
            self._clause("Protect health information."),
            self._clause("Unrelated content."),
        ]
        results = self.mapper.map_all(clauses, self.regs)
        self.assertEqual(len(results), 2)

    def test_confidence_bounded(self):
        clause = self._clause("Money laundering and know your customer and sanctions screening for aml compliance.")
        result = self.mapper.map_clause(clause, self.regs)
        self.assertLessEqual(result.confidence, 0.98)


if __name__ == "__main__":
    unittest.main()
