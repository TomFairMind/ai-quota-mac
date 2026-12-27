"""Offline examples with fictional dates and remaining percentages."""

import unittest

from bridge import export_pools, import_pools

NOW = 1903867200  # 2030-05-01 12:00 UTC


class BridgeTests(unittest.TestCase):
    def test_round_trip(self):
        records = {
            "codex": dict(asof=NOW, short=None, week=[82, NOW + 86400]),
            "claude": dict(asof=NOW - 30, short=[0, NOW + 60], week=[37, NOW + 7200]),
            "fable": dict(asof=NOW - 30, short=None, week=[11, NOW + 7200]),
            "gemini": dict(asof=NOW, short=[90, NOW + 360], week=None),
            "agy": dict(asof=NOW - 900, short=[5.25, NOW + 300], week=None),
        }
        packet = export_pools(dict(records, duet=records["codex"]), NOW)
        self.assertEqual(
            set(packet["pools"]),
            {
                "codex-weekly",
                "claude-5h",
                "claude-weekly",
                "claude-specialist_weekly",
                "gemini-app-current",
                "agy-short",
            },
        )
        for pool in packet["pools"].values():
            self.assertIsNone(pool["subscription_only"])
            self.assertIsNone(pool["pending_pct"])
        self.assertEqual(import_pools(packet, NOW), records)

    def test_bad_windows_never_become_capacity(self):
        records = {
            "codex": dict(asof=NOW - 901, week=[100, NOW + 900]),
            "claude": dict(asof=NOW + 1, week=[100, NOW + 900]),
            "gemini": dict(asof=NOW, short=[100, NOW], week=[False, NOW + 1]),
            "agy": dict(asof=NOW, short=[20, NOW + 86400], week=[101, NOW + 1]),
        }
        self.assertEqual(export_pools(records, NOW), {"pools": {}})

    def test_import_validates_time_and_label(self):
        row = dict(
            kind="weekly",
            observed_at="2030-05-02T00:00:00+12:00",
            reset_at="2030-05-02T12:00:00Z",
            remaining_pct=82,
        )

        def read(**updates):
            return import_pools({"pools": {"codex-weekly": dict(row, **updates)}}, NOW)

        self.assertEqual(read()["codex"]["asof"], NOW)
        for bad in (
            dict(kind="short"),
            dict(remaining_pct=float("nan")),
            dict(observed_at="2030-05-01T12:00:00"),
            dict(observed_at="2030-05-01T11:44:59Z"),
            dict(reset_at="2030-05-01T12:00:00Z"),
        ):
            with self.assertRaises(ValueError):
                read(**bad)

    def test_do_not_merge_different_observations(self):
        record = dict(asof=NOW, short=[12, NOW + 60], week=[60, NOW + 86400])
        packet = export_pools({"claude": record}, NOW)
        packet["pools"]["claude-current"] = packet["pools"]["claude-5h"]
        with self.assertRaises(ValueError):
            import_pools(packet, NOW)
        del packet["pools"]["claude-5h"]
        packet["pools"]["claude-current"]["observed_at"] = "2030-05-01T11:59:00Z"
        with self.assertRaises(ValueError):
            import_pools(packet, NOW)


if __name__ == "__main__":
    unittest.main()
