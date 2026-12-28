"""Tests for LLM usage tracking."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from incident_manager.usage import (
    UsageTrackingClient,
    summarize_usage,
)


def make_client(create):
    return SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=create)
        )
    )


def test_track_successful_call():
    response = SimpleNamespace(
        model="fake-model",
        usage=SimpleNamespace(
            prompt_tokens=100,
            completion_tokens=40,
            total_tokens=140,
            prompt_tokens_details=SimpleNamespace(
                cached_tokens=20
            ),
        ),
    )

    client = make_client(
        AsyncMock(return_value=response)
    )

    tracker = UsageTrackingClient(client)

    result = asyncio.run(
        tracker.chat.completions.create(
            model="fake",
            messages=[],
        )
    )

    assert result is response
    assert len(tracker.calls) == 1

    call = tracker.calls[0]

    assert call.requested_model == "fake"
    assert call.actual_model == "fake-model"
    assert call.input_tokens == 100
    assert call.output_tokens == 40
    assert call.total_tokens == 140
    assert call.cached_input_tokens == 20
    assert call.error_type is None

    summary = summarize_usage(tracker.calls)

    assert summary.sdk_calls == 1
    assert summary.calls_with_usage == 1
    assert summary.reported_total_tokens == 140


def test_missing_usage():
    response = SimpleNamespace(
        model="fake-model",
        usage=None,
    )

    tracker = UsageTrackingClient(
        make_client(AsyncMock(return_value=response))
    )

    asyncio.run(
        tracker.chat.completions.create(
            model="fake",
            messages=[],
        )
    )

    summary = summarize_usage(tracker.calls)

    assert summary.sdk_calls == 1
    assert summary.responses_received == 1
    assert summary.calls_with_usage == 0
    assert tracker.calls[0].total_tokens is None


def test_failed_call():
    tracker = UsageTrackingClient(
        make_client(
            AsyncMock(side_effect=RuntimeError("API error"))
        )
    )

    with pytest.raises(RuntimeError, match="API error"):
        asyncio.run(
            tracker.chat.completions.create(
                model="fake",
                messages=[],
            )
        )

    assert len(tracker.calls) == 1
    assert tracker.calls[0].error_type == "RuntimeError"

    summary = summarize_usage(tracker.calls)

    assert summary.sdk_calls == 1
    assert summary.responses_received == 0
    assert summary.calls_with_usage == 0