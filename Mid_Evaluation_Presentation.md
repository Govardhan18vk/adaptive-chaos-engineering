# Adaptive Chaos Engineering for Serverless Workflows
## Mid-Evaluation Presentation

**Student:** [Your Name]  
**Course:** BTech Information Technology  
**Guide:** [Guide Name]

**Speaker notes:**
This project develops a local and cost-free framework for testing the resilience of serverless workflows. We use LocalStack to emulate AWS services instead of using real AWS resources.

---

# 1. Problem Statement

- Serverless applications are built from multiple connected functions.
- Failure in one function can stop or affect downstream functions.
- Normal testing mostly checks successful execution.
- Real AWS chaos testing can create cost, risk, and reproducibility problems.
- A local, controlled, and measurable testing framework is needed.

**Speaker notes:**
For example, if Lambda A fails in an A-to-B-to-C workflow, Lambda B and Lambda C may never execute. The important problem is identifying which failure scenarios deserve testing first.

---

# 2. Project Objective

- Build a local serverless workflow using LocalStack.
- Inject controlled failures into workflow components.
- Measure the effect of each injected fault.
- Analyze dependencies between workflow components.
- Select future experiments using an explainable adaptive score.
- Compare adaptive selection with random selection.

**Research question:**

> Can dependency-aware and result-driven experiment selection discover high-impact failures more efficiently than random selection?

**Speaker notes:**
The goal is not to use machine learning. The first implementation uses a deterministic scoring method that can be explained for every decision.

---

# 3. System Architecture

```text
Streamlit Dashboard
        |
        v
Experiment Controller
        |
        +--> Dependency Analyzer
        +--> Adaptive Prioritizer
        +--> SQLite History
        |
        v
LocalStack at localhost:4566
        |
        v
Step Functions
        |
        v
Lambda A  -->  Lambda B  -->  Lambda C
```

- Python backend
- LocalStack AWS emulator
- Lambda and Step Functions services
- SQLite experiment history
- Streamlit interface

**Speaker notes:**
LocalStack allows the workflow to run locally through AWS-compatible APIs. No real AWS account or production resource is required for the experiments.

---

# 4. Controlled Chaos Experiments

Each experiment contains:

```text
Target component + Fault type
```

Example candidates:

- Lambda A + failure
- Lambda B + latency
- Lambda C + timeout

Implemented fault types:

- **Failure:** Lambda raises an intentional exception.
- **Latency:** Lambda waits for 500 milliseconds.
- **Timeout:** Lambda waits beyond its configured limit.

**Speaker notes:**
The fault is enabled through the workflow input and is targeted at one Lambda. Latency is designed to complete successfully, while failure and timeout are expected to fail the workflow.

---

# 5. Novelty: Adaptive Prioritization

The system does not select experiments only at random.

For the workflow:

```text
A  -->  B  -->  C
```

Downstream impact is:

```text
A: 2     B: 1     C: 0
```

Priority formula:

```text
Priority =
  0.50 x dependency impact
+ 0.30 x historical impact
+ 0.20 x exploration value
```

- Dependency impact: number of reachable downstream components
- Historical impact: impact observed in previous experiments
- Exploration value: preference for untested experiments

**Speaker notes:**
Lambda A receives a higher structural priority because it can affect both B and C. Historical results update future priorities. This is deterministic, transparent, and not machine learning.

---

# 6. Implementation Completed

- Lambda A, B, and C handlers created.
- Step Functions workflow deployed to LocalStack.
- Retry and failure handling configured.
- Real LocalStack execution verified.
- Failure, latency, and timeout behavior implemented.
- Dependency analyzer implemented.
- Adaptive and random strategies implemented.
- SQLite experiment history implemented.
- Streamlit dashboard implemented.
- Automated tests passing: **9 tests passed**.

**Speaker notes:**
The real LocalStack path has been tested through the Step Functions API. A faulted execution returned a real execution ARN and recorded the affected workflow components.

---

# 7. Evaluation Results

Fresh real LocalStack comparison using 3 experiments per strategy:

| Strategy | Failed | Succeeded | Failure rate |
|---|---:|---:|---:|
| Adaptive | 2 | 1 | 66.7% |
| Random | 2 | 1 | 66.7% |

Observed behavior:

- Latency experiments completed successfully.
- Failure and timeout experiments failed intentionally.
- Lambda A failures affected A, B, and C.
- Lambda B failures affected B and C.
- Lambda C failures affected only C.

**Speaker notes:**
This is an initial small evaluation, not a final statistical conclusion. More repetitions are required before claiming that adaptive selection is better than random selection.

---

# 8. Current Status and Future Work

## Completed

- LocalStack-based serverless workflow
- Controlled chaos injection
- Dependency-aware prioritization
- Adaptive versus random comparison
- Metrics and experiment history
- Streamlit dashboard

## Pending / Future Work

- Run larger repeated comparisons.
- Add charts and confidence summaries.
- Improve MTTR measurement for recovered retries.
- Add a documented 0-100 resilience score.
- Support branching workflows, not only A-to-B-to-C.
- Connect CloudWatch log evidence directly to dashboard metrics.

**Conclusion:**

> The prototype demonstrates a reproducible, cost-free, and explainable method for prioritizing serverless chaos experiments.

**Speaker notes:**
The next research step is to run multiple trials with equal budgets and compare the average high-impact discoveries of adaptive and random selection.
