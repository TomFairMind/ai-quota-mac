"""Offline provider examples. All local writes go to a temporary directory."""

from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from zoneinfo import ZoneInfo

import usage

NOW = datetime.fromisoformat("2030-12-31T23:30:00+00:00")
STAMP = int(NOW.timestamp())


class UsageTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for guard in (
            patch.object(usage, "DATA", Path(folder.name)),
            patch.object(usage.time, "time", return_value=STAMP),
        ):
            guard.start()
            self.addCleanup(guard.stop)

    def test_codex_week_only_and_real_zero(self):
        row = dict(windowDurationMins=10080, usedPercent=100, resetsAt=STAMP + 86400)
        usage.official("codex", {"rateLimitsByLimitId": {"codex": {"primary": row}}})
        data = usage.read("codex")
        self.assertEqual(usage.shown(data, "short", STAMP), (None, "missing"))
        self.assertEqual(usage.shown(data, "week", STAMP), (0, "fresh"))
        self.assertEqual(usage.shown(data, "week", STAMP + 86400), (None, "expired"))

    def test_antigravity_fractions_and_reset_formats(self):
        buckets = [
            dict(window="5h", remaining_fraction=0.125, reset_time="2031-01-01T01:30:00+01:00"),
            dict(window="weekly", remaining_fraction=1, reset_time=STAMP + 86400),
        ]
        groups = [dict(name="Other", buckets=[]), dict(name="Gemini Models", buckets=buckets)]
        usage.official("agy", {"status": "SUCCESS", "command": {"data": {"groups": groups}}})
        self.assertEqual(
            usage.read("agy"),
            dict(asof=STAMP, short=[12.5, STAMP + 3600], week=[100, STAMP + 86400]),
        )

    def test_gemini_year_boundary_and_bad_rows(self):
        record = dict(short=[20, "0:30"], week=[49, "1月1日23:30"], zone="UTC")
        self.assertEqual(
            usage.gemini_points(record, NOW), ([80, STAMP + 3600], [51, STAMP + 86400])
        )
        for bad in (
            dict(short=[101, "0:30"]),
            dict(short=[20, "08:00"]),
            dict(week=[40, "23:30"]),
            dict(week=[40, "12月31日22:00"]),
        ):
            with self.assertRaises(ValueError):
                usage.gemini_points(dict(record, **bad), NOW)

    def test_claude_without_specialist_cap(self):
        panel = (
            "Current session 75% used Resets 1:30am (UTC)\n"
            "All models 37% used Resets Jan 3, 2031 at 5pm (UTC)"
        )
        with patch.object(usage, "ZONE", ZoneInfo("UTC")):
            self.assertEqual([v[0] for v in usage.extract(panel)], [25, 63])

    def test_import_preserves_observation_time_and_newer_reading(self):
        row = dict(
            kind="weekly",
            remaining_pct=67,
            observed_at="2030-12-31T23:20:00Z",
            reset_at="2031-01-01T23:30:00Z",
        )
        packet = {"pools": {"gemini-app-weekly": row}}
        self.assertEqual(usage.accept_snapshot(packet), 1)
        data = usage.read("gemini")
        self.assertEqual(data["asof"], STAMP - 600)
        self.assertEqual(usage.shown(data, "week", STAMP + 301), (67, "stale"))
        usage.save("gemini", None, [46, STAMP + 86400])
        self.assertEqual(usage.accept_snapshot(packet), 0)
        row["observed_at"] = "2030-12-31T23:14:59Z"
        with self.assertRaises(ValueError):
            usage.accept_snapshot(packet)
        self.assertEqual(usage.read("gemini")["week"][0], 46)


if __name__ == "__main__":
    main()
