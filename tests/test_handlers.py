from src.handlers import lambda_a_handler, lambda_b_handler, lambda_c_handler


def test_workflow_data_flows_through_all_stages():
    event = {"request_id": "test-1", "fault_type": "none"}

    event = lambda_a_handler(event, None)
    event = lambda_b_handler(event, None)
    event = lambda_c_handler(event, None)

    assert event["completed_stages"] == ["A", "B", "C"]
    assert event["message"] == "C completed successfully"


def test_failure_is_injected_only_at_target_stage():
    event = {"fault_type": "failure", "fault_target": "B"}
    event = lambda_a_handler(event, None)

    try:
        lambda_b_handler(event, None)
    except RuntimeError as error:
        assert str(error) == "Injected failure in B"
    else:
        raise AssertionError("Expected Lambda B to fail")


def test_latency_fault_preserves_workflow_data():
    event = {
        "fault_type": "latency",
        "fault_target": "A",
        "fault_duration_ms": 1,
    }

    result = lambda_a_handler(event, None)

    assert result["completed_stages"] == ["A"]
