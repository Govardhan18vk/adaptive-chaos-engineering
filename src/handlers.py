"""Lambda handlers used by the local Step Functions workflow."""

import time
import json
from typing import Any


VALID_FAULTS = {"none", "failure", "latency", "timeout"}


def process_stage(event: dict[str, Any], stage: str) -> dict[str, Any]:
    """Process one workflow stage and optionally inject a controlled fault."""
    print(json.dumps({"event": "stage_invoked", "stage": stage, "input": event}))
    fault_type = event.get("fault_type", "none")
    fault_target = event.get("fault_target")
    fault_duration_ms = int(event.get("fault_duration_ms", 0))

    if fault_type not in VALID_FAULTS:
        raise ValueError(f"Unsupported fault type: {fault_type}")

    if fault_target == stage:
        if fault_type == "failure":
            raise RuntimeError(f"Injected failure in {stage}")
        if fault_type == "latency":
            time.sleep(fault_duration_ms / 1000)
        if fault_type == "timeout":
            time.sleep(max(fault_duration_ms, 30_000) / 1000)

    completed_stages = list(event.get("completed_stages", []))
    completed_stages.append(stage)
    result = {
        **event,
        "stage": stage,
        "completed_stages": completed_stages,
        "message": f"{stage} completed successfully",
    }
    print(json.dumps({"event": "stage_completed", "stage": stage, "output": result}))
    return result


def lambda_a_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return process_stage(event, "A")


def lambda_b_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return process_stage(event, "B")


def lambda_c_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    return process_stage(event, "C")
