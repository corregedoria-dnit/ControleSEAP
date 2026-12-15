import unittest
from datetime import date
from decimal import Decimal

from domain.tac import add_months, calculate_months, normalize_tac_deadlines


class TacDeadlineTests(unittest.TestCase):
    def test_adds_twelve_months_without_day_shift(self):
        self.assertEqual(add_months("2026-04-27", 12), date(2027, 4, 27))

    def test_clamps_end_of_month(self):
        self.assertEqual(add_months("2026-01-31", 1), date(2026, 2, 28))

    def test_calculates_fractional_months(self):
        self.assertEqual(calculate_months("2026-04-27", "2027-04-27"), Decimal("12.00"))

    def test_manual_limit_date_overrides_months(self):
        result = normalize_tac_deadlines({
            "status": "Em negociação",
            "data_publicacao": "2026-04-27",
            "data_limite": "2027-04-27",
            "prazo_meses": 6,
        })
        self.assertEqual(result["prazo_meses"], Decimal("12.00"))
        self.assertEqual(result["data_limite"], date(2027, 4, 27))

    def test_calculates_limit_from_publication_and_months(self):
        result = normalize_tac_deadlines({
            "status": "Em negociação",
            "data_publicacao": "2026-01-31",
            "prazo_meses": 1,
        })
        self.assertEqual(result["data_limite"], date(2026, 2, 28))

    def test_requires_publication_date_for_deadline(self):
        with self.assertRaisesRegex(ValueError, "data de publicação"):
            normalize_tac_deadlines({"status": "Em negociação", "prazo_meses": 12})

    def test_uses_approved_status_label(self):
        result = normalize_tac_deadlines({"status": "TAC proposto e recusado"})
        self.assertEqual(result["status"], "TAC proposto e recusado")

    def test_rejects_legacy_rejected_status_label(self):
        with self.assertRaisesRegex(ValueError, "Status de TAC inválido"):
            normalize_tac_deadlines({"status": "TAC proposto e não aceito"})

    def test_celebrated_requires_signature_date(self):
        with self.assertRaisesRegex(ValueError, "data de assinatura"):
            normalize_tac_deadlines({"status": "Celebrado"})

    def test_finished_requires_completion_date(self):
        with self.assertRaisesRegex(ValueError, "data de finalização"):
            normalize_tac_deadlines({"status": "Finalizado"})


if __name__ == "__main__":
    unittest.main()
