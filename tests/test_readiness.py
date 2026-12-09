import json
import sys
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "go-live-readiness"
sys.path.insert(0, str(PROJECT))
from readiness import evaluate


class GoLiveTests(unittest.TestCase):
    def setUp(self):
        self.checks = json.loads((PROJECT / "checks.json").read_text(encoding="utf-8"))
        self.evidence = {item["key"]: item["evidence"] for item in self.checks}

    def test_seeded_blockers(self):
        rows, blockers = evaluate(self.checks, self.evidence)
        self.assertEqual(blockers, 3)
        self.assertEqual(rows[4]["Status"], "Waiting on prerequisites")

    def test_applying_evidence_opens_approval(self):
        self.evidence.update(permissions="Validated", rollback="Rehearsed")
        rows, blockers = evaluate(self.checks, self.evidence)
        self.assertEqual(blockers, 1)
        self.assertEqual(rows[4]["Status"], "Evidence needed")

    def test_optional_check_does_not_block(self):
        self.evidence.update(permissions="Validated", rollback="Rehearsed", approval="Recorded")
        self.assertEqual(evaluate(self.checks, self.evidence)[1], 0)
        self.evidence["rollback"] = "  "
        self.assertEqual(evaluate(self.checks, self.evidence)[1], 2)
