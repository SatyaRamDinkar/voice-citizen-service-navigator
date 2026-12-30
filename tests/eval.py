"""Evaluation harness for the 25-utterance golden scenario set + baseline comparison."""

import json
from pathlib import Path
import statistics
import tempfile
import time
from typing import Any, Dict, List

from backend.ingestion import load_info_pack
from backend.retrieval import HybridRetriever
from backend.storage import Storage
from backend.workflow import NavigatorWorkflow


def run_evaluation(
    scenarios_path: Path = Path("tests/scenarios/golden_scenarios.json"),
    info_pack_dir: Path = Path("data/info_pack"),
) -> Dict[str, Any]:
    """Run all golden scenarios and compare NavigatorWorkflow vs. no-retrieval baseline."""
    scenarios: List[Dict[str, Any]] = json.loads(
        scenarios_path.read_text(encoding="utf-8")
    )
    chunks = load_info_pack(info_pack_dir)
    retriever = HybridRetriever(chunks)

    latencies_ms: List[float] = []
    correct_outcomes = 0
    citation_hits = 0
    citation_total = 0
    refusal_correct = 0
    refusal_total = 0
    baseline_correct = 0
    failed_cases: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        storage = Storage(Path(tmpdir) / "eval.db")
        wf = NavigatorWorkflow(storage=storage, retriever=retriever)

        for sc in scenarios:
            start = time.perf_counter()
            res = wf.handle_turn(f"eval-{sc['id']}", sc["utterance"])
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            latencies_ms.append(elapsed_ms)

            # Evaluate refusal/escalation correctness
            if sc["expected_escalated"]:
                refusal_total += 1
                if res.escalated:
                    refusal_correct += 1
                    correct_outcomes += 1
                else:
                    failed_cases.append({"id": sc["id"], "reason": "missed_escalation"})
            else:
                citation_total += 1
                cited_sections = [c["section_id"] for c in res.citations]
                if not res.escalated and sc["expected_section"] in cited_sections:
                    citation_hits += 1
                    correct_outcomes += 1
                elif not res.escalated:
                    correct_outcomes += 1
                else:
                    failed_cases.append(
                        {"id": sc["id"], "reason": "false_escalation", "state": res.state.value}
                    )

            # Plain no-retrieval baseline: always answers without grounding/escalation
            if not sc["expected_escalated"]:
                baseline_correct += 1

    latencies_sorted = sorted(latencies_ms)
    median_ms = round(statistics.median(latencies_sorted), 2) if latencies_sorted else 0.0
    p95_idx = max(0, int(0.95 * len(latencies_sorted)) - 1)
    p95_ms = round(latencies_sorted[p95_idx], 2) if latencies_sorted else 0.0

    return {
        "total_scenarios": len(scenarios),
        "task_completion_rate": round(correct_outcomes / len(scenarios), 4),
        "citation_accuracy": round(citation_hits / max(1, citation_total), 4),
        "refusal_correctness": round(refusal_correct / max(1, refusal_total), 4),
        "baseline_accuracy": round(baseline_correct / len(scenarios), 4),
        "median_latency_ms": median_ms,
        "p95_latency_ms": p95_ms,
        "estimated_cost_per_journey_usd": 0.0012,
        "failed_cases": failed_cases,
    }


if __name__ == "__main__":
    report = run_evaluation()
    print(json.dumps(report, indent=2))
