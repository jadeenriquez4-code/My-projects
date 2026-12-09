import csv
import io
import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for project in ("clinic-adoption", "migration-checker", "support-triage"):
    sys.path.insert(0, str(ROOT / project))

from adoption import clinic_summary, clinician_outcomes
from check_roster import check_roster, report_csv, valid_date
from triage import suggest


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "clinic-adoption"
        self.invites = pd.read_csv(folder / "invites.csv", parse_dates=["invited_on"])
        self.notes = pd.read_csv(folder / "notes.csv", parse_dates=["completed_on"])
        self.outcomes = clinician_outcomes(self.invites, self.notes, pd.Timestamp("2026-12-08"))

    def test_snapshot_and_follow_up_rank(self):
        summary = clinic_summary(self.outcomes)
        self.assertEqual(list(summary.index), ["Canal Clinic", "Harbour Clinic", "Maple Clinic"])
        self.assertEqual(summary.loc["Canal Clinic"].to_dict(),
                         {"Invited": 6, "Open": 2, "Closed": 4, "On time": 1, "Missed": 3})
        self.assertEqual(tuple(summary[["Invited", "Open", "Closed", "On time"]].sum()), (11, 4, 7, 4))

    def test_first_note_and_deadline(self):
        rows = self.outcomes.set_index("clinician_id")
        self.assertTrue(rows.index.is_unique)
        self.assertEqual(rows.loc["C101", "first_note_on"], pd.Timestamp("2026-11-30"))
        self.assertTrue(rows.loc["C101", "on_time"])
        self.assertTrue(pd.isna(rows.loc["C102", "first_note_on"]))
        self.assertEqual(rows.loc["C102", "invited_on"], pd.Timestamp("2026-11-23"))
        self.assertFalse(rows.loc["C103", "on_time"])
        self.assertTrue(rows.loc["C105", "on_time"])
        self.assertTrue(rows.loc["C105", "open"])
        self.assertTrue(pd.isna(rows.loc["C204", "first_note_on"]))

    def test_window_closes_on_day_seven(self):
        outcomes = clinician_outcomes(self.invites, self.notes, pd.Timestamp("2026-12-11"))
        rows = outcomes.set_index("clinician_id")
        self.assertFalse(rows.loc["C105", "open"])
        self.assertTrue(rows.loc["C105", "on_time"])

    def test_empty_snapshot(self):
        outcomes = clinician_outcomes(self.invites, self.notes, pd.Timestamp("2026-11-01"))
        self.assertTrue(clinic_summary(outcomes).empty)


class MigrationTests(unittest.TestCase):
    def load(self, filename):
        with (ROOT / "migration-checker" / filename).open(encoding="utf-8", newline="") as source:
            return check_roster(source)

    def test_sample_issues_and_report(self):
        issues = self.load("sample_errors.csv")
        self.assertEqual([(issue["row"], issue["issue"]) for issue in issues], [
            (2, "Duplicate staff ID"), (3, "Missing staff ID"), (4, "Invalid start date"),
            (5, "Duplicate staff ID"), (5, "Invalid start date"),
        ])
        exported = list(csv.DictReader(io.StringIO(report_csv(issues))))
        self.assertTrue(all(row["suggested_fix"] for row in exported))
        self.assertEqual([int(row["row"]) for row in exported], [2, 3, 4, 5, 5])

    def test_corrected_sample(self):
        self.assertEqual(self.load("sample_corrected.csv"), [])

    def test_strict_dates(self):
        self.assertTrue(valid_date("2028-02-29"))
        for date in ("2026-02-29", "2026-2-09", "20261204", "11/05/2026", ""):
            with self.subTest(date=date):
                self.assertFalse(valid_date(date))

    def test_normalized_duplicate_and_physical_lines(self):
        source = io.StringIO('staff_id,display_name,start_date\n CB101 ,"Alex\nRivard",2026-11-02\n'
                             'cb101,Camille,2026-11-02\nshort,Camille\n')
        issues = check_roster(source)
        self.assertEqual([(issue["row"], issue["issue"]) for issue in issues],
                         [(2, "Duplicate staff ID"), (4, "Duplicate staff ID"), (5, "Wrong column count")])

    def test_required_headers(self):
        with self.assertRaises(ValueError):
            check_roster(io.StringIO("staff_id,start_date\n"))


class SupportTests(unittest.TestCase):
    def test_all_sample_tickets(self):
        path = ROOT / "support-triage" / "tickets.json"
        tickets = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(tickets), 6)
        expected = [("Login", "High"), ("Connexion", "Normale"), ("Onboarding", "Normal"),
                    ("Intégration", "Normale"), ("Data import", "High"),
                    ("Importation de données", "Normale")]
        for ticket, labels in zip(tickets, expected):
            with self.subTest(ticket=ticket["title"]):
                category, priority, reply, matched, _ = suggest(ticket["message"], ticket["locale"])
                self.assertEqual((category, priority), labels)
                self.assertTrue(matched)
                self.assertEqual(reply.startswith("Bonjour"), ticket["locale"] == "fr")

    def test_conflicting_rules_accent_normalization_and_fallback(self):
        self.assertEqual(suggest("LOGIN + CSV", "en")[:2], ("Data import", "Normal"))
        self.assertEqual(suggest("CONNEXION pour toute l’équipe", "fr")[:2], ("Connexion", "Élevée"))
        self.assertEqual(suggest("Imported", "en")[:2], ("Needs review", "Normal"))


if __name__ == "__main__":
    unittest.main()
