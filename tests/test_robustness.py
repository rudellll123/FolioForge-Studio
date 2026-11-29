import tempfile
import unittest
from pathlib import Path

from folio.compiler import _infer_refusals, _infer_topics
from folio.corpus import ingest


class Robustness(unittest.TestCase):
    def test_markdown_table_rows_become_records(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "t.md").write_text(
                "# Repairs\n\n| Service | Price |\n|---|---|\n| Puncture fix | \u00a38 |\n", encoding="utf-8")
            facts, _ = ingest(d)
        self.assertEqual([(f["subject"], f["field"], f["value"]) for f in facts],
                         [("Puncture fix", "Price", "\u00a38")])

    def test_free_form_brief_topics_and_refusals(self):
        facts = [dict(field="deposit"), dict(field="notes")]
        brief = ("Tell visitors about the deposit. It must never take bookings, "
                 "never process card payments, and never promise discounts.")
        self.assertEqual(_infer_topics(brief, facts), ["deposit"])
        self.assertEqual(_infer_refusals(brief),
                         ["take bookings", "process card payments", "promise discounts"])


if __name__ == "__main__":
    unittest.main()
