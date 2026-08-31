import pytest

from src.experiment import execute_simulated, run


def test_simulated_failure_records_downstream_impact():
    result = execute_simulated("B", "failure")
    assert result["workflow_status"] == "FAILED"
    assert result["affected_components"] == ["B", "C"]
    assert result["impact_score"] == pytest.approx(2 / 3, abs=0.001)
    assert result["retry_count"] == 2


def test_adaptive_batch_persists_results(tmp_path):
    results = run("adaptive", 3, db_path=tmp_path / "experiments.db")
    assert len(results) == 3
    assert len({(item["target_component"], item["fault_type"]) for item in results}) == 3
    assert all(item["strategy"] == "adaptive" for item in results)


def test_latency_is_not_treated_as_failure_in_simulation():
    result = execute_simulated("B", "latency")
    assert result["workflow_status"] == "SUCCEEDED"
    assert result["affected_components"] == []
