from src.prioritizer import downstream_counts, generate_candidates, prioritize


def test_downstream_impact_for_linear_workflow():
    assert downstream_counts(
        ["A", "B", "C"], [("A", "B"), ("B", "C")]
    ) == {"A": 2, "B": 1, "C": 0}


def test_unseen_upstream_experiment_is_prioritized():
    ranked = prioritize(
        generate_candidates(["A", "B", "C"]),
        {"A": 2, "B": 1, "C": 0},
        history=[
            {
                "target_component": "A",
                "fault_type": "failure",
                "impact_score": 1.0,
            }
        ],
    )

    assert ranked[0]["target_component"] == "A"
    assert ranked[0]["fault_type"] == "failure"
    assert "historical impact=1.00" in ranked[0]["reason"]


def test_candidate_pool_contains_all_fault_modes():
    candidates = generate_candidates(["A", "B", "C"])
    assert len(candidates) == 9
    assert {candidate["fault_type"] for candidate in candidates} == {
        "failure", "latency", "timeout"
    }
