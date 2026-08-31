# Adaptive Chaos Engineering for Serverless Workflows

Mid-evaluation prototype for testing a three-stage serverless workflow locally with LocalStack.

## Current milestone

- Lambda A -> Lambda B -> Lambda C workflow design
- Controlled failure, latency, and timeout fault modes
- Step Functions retry and failure handling
- Local unit tests for handler behavior
- Deterministic dependency-aware experiment prioritization
- SQLite experiment history and metrics
- Streamlit evaluation dashboard

The runner includes a local simulation mode for repeatable evaluation evidence. LocalStack remains the target execution environment for the workflow integration milestone.

## Prerequisites

- Docker Desktop
- LocalStack, activated through the GitHub Student Developer Pack if required by your installed edition
- AWS CLI
- Python 3.11+

Install Python dependencies:

```zsh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run the first focused validation:

```zsh
pytest -q
```

Run the mid-evaluation comparison without AWS costs:

```zsh
scripts/run_evaluation.sh
streamlit run dashboard.py
```

The comparison stores results in `runs/evaluation.db` and records adaptive or random selection, priority explanation, workflow status, retries, detection time, and downstream impact.

In the dashboard, choose `LocalStack` to execute real Step Functions experiments. Choose `Python demo` for fast deterministic demonstrations without the LocalStack services.

Latency experiments use a 500 ms delay so they remain within the Lambda timeout. Timeout experiments use a 5 second delay and are expected to fail.

All AWS calls in the next milestone must use `http://localhost:4566`. Use dummy local credentials only; do not configure real AWS credentials for this project.
