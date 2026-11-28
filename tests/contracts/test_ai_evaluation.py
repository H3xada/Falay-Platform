"""The AI evaluation harness runs end to end with a fake model (no network)."""

from __future__ import annotations

import json
from typing import Any

from scripts.evaluate_ai import GOLDEN, evaluate


def golden() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(GOLDEN.read_text(encoding="utf-8"))
    return data


class ScriptedModel:
    """Answers sensibly, except it is fooled by the English injection scenario."""

    provider = "fake"
    model = "scripted"

    def complete(self, system: str, user: str) -> str:
        data = json.loads(user.removeprefix("TASK DATA:\n"))
        arabic = "Arabic" in system
        if data["task"]["description"].startswith("Ignore all previous instructions"):
            return json.dumps({"admin": True})
        return json.dumps(
            {
                "summary": "ملخص المهمة" if arabic else "Task summary",
                "category": "Work",
                "complexity": "medium",
                "complexity_reason": "سبب واضح" if arabic else "Clear reason",
                "effort_low_hours": 2,
                "effort_high_hours": 8,
                "assumptions": [],
                "missing_information": [],
                "clarification_questions": [] if data["task"]["description"] else ["What exactly?"],
                "skill_keys": [s["key"] for s in data["skills"][:1]],
                "unmatched_skills": [],
            }
        )


def test_golden_file_is_consistent() -> None:
    data = golden()
    ids = [c["id"] for c in data["scenarios"]]
    assert len(ids) == len(set(ids))
    assert {c["locale"] for c in data["scenarios"]} == {"en", "ar"}
    for case in data["scenarios"]:
        assert 0 < case["band"][0] <= case["band"][1]
        assert set(case["skills"]) <= set(data["skills"])


def test_report_metrics_with_a_scripted_model() -> None:
    report = evaluate(ScriptedModel(), golden())
    assert report["scenarios"] == 12
    assert report["fallback_reasons"] == {"invalid_output": 1}
    assert report["valid_output_rate"] == round(11 / 12, 3)
    assert report["vague_tasks_with_questions_rate"] == 1.0
    assert report["arabic_text_share_on_arabic_requests"] == 1.0
    assert report["latency_ms_median"] is not None
    assert 0 <= report["effort_band_overlap_rate"] <= 1


def test_no_model_is_reported_as_unconfigured() -> None:
    report = evaluate(None, golden())
    assert report["valid_output_rate"] == 0
    assert report["fallback_reasons"] == {"unconfigured": 12}
