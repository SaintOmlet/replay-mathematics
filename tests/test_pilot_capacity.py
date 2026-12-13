"""Measurement safety and schema-model tests; never contact a public host."""
import unittest
from unittest.mock import patch

from audit.pilot_capacity import (PUBLIC_ORIGIN, configured_limits, local_load,
                                  measure_storage, public_probe, _summarize)


class PilotCapacityTests(unittest.TestCase):
    def test_limits_separate_registered_accounts_and_guest_pool(self):
        result = configured_limits()
        self.assertEqual(result["registered_accounts"], 10000)
        self.assertEqual(result["guest_browser_profiles_separate_pool"], 500)
        self.assertEqual(result["database_bytes"], 128 * 1024 * 1024)

    def test_public_requires_confirmation_exact_origin_paths_and_bounds(self):
        with patch("audit.pilot_capacity._one_request") as request:
            for options in ({}, {"confirmed": True, "path": "/api/auth/register"},
                            {"confirmed": True, "levels": (9,)},
                            {"confirmed": True, "per_level": 31}):
                with self.assertRaises(ValueError):
                    public_probe(PUBLIC_ORIGIN, **options)
            for origin in ("http://saintomlet.pythonanywhere.com", PUBLIC_ORIGIN + "/", "https://other.example", PUBLIC_ORIGIN + "@other.example"):
                with self.assertRaises(ValueError):
                    public_probe(origin, confirmed=True)
            request.assert_not_called()

    def test_public_stops_on_first_bad_response_without_retry(self):
        for row in ({"status": 429, "seconds": .01, "bytes": 0, "error": None},
                    {"status": 503, "seconds": .01, "bytes": 0, "error": None},
                    {"status": 0, "seconds": .01, "bytes": 0, "error": "TimeoutError"},
                    {"status": 200, "seconds": 2.1, "bytes": 0, "error": None}):
            with patch("audit.pilot_capacity._one_request", return_value=row) as request:
                report = public_probe(PUBLIC_ORIGIN, confirmed=True, levels=(1, 2), per_level=3)
                self.assertEqual(request.call_count, 1)
                self.assertTrue(report["stop_reason"])
                self.assertFalse(report["physical_saturation_tested"])

    def test_storage_uses_disposable_schema_and_labels_sql_synthetic_accounts(self):
        report = measure_storage(account_counts=(3, 10), histories=((3, 2),))
        self.assertEqual(report["real_registrations_hashed"], 1)
        self.assertEqual([row["accounts"] for row in report["account_measurements"]], [3, 10])
        self.assertGreater(report["activity_measurements"][0]["database_file_bytes"], report["empty_database_bytes"])
        self.assertEqual(report["activity_measurements"][0]["outcomes_per_session"], 5)
        self.assertIn("synthetic", report["method"])

    def test_local_loopback_single_worker_and_threaded_smoke(self):
        report = local_load(levels=(1, 2), minimum_requests=2)
        self.assertEqual([row["server_model"] for row in report["runs"]], ["single", "threaded"])
        for run in report["runs"]:
            for row in run["stages"]:
                self.assertEqual(row["status_counts"], {"200": 2})
                self.assertEqual(row["transport_errors"], 0)

    def test_summary_distinguishes_concurrency_latency_throughput(self):
        rows = [{"status": 200, "seconds": value, "bytes": 1, "error": None} for value in (.1, .2, .3)]
        report = _summarize(rows, 1.5, 8)
        self.assertEqual(report["requested_concurrency"], 8)
        self.assertEqual(report["completed_requests_per_second"], 2)
        self.assertEqual(report["p95_seconds"], .3)


if __name__ == "__main__":
    unittest.main()
