"""Unit tests for structured LLM communication."""

from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from incident_manager.llm_client import LLMClient
from incident_manager.schemas import TicketAnalysis


def test_generate_analysis_valid_response(sample_analysis):

    mock_sdk = build_mock_sdk(content=sample_analysis.model_dump_json())

    llm_client = LLMClient(client=mock_sdk)

    analysis = llm_client.generate_analysis(
        "You are an IT support analyst.", "Analyze the ticket."
    )

    assert isinstance(analysis, TicketAnalysis)
    assert analysis == sample_analysis

    mock_sdk.chat.completions.create.assert_called_once()


def test_generate_analysis_invalid_json():

    mock_sdk = build_mock_sdk(content="This is not valid JSON")

    llm_client = LLMClient(client=mock_sdk)

    with pytest.raises(ValidationError):
        llm_client.generate_analysis(
            "You are an IT support analyst.", "Analyze the ticket."
        )

    mock_sdk.chat.completions.create.assert_called_once()


def build_mock_sdk(
    content: str | None, finish_reason: str = "stop", refusal: str | None = None
) -> Mock:
    """Build a simulated SDK client with a configurable response."""

    mock_sdk = Mock(spec=["chat"])
    mock_response = Mock()
    mock_choice = Mock()

    mock_choice.finish_reason = finish_reason
    mock_choice.message.refusal = refusal
    mock_choice.message.content = content

    mock_response.choices = [mock_choice]

    mock_sdk.chat.completions.create.return_value = mock_response

    return mock_sdk
