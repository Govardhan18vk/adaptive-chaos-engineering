import sqlite3

import streamlit as st

from src.experiment import DB_PATH, EDGES, NODES, run
from src.prioritizer import downstream_counts, generate_candidates, prioritize

st.set_page_config(page_title="Adaptive Chaos Lab", page_icon="⚡", layout="wide")
st.title("Adaptive Chaos Lab")
st.caption("LocalStack-ready resilience evaluation for a three-stage serverless workflow")

impact = downstream_counts(NODES, EDGES)
left, right = st.columns([1, 1])
with left:
    st.subheader("Workflow")
    st.code("Lambda A  →  Lambda B  →  Lambda C")
    st.json({"dependencies": EDGES, "downstream_impact": impact})
with right:
    st.subheader("Experiment controls")
    execution_mode = st.radio("Execution environment", ["LocalStack", "Python demo"])
    strategy = st.selectbox("Selection strategy", ["adaptive", "random"])
    budget = st.number_input("Experiment budget", min_value=1, max_value=9, value=3)
    if st.button("Run experiment batch", type="primary"):
        results = run(strategy, int(budget), execution_mode=execution_mode.lower().replace(" ", ""))
        st.success(f"Completed {budget} {strategy} experiments")
        if results:
            st.subheader("Latest execution results")
            st.dataframe(results, use_container_width=True, hide_index=True)
    if st.button("Run adaptive vs random comparison"):
        if DB_PATH.exists():
            DB_PATH.unlink()
        mode = execution_mode.lower().replace(" ", "")
        adaptive_results = run("adaptive", int(budget), execution_mode=mode)
        random_results = run("random", int(budget), execution_mode=mode)
        st.success(f"Completed {budget} experiments for each strategy")
        st.subheader("Latest comparison executions")
        st.dataframe(adaptive_results + random_results, use_container_width=True, hide_index=True)

st.subheader("Candidate experiments")
connection = sqlite3.connect(DB_PATH) if DB_PATH.exists() else None
if connection:
    connection.row_factory = sqlite3.Row
history = [dict(row) for row in connection.execute("SELECT * FROM experiments").fetchall()] if connection else []
ranked = prioritize(generate_candidates(NODES), impact, history)
st.dataframe(ranked, use_container_width=True, hide_index=True)

st.subheader("Adaptive vs random")
if history:
    comparison = []
    for selected_strategy in ("adaptive", "random"):
        strategy_rows = [row for row in history if row["strategy"] == selected_strategy]
        if strategy_rows:
            comparison.append({
                "strategy": selected_strategy.title(),
                "experiments": len(strategy_rows),
                "high-impact failures (impact >= 0.667)": sum(
                    row["impact_score"] >= 0.667 for row in strategy_rows
                ),
                "average impact": round(
                    sum(row["impact_score"] for row in strategy_rows) / len(strategy_rows), 3
                ),
                "workflow failure rate": round(
                    sum(row["workflow_status"] == "FAILED" for row in strategy_rows)
                    / len(strategy_rows), 3
                ),
            })
    if comparison:
        st.dataframe(comparison, use_container_width=True, hide_index=True)
        st.caption(
            "Higher average impact and more high-impact failures found with the same budget "
            "indicate more targeted discovery."
        )
else:
    st.info("Click 'Run adaptive vs random comparison' to see the difference here.")

if history:
    st.subheader("Experiment history")
    st.dataframe(history, use_container_width=True, hide_index=True)
    total = len(history)
    failures = sum(row["workflow_status"] == "FAILED" for row in history)
    avg_impact = sum(row["impact_score"] for row in history) / total
    a, b, c = st.columns(3)
    a.metric("Experiments", total)
    b.metric("Workflow failure rate", f"{failures / total:.0%}")
    c.metric("Average impact", f"{avg_impact:.2f}")
else:
    st.info("Run a batch to populate experiment history.")
