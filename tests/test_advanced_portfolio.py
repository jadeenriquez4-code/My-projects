import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
for folder in ("mental-health-ai", "security-access-review"):
    sys.path.insert(0, str(ROOT / folder))

from audit import review_access
from drafting import citation_matches, generate_local


class DraftTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((ROOT / "mental-health-ai/cases.json").read_text())

    def test_saved_drafts_cite_displayed_policy(self):
        for case in self.cases[:2]:
            self.assertTrue(citation_matches(case["draft"], case["source"]))
        self.assertFalse(citation_matches("Uncited text", "MH-101"))
        self.assertFalse(citation_matches("[MH-101] and [MH-999]", "MH-101"))

    @patch("drafting.urlopen")
    def test_clinical_case_stays_out_of_model(self, request):
        with self.assertRaises(ValueError):
            generate_local(self.cases[2])
        request.assert_not_called()

    @patch("drafting.urlopen")
    def test_local_generation_request(self, request):
        request.return_value.__enter__.return_value = io.BytesIO(
            b'{"message":{"content":"Use the portal. [MH-101]"}}'
        )
        self.assertEqual(generate_local(self.cases[0]), "Use the portal. [MH-101]")
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, "http://127.0.0.1:11434/api/chat")
        self.assertIn("Policy [MH-101]", json.loads(sent.data)["messages"][1]["content"])


class AccessTests(unittest.TestCase):
    def test_sample_findings(self):
        accounts = json.loads((ROOT / "security-access-review/demo.json").read_text())
        findings = review_access(accounts)
        self.assertEqual([(item["Account"], item["Grant"]) for item in findings], [
            ("STAFF-03", "notes.read"), ("STAFF-04", "notes.read"),
            ("STAFF-04", "notes.write"), ("STAFF-05", "schedule.read"),
        ])

    def test_allowed_and_duplicate_grants(self):
        account = {"id": "A", "active": True, "role": "intake",
                   "grants": ["schedule.read", "notes.read", "notes.read"]}
        self.assertEqual(len(review_access([account])), 1)
        account["grants"].remove("notes.read")
        account["grants"].remove("notes.read")
        self.assertEqual(review_access([account]), [])
