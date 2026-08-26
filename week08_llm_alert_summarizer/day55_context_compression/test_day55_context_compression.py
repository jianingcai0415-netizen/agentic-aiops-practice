import unittest
import json
import tempfile
from pathlib import Path

import compress_log_context as compressor
import summarize_with_evidence as summarizer


class Day55ContextCompressionTests(unittest.TestCase):
    def test_uses_nearest_error_window_when_alert_time_misses_demo_logs(self) -> None:
        alert = {
            "service": "service_a",
            "starts_at": "2026-08-20T10:05:00+08:00",
            "diagnosis_hints": {"related_trace_id": "trace-not-in-local-logs"},
        }
        records = [
            {
                "timestamp": "2026-08-18T16:03:53+00:00",
                "level": "ERROR",
                "service": "service_b",
                "event": "inventory_db_lookup_failed",
                "message": "Inventory database timeout.",
                "status_code": 500,
                "error_type": "RuntimeError",
                "error_message": "Inventory database timeout.",
                "trace_id": "trace-real-error",
            },
            {
                "timestamp": "2026-08-18T16:03:54+00:00",
                "level": "ERROR",
                "service": "service_a",
                "event": "downstream_call_completed",
                "message": "Service A completed calling Service B.",
                "status_code": 500,
                "trace_id": "trace-real-error",
            },
            {
                "timestamp": "2026-08-18T16:03:55+00:00",
                "level": "ERROR",
                "service": "service_a",
                "event": "order_failed",
                "message": "Order failed because downstream Service B failed.",
                "status_code": 502,
                "error_type": "HTTPError",
                "error_message": "500 Server Error from inventory service.",
                "trace_id": "trace-real-error",
            },
        ]

        result = compressor.build_compressed_context(
            alert=alert,
            records=records,
            minutes_before=5,
            minutes_after=5,
            top_n=5,
        )

        self.assertEqual(result["scope_mode"], "nearest_error_window_demo_fallback")
        self.assertTrue(result["fallback_used"])
        self.assertIn("time_alignment_warning", result)

        signatures = [item["error_signature"] for item in result["top_errors"]]
        self.assertTrue(any("inventory_db_lookup_failed" in item for item in signatures))
        self.assertFalse(any("downstream_call_completed" in item for item in signatures))

    def test_summarizer_can_auto_build_missing_log_evidence_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            alert_path = root / "alert.json"
            log_dir = root / "logs"
            evidence_path = root / "compressed_log_evidence.json"

            alert_path.write_text(
                json.dumps(
                    {
                        "service": "service_a",
                        "starts_at": "2026-08-18T16:03:53+00:00",
                    }
                ),
                encoding="utf-8",
            )
            log_dir.mkdir()
            (log_dir / "service_b.jsonl").write_text(
                json.dumps(
                    {
                        "timestamp": "2026-08-18T16:03:53+00:00",
                        "level": "ERROR",
                        "service": "service_b",
                        "event": "inventory_db_lookup_failed",
                        "message": "Inventory database timeout.",
                        "status_code": 500,
                        "error_type": "RuntimeError",
                        "error_message": "Inventory database timeout.",
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            evidence = summarizer.load_or_build_log_evidence(
                evidence_path=evidence_path,
                alert_path=alert_path,
                log_dir=log_dir,
                minutes_before=5,
                minutes_after=5,
                top_n=3,
                refresh=True,
                auto_compress=True,
            )

            self.assertTrue(evidence_path.exists())
            self.assertEqual(evidence["error_log_count_in_scope"], 1)
            self.assertEqual(evidence["top_errors"][0]["services"], ["service_b"])


if __name__ == "__main__":
    unittest.main()
