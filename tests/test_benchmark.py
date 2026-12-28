"""Tests for the benchmark execution engine."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from openai import RateLimitError

from incident_manager.benchmark import (
    BenchmarkReport,
    run_benchmark,
    save_benchmark_report,
)
from incident_manager.evaluation import EvaluationCase, ExpectedAnalysis
from incident_manager.schemas import Priority, TicketType


@pytest.fixture
def benchmark_cases(sample_ticket):
    expected = ExpectedAnalysis(
        ticket_type=TicketType.INCIDENT,
        typology=sample_ticket.typology,
        priority=Priority.MEDIUM,
        owner="Application Support",
        reassignment_required=False,
    )

    return [
        EvaluationCase(
            ticket=sample_ticket.model_copy(
                update={"ticket_id": f"EVAL-{index:03d}"}
            ),
            expected=expected,
            annotation_reason="Limited impact in pre-production.",
        )
        for index in range(1, 4)
    ]


def test_successful_benchmark(benchmark_cases, sample_analysis):
    analysis = sample_analysis.model_copy(
        update={
            "recommended_owner": "Application Support",
            "reassignment_required": False,
        }
    )

    agent = SimpleNamespace(
        analyze=AsyncMock(return_value=analysis)
    )

    report = asyncio.run(
        run_benchmark(agent, benchmark_cases, "fake")
    )

    assert agent.analyze.await_count == 3
    assert report.planned_cases == 3
    assert report.metrics.total_cases == 3
    assert report.metrics.successful_cases == 3
    assert report.metrics.priority.accuracy == 1.0
    assert report.metrics.owner.accuracy == 1.0
    assert report.stop_reason is None
    assert report.total_latency_seconds >= 0
    assert len(report.cases) == 3


def test_benchmark_continues_after_failure(
    benchmark_cases, sample_analysis
):
    agent = SimpleNamespace(
        analyze=AsyncMock(
            side_effect=[
                sample_analysis,
                RuntimeError("Invalid response"),
                sample_analysis,
            ]
        )
    )

    report = asyncio.run(
        run_benchmark(agent, benchmark_cases, "fake")
    )

    assert agent.analyze.await_count == 3
    assert report.metrics.successful_cases == 2
    assert report.metrics.analysis_success_rate == pytest.approx(2 / 3)
    assert report.cases[1].error_type == "RuntimeError"
    assert report.cases[1].evaluation.predicted is None
    assert report.stop_reason is None


def test_save_benchmark_report(
    tmp_path, benchmark_cases, sample_analysis
):
    agent = SimpleNamespace(
        analyze=AsyncMock(return_value=sample_analysis)
    )

    report = asyncio.run(
        run_benchmark(agent, benchmark_cases, "fake")
    )

    path = tmp_path / "results" / "benchmark.json"

    save_benchmark_report(report, path)

    loaded = BenchmarkReport.model_validate_json(
        path.read_text(encoding="utf-8")
    )

    assert loaded == report

def test_benchmark_stops_on_rate_limit(
    benchmark_cases, sample_analysis
):
    error = RateLimitError(
        "Quota exceeded",
        response=httpx.Response(
            429,
            request=httpx.Request(
                "POST",
                "https://example.com/v1/chat/completions",
            ),
        ),
        body=None,
    )

    agent = SimpleNamespace(
        analyze=AsyncMock(
            side_effect=[sample_analysis, error, sample_analysis]
        )
    )

    report = asyncio.run(
        run_benchmark(agent, benchmark_cases, "fake")
    )

    assert agent.analyze.await_count == 2
    assert report.planned_cases == 3
    assert report.metrics.total_cases == 2
    assert report.metrics.successful_cases == 1
    assert report.stop_reason == "RateLimitError"