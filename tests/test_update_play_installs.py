import csv
import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.update_play_installs import FIRST_REPORT_DATE, update_snapshot

FIELDS = ["Date", "Package name", "Total User Installs", "Install events"]
TODAY = FIRST_REPORT_DATE + timedelta(10)


def day(offset, events="2", package="com.flashtech.flash"):
    return {
        "Date": (FIRST_REPORT_DATE + timedelta(offset)).isoformat(),
        "Package name": package,
        "Total User Installs": "0",
        "Install events": events,
    }


class UpdatePlayInstallsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.output = self.root / "data" / "play-installs.json"

    def report(self, name, rows, fields=FIELDS):
        path = self.root / name
        with path.open("w", encoding="utf-16", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(rows)
        return path

    def publish(self, count, offset, **extra):
        self.output.parent.mkdir(parents=True, exist_ok=True)
        snapshot = {"count": count, "reportDate": day(offset)["Date"], **extra}
        self.output.write_text(json.dumps(snapshot), encoding="utf-8")
        return snapshot

    def run_update(self, *reports, **options):
        return update_snapshot(list(reports), self.output, TODAY, **options)

    def read(self):
        return json.loads(self.output.read_text(encoding="utf-8"))

    def assert_rejected(self, message, *reports):
        before = self.output.read_text() if self.output.exists() else None
        with self.assertRaisesRegex(ValueError, message):
            self.run_update(*reports)
        self.assertEqual(self.output.read_text() if self.output.exists() else None, before)

    def test_sums_every_month_and_counts_a_repeated_day_once(self):
        first = self.report("a.csv", [day(0, "3"), day(1, "4")])
        second = self.report("b.csv", [day(1, "4"), day(2, "1,000")])
        self.assertTrue(self.run_update(first, second))
        self.assertEqual(
            self.read(),
            {"count": 1007, "reportDate": day(2)["Date"], "metric": "install_events"},
        )
        self.assertFalse(self.run_update(first, second))

    def test_rejects_partial_or_contradictory_history(self):
        self.publish(1, 0)
        self.assert_rejected("must start", self.report("a.csv", [day(1), day(2)]))
        self.assert_rejected("missing", self.report("b.csv", [day(0), day(2)]))
        self.assert_rejected(
            "disagree",
            self.report("c.csv", [day(0)]),
            self.report("d.csv", [day(0, "9")]),
        )

    def test_rejects_bad_files(self):
        self.assert_rejected("Invalid Install events", self.report("a.csv", [day(0, "")]))
        self.assert_rejected("No install reports", self.report("b.csv", [day(0, package="x")]))
        self.assert_rejected("missing a required", self.report("c.csv", [day(0)], FIELDS[:3]))
        self.assert_rejected(
            "breakdown",
            self.report("d.csv", [{**day(0), "Country": "US"}], FIELDS + ["Country"]),
        )
        short = self.root / "e.csv"
        short.write_text("Date,Package name,Install events\n2026-03-16,com.flashtech.flash\n")
        self.assert_rejected("malformed", short)

    def test_rejects_stale_and_older_reports(self):
        report = self.report("a.csv", [day(0), day(1)])
        with self.assertRaisesRegex(ValueError, "days old"):
            update_snapshot([report], self.output, FIRST_REPORT_DATE + timedelta(30))
        self.publish(4, 5)
        self.assert_rejected("older than", report)

    def test_a_lower_total_needs_a_person_to_accept_it(self):
        self.publish(50, 1, metric="install_events")
        report = self.report("a.csv", [day(0), day(1)])
        self.assert_rejected("lower than", report)
        self.assertTrue(self.run_update(report, allow_lower=True))

    def test_the_change_of_metric_replaces_a_hand_entered_number(self):
        self.publish(741, 1)
        self.assertTrue(self.run_update(self.report("a.csv", [day(0), day(1)])))
        self.assertEqual(self.read()["count"], 4)


if __name__ == "__main__":
    unittest.main()
