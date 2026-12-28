"""Benchmark execution for incident investigation agents."""

import time
from pathlib import Path
from typing import Protocol

from openai import (
    APIError,
    AuthenticationError,
    PermissionDeniedError,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from .evaluation import (
    CaseEvaluation,
    EvaluationCase,
    EvaluationReport,
    compute_metrics,
    evaluate_case,
)
from .schemas import Ticket, TicketAnalysis
from .usage import (
    LLMCallUsage,
    UsageSummary,
    UsageTrackingClient,
    summarize_usage,
)


class BenchmarkAgent(Protocol):
    async def analyze(self, ticket: Ticket) -> TicketAnalysis:
        ...


class BenchmarkCaseResult(BaseModel):
    evaluation: CaseEvaluation
    latency_seconds: float
    error_type: str | None = None
    llm_calls: list[LLMCallUsage] | None = None


class BenchmarkReport(BaseModel):
    model: str
    planned_cases: int
    cases: list[BenchmarkCaseResult]
    metrics: EvaluationReport
    total_latency_seconds: float
    mean_latency_seconds: float | None
    stop_reason: str | None = None
    usage: UsageSummary | None = None

async def run_benchmark(
    agent: BenchmarkAgent,
    cases: list[EvaluationCase],
    model: str,
    tracker: UsageTrackingClient | None = None,
) -> BenchmarkReport:
    results = []
    benchmark_start = time.perf_counter()
    stop_reason = None

    for case in cases:
        start = time.perf_counter()
        call_start = len(tracker.calls) if tracker is not None else 0
        analysis = None
        error_type = None

        try:
            analysis = await agent.analyze(case.ticket)

        except (APIError, ValidationError, RuntimeError, TimeoutError) as exc:
            error_type = type(exc).__name__

            if isinstance(
                exc,
                (RateLimitError, AuthenticationError, PermissionDeniedError),
            ):
                stop_reason = error_type

        latency = time.perf_counter() - start

        results.append(
            BenchmarkCaseResult(
                evaluation=evaluate_case(case, analysis),
                latency_seconds=latency,
                error_type=error_type,
                llm_calls=(
                    tracker.calls[call_start:]
                    if tracker is not None else None
                ),
            )
        )

        if stop_reason is not None:
            break

    evaluations = [result.evaluation for result in results]

    calls = [
        call
        for result in results
        for call in (result.llm_calls or [])
    ]

    return BenchmarkReport(
        model=model,
        planned_cases=len(cases),
        cases=results,
        metrics=compute_metrics(evaluations),
        total_latency_seconds=time.perf_counter() - benchmark_start,
        mean_latency_seconds=(
            sum(result.latency_seconds for result in results) / len(results)
            if results else None
        ),
        stop_reason=stop_reason,
        usage=summarize_usage(calls) if tracker is not None else None,
    )


def save_benchmark_report(
    report: BenchmarkReport,
    path: str | Path,
) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        report.model_dump_json(indent=4),
        encoding="utf-8",
    )