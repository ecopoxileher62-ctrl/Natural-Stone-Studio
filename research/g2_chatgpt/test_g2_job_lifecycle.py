from copy import deepcopy
import unittest

from fabrication_binding import make_request_envelope, make_result_envelope
from job_lifecycle import EngineJobLifecycle, JobLifecycleError


REQUEST_ID = "11111111-1111-4111-8111-111111111111"
JOB_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
CANCEL_ID = "22222222-2222-4222-8222-222222222222"


def generation_request(request_id=REQUEST_ID):
    return make_request_envelope(
        "generate", {"schema_version": "1.0", "fixture": "g2-06-lifecycle"},
        request_id,
    )


def accepted(request, *, request_id=None, job_id=JOB_ID, digest=None):
    return {
        "protocol_version": "1.0",
        "request_id": request_id or request["request_id"],
        "accepted": True,
        "job_id": job_id,
        "state": "queued",
        "operation": request["operation"],
        "request_sha256": digest or request["request_sha256"],
    }


def progress_event(request, *, job_id=JOB_ID, event="job.progress"):
    return {
        "protocol_version": "1.0",
        "request_id": request["request_id"],
        "job_id": job_id,
        "event": event,
        "timestamp": "2026-12-16T05:00:00Z",
        "stage": "g2-06-test",
        "fraction": 0.5,
        "message": "Lifecycle fixture event.",
        "operation": request["operation"],
        "request_sha256": request["request_sha256"],
    }


def result_terminal(request, *, job_id=JOB_ID):
    return {
        "protocol_version": "1.0",
        "request_id": request["request_id"],
        "operation": request["operation"],
        "status": "completed",
        "payload": {"schema_version": "1.0", "diagnostic_only": True},
        "request_sha256": request["request_sha256"],
        "job_id": job_id,
    }


def error_terminal(request, *, status="failed", job_id=JOB_ID):
    return {
        "protocol_version": "1.0",
        "request_id": request["request_id"],
        "status": status,
        "error": {
            "code": "FIXTURE_FAILURE",
            "severity": "error",
            "message": "Synthetic lifecycle test terminal.",
            "details": {"failed_entity_ids": ["FACE-01"], "failed_coordinates_mm": [[10.0, 20.0]]},
        },
        "request_sha256": request["request_sha256"],
        "operation": request["operation"],
        "job_id": job_id,
    }


def cancel_pair(target_job_id=JOB_ID, *, cancel_request_id=CANCEL_ID, state="cancellation_requested", accepted_flag=True):
    request = make_request_envelope(
        "cancel",
        {"schema_version": "1.0", "job_id": target_job_id, "reason": "G2-06 test cancellation"},
        cancel_request_id,
    )
    result = make_result_envelope(
        request,
        {
            "schema_version": "1.0",
            "job_id": target_job_id,
            "accepted": accepted_flag,
            "state": state,
            "message": "Cancellation control acknowledgement fixture.",
            "checkpoint_available": True,
        },
    )
    return request, result


class G206JobLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.request = generation_request()
        self.lifecycle = EngineJobLifecycle(self.request)
        self.lifecycle.accept(accepted(self.request))

    def test_acceptance_binds_registered_request_and_job(self):
        self.assertEqual(self.lifecycle.state, "queued")
        self.assertEqual(self.lifecycle.job_id, JOB_ID)

    def test_acceptance_rejects_request_id_mismatch(self):
        with self.assertRaises(JobLifecycleError):
            EngineJobLifecycle(self.request).accept(
                accepted(self.request, request_id="33333333-3333-4333-8333-333333333333")
            )

    def test_acceptance_rejects_digest_mismatch(self):
        with self.assertRaises(JobLifecycleError):
            EngineJobLifecycle(self.request).accept(accepted(self.request, digest="f" * 64))

    def test_duplicate_acceptance_is_rejected(self):
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.accept(accepted(self.request, job_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"))

    def test_progress_and_failed_item_events_preserve_entity_coordinates(self):
        summary = self.lifecycle.record_event(progress_event(self.request))
        self.assertEqual(summary["state"], "running")
        self.assertEqual(summary["event_count"], 1)

        failed_item = progress_event(self.request, event="job.failed_item")
        failed_item["entity_ids"] = ["FACE-01", "FACE-02"]
        failed_item["diagnostics"] = {"failed_coordinates_mm": [[10.0, 20.0], [30.0, 40.0]]}
        summary = self.lifecycle.record_event(failed_item)
        self.assertEqual(summary["event_count"], 2)
        self.assertEqual(self.lifecycle.events[-1]["entity_ids"], ["FACE-01", "FACE-02"])
        self.assertEqual(
            self.lifecycle.events[-1]["diagnostics"]["failed_coordinates_mm"],
            [[10.0, 20.0], [30.0, 40.0]],
        )

    def test_event_with_wrong_job_id_is_rejected(self):
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.record_event(
                progress_event(self.request, job_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
            )

    def test_duplicate_started_event_is_rejected(self):
        self.lifecycle.record_event(progress_event(self.request, event="job.started"))
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.record_event(progress_event(self.request, event="job.started"))

    def test_completed_result_is_exactly_one_terminal(self):
        self.lifecycle.record_event(progress_event(self.request))
        summary = self.lifecycle.complete(result_terminal(self.request))
        self.assertEqual(summary["state"], "completed")
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.complete(result_terminal(self.request))

    def test_events_after_terminal_are_rejected(self):
        self.lifecycle.complete(result_terminal(self.request))
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.record_event(progress_event(self.request))

    def test_failed_and_cancelled_are_error_terminals_not_completed(self):
        failed = EngineJobLifecycle(self.request)
        failed.accept(accepted(self.request))
        self.assertEqual(failed.fail(error_terminal(self.request))["state"], "failed")

        cancelled = EngineJobLifecycle(self.request)
        cancelled.accept(accepted(self.request))
        self.assertEqual(cancelled.fail(error_terminal(self.request, status="cancelled"))["state"], "cancelled")

    def test_async_terminal_requires_the_registered_job_id(self):
        missing = error_terminal(self.request)
        missing.pop("job_id")
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.fail(missing)

    def test_cancel_ack_is_separate_and_original_job_still_needs_cancelled_terminal(self):
        cancel_request, cancel_result = cancel_pair()
        ack = self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)
        self.assertEqual(ack["cancel_state"], "cancellation_requested")
        self.assertFalse(ack["original_terminal_received"])
        self.assertEqual(ack["original_job_state"], "queued")
        self.assertIsNone(self.lifecycle.terminal)
        self.assertEqual(self.lifecycle.fail(error_terminal(self.request, status="cancelled"))["state"], "cancelled")

    def test_cancel_control_request_must_target_registered_job(self):
        cancel_request, cancel_result = cancel_pair(target_job_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)

    def test_cancel_ack_must_echo_target_job_id(self):
        cancel_request, cancel_result = cancel_pair()
        cancel_result["payload"]["job_id"] = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)

    def test_cancel_control_request_uses_a_distinct_request_id(self):
        cancel_request, cancel_result = cancel_pair(cancel_request_id=REQUEST_ID)
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)

    def test_cancel_request_id_cannot_be_replayed(self):
        cancel_request, cancel_result = cancel_pair()
        self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)
        with self.assertRaises(JobLifecycleError):
            self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)

    def test_cancel_ack_does_not_replace_original_completed_terminal(self):
        self.lifecycle.complete(result_terminal(self.request))
        cancel_request, cancel_result = cancel_pair(state="already_completed", accepted_flag=False)
        ack = self.lifecycle.acknowledge_cancel(cancel_request, cancel_result)
        self.assertEqual(ack["original_job_state"], "completed")
        self.assertTrue(ack["original_terminal_received"])
        self.assertEqual(self.lifecycle.terminal["status"], "completed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
