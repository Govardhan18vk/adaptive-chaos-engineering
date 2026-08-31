"""Run reproducible local experiments and persist evaluation evidence."""

import argparse
import json
import random
import sqlite3
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.prioritizer import downstream_counts, generate_candidates, prioritize

DB_PATH = Path("runs/experiments.db")
NODES = ["A", "B", "C"]
EDGES = [("A", "B"), ("B", "C")]
LOCALSTACK_ENDPOINT = "http://localhost:4566"
REGION = "us-east-1"


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """CREATE TABLE IF NOT EXISTS experiments (
            experiment_id TEXT PRIMARY KEY, target_component TEXT NOT NULL,
            fault_type TEXT NOT NULL, strategy TEXT NOT NULL,
            priority_score REAL, reason TEXT, started_at TEXT NOT NULL,
            finished_at TEXT NOT NULL, workflow_status TEXT NOT NULL,
            detection_ms REAL NOT NULL, recovery_ms REAL, retry_count INTEGER NOT NULL,
            affected_components TEXT NOT NULL, impact_score REAL NOT NULL
        )"""
    )
    connection.commit()
    return connection


def execute_simulated(target: str, fault_type: str) -> dict[str, Any]:
    """Simulate observable workflow behavior deterministically for demos/tests."""
    start = time.perf_counter()
    completed = []
    retry_count = 0
    status = "SUCCEEDED"
    detection_ms = 0.0
    recovery_ms: float | None = 0.0

    for node in NODES:
        if node == target and fault_type in {"failure", "timeout"}:
            detection_ms = (time.perf_counter() - start) * 1000 + (35 if fault_type == "failure" else 120)
            retry_count = 2
            status = "FAILED"
            recovery_ms = None
            break
        if node == target and fault_type == "latency":
            time.sleep(0.01)
        completed.append(node)

    affected = NODES[NODES.index(target):] if status == "FAILED" else []
    return {
        "workflow_status": status,
        "detection_ms": round(detection_ms, 2),
        "recovery_ms": recovery_ms,
        "retry_count": retry_count,
        "affected_components": affected,
        "impact_score": round(len(affected) / len(NODES), 3),
    }


def execute_localstack(target: str, fault_type: str) -> dict[str, Any]:
    """Execute one experiment through the Step Functions API in LocalStack."""
    import boto3

    client = boto3.client(
        "stepfunctions", endpoint_url=LOCALSTACK_ENDPOINT, region_name=REGION,
        aws_access_key_id="test", aws_secret_access_key="test",
    )
    state_machine_arn = (
        f"arn:aws:states:{REGION}:000000000000:stateMachine:adaptive-chaos-workflow"
    )
    started = time.perf_counter()
    fault_duration_ms = 500 if fault_type == "latency" else 5000
    response = client.start_execution(
        stateMachineArn=state_machine_arn,
        input=json.dumps({
            "request_id": str(uuid.uuid4()), "fault_target": target,
            "fault_type": fault_type, "fault_duration_ms": fault_duration_ms,
        }),
    )
    execution_arn = response["executionArn"]
    while True:
        execution = client.describe_execution(executionArn=execution_arn)
        if execution["status"] != "RUNNING":
            break
        time.sleep(0.2)

    events = client.get_execution_history(executionArn=execution_arn)["events"]
    failed_events = [event for event in events if event["type"] in {
        "TaskFailed", "TaskTimedOut"
    }]
    affected = NODES[NODES.index(target):] if execution["status"] == "FAILED" else []
    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    return {
        "workflow_status": execution["status"],
        "detection_ms": elapsed_ms,
        "recovery_ms": 0.0 if execution["status"] == "SUCCEEDED" else None,
        "retry_count": len(failed_events),
        "affected_components": affected,
        "impact_score": round(len(affected) / len(NODES), 3),
        "execution_arn": execution_arn,
    }


def record(connection: sqlite3.Connection, candidate: dict[str, Any], result: dict[str, Any], strategy: str) -> None:
    now = datetime.now(timezone.utc).isoformat()
    connection.execute(
        "INSERT INTO experiments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), candidate["target_component"], candidate["fault_type"], strategy,
         candidate.get("priority_score"), candidate.get("reason"), now, datetime.now(timezone.utc).isoformat(),
         result["workflow_status"], result["detection_ms"], result["recovery_ms"], result["retry_count"],
         json.dumps(result["affected_components"]), result["impact_score"]),
    )
    connection.commit()


def run(
    strategy: str, budget: int, seed: int = 7, db_path: Path = DB_PATH,
    execution_mode: str = "simulated",
) -> list[dict[str, Any]]:
    connection = connect(db_path)
    history = [dict(row) for row in connection.execute("SELECT * FROM experiments").fetchall()]
    impact = downstream_counts(NODES, EDGES)
    candidates = generate_candidates(NODES)
    results = []
    rng = random.Random(seed)

    for _ in range(min(budget, len(candidates))):
        remaining = [item for item in candidates if not any(
            row["target_component"] == item["target_component"] and row["fault_type"] == item["fault_type"]
            and row["strategy"] == strategy for row in history
        )]
        if not remaining:
            break
        if strategy == "adaptive":
            choice = prioritize(remaining, impact, history)[0]
        else:
            choice = rng.choice(remaining)
        execute = execute_localstack if execution_mode == "localstack" else execute_simulated
        result = execute(choice["target_component"], choice["fault_type"])
        record(connection, choice, result, strategy)
        history.append({**choice, **result, "strategy": strategy})
        results.append({**choice, **result, "strategy": strategy})
    connection.close()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the mid-evaluation chaos experiment demo")
    parser.add_argument("--strategy", choices=("adaptive", "random"), default="adaptive")
    parser.add_argument("--budget", type=int, default=5)
    parser.add_argument("--db", type=Path, default=DB_PATH)
    parser.add_argument("--mode", choices=("simulated", "localstack"), default="simulated")
    args = parser.parse_args()
    results = run(args.strategy, args.budget, db_path=args.db, execution_mode=args.mode)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
