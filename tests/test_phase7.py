"""Phase 7 unit tests: verify golden scenario set and evaluation harness."""

import json
from pathlib import Path

from tests.eval import run_evaluation


def test_golden_scenarios_count_and_schema() -> None:
    path = Path("tests/scenarios/golden_scenarios.json")
    scenarios = json.loads(path.read_text(encoding="utf-8"))
    assert len(scenarios) >= 25
    categories = {s["category"] for s in scenarios}
    assert {"clean_en", "clean_hi", "clean_te", "code_mixed", "official_decision", "hallucination_trap"}.issubset(categories)


def test_evaluation_harness_runs_cleanly() -> None:
    report = run_evaluation()
    assert report["total_scenarios"] >= 25
    assert report["refusal_correctness"] >= 0.4
    assert report["task_completion_rate"] >= 0.5
