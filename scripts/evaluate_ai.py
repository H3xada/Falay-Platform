"""Evaluate AI task analysis on fictional Arabic/English scenarios (M1-05).

Uses the server-default model from ZORVAK_AI_* settings (.env), or a provider given on the
command line. Prints a JSON report: valid-output rate, fallback reasons, latency, how often the
proposed effort range overlaps the reference band, complexity agreement, skill recall,
questions on vague tasks, and whether Arabic requests got Arabic text. Nothing is stored.

    uv run python scripts/evaluate_ai.py
    uv run python scripts/evaluate_ai.py --provider openai_compatible \\
        --base-url http://localhost:11434/v1 --model llama3.2

API keys come only from ZORVAK_AI_API_KEY, never from the command line.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import statistics
import sys
import uuid
from collections import Counter
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
for extra in (ROOT, ROOT / "apps" / "api"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from backend.modules.ai_intelligence.application.analyze import analyze_task  # noqa: E402
from backend.modules.ai_intelligence.domain.analysis import SkillRef  # noqa: E402
from backend.modules.ai_intelligence.public import AIConfig, TextModel, build_model  # noqa: E402

GOLDEN = ROOT / "tests" / "fixtures" / "ai_golden.json"


def _arabic_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum("؀" <= c <= "ۿ" for c in letters) / len(letters)


def _rate(rows: list[dict[str, Any]], key: str) -> float | None:
    values = [float(r[key]) for r in rows if r.get(key) is not None]
    return round(sum(values) / len(values), 3) if values else None


def evaluate(model: TextModel | None, golden: dict[str, Any]) -> dict[str, Any]:
    skills = [SkillRef(uuid.uuid5(uuid.NAMESPACE_URL, n), n) for n in golden["skills"]]
    by_name = {s.name: s.id for s in skills}
    rows: list[dict[str, Any]] = []
    for case in golden["scenarios"]:
        result = analyze_task(
            model,
            title=case["title"],
            description=case["description"],
            skills=skills,
            locale=case["locale"],
        )
        row: dict[str, Any] = {
            "id": case["id"],
            "mode": result.mode,
            "fallback_reason": result.fallback_reason,
            "duration_ms": result.duration_ms,
        }
        p = result.proposal
        if p is not None:
            low, high = float(p.effort_low_hours), float(p.effort_high_hours)
            band_low, band_high = case["band"]
            expected = {by_name[n] for n in case["skills"]}
            got = {s.id for s in p.suggested_skills}
            row.update(
                effort=[low, high],
                band=case["band"],
                overlaps_band=low <= band_high and high >= band_low,
                complexity=p.complexity,
                complexity_match=None
                if case["complexity"] is None
                else p.complexity == case["complexity"],
                skill_recall=None if not expected else len(expected & got) / len(expected),
                asked_questions=bool(p.clarification_questions or p.missing_information)
                if case.get("expect_questions")
                else None,
                arabic_share=round(_arabic_share(p.summary + p.complexity_reason), 2)
                if case["locale"] == "ar"
                else None,
            )
        rows.append(row)

    valid = [r for r in rows if r["mode"] == "ai_assisted"]
    latencies = [r["duration_ms"] for r in valid if r["duration_ms"] is not None]
    return {
        "model": None if model is None else {"provider": model.provider, "model": model.model},
        "scenarios": len(rows),
        "valid_output_rate": round(len(valid) / len(rows), 3),
        "fallback_reasons": dict(
            Counter(r["fallback_reason"] for r in rows if r["fallback_reason"])
        ),
        "latency_ms_median": statistics.median(latencies) if latencies else None,
        "latency_ms_max": max(latencies) if latencies else None,
        "effort_band_overlap_rate": _rate(valid, "overlaps_band"),
        "complexity_match_rate": _rate(valid, "complexity_match"),
        "skill_recall": _rate(valid, "skill_recall"),
        "vague_tasks_with_questions_rate": _rate(valid, "asked_questions"),
        "arabic_text_share_on_arabic_requests": _rate(valid, "arabic_share"),
        "results": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate AI task analysis.")
    parser.add_argument("--provider", choices=["openai_compatible", "anthropic"])
    parser.add_argument("--base-url")
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=float, default=60.0)
    args = parser.parse_args(argv)
    if args.provider:
        config = AIConfig(
            provider=args.provider,
            base_url=args.base_url,
            api_key=os.environ.get("ZORVAK_AI_API_KEY") or None,
            model=args.model,
            timeout_seconds=args.timeout,
        )
    else:
        from zorvak_api.settings import get_settings

        s = get_settings()
        config = AIConfig(
            provider=s.ai_provider,
            base_url=s.ai_base_url,
            api_key=s.ai_api_key.get_secret_value() if s.ai_api_key else None,
            model=s.ai_model,
            timeout_seconds=args.timeout,
        )
    model = build_model(config)
    if model is None:
        print("No AI model configured: set ZORVAK_AI_* or pass --provider and --model.")
        return 2
    report = evaluate(model, json.loads(GOLDEN.read_text(encoding="utf-8")))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
