from unittest.mock import Mock

import pytest

from incident_manager.classifier import IncidentClassifier
from incident_manager.llm_client import LLMClient
from incident_manager.prompts import SYSTEM_PROMPT, build_user_prompt


def test_analyze_ticket(sample_ticket, sample_analysis):

    mock_llm_client = Mock(spec=LLMClient)

    mock_llm_client.generate_analysis.return_value = sample_analysis

    classifier = IncidentClassifier(mock_llm_client)

    result = classifier.analyze(sample_ticket)

    assert result == sample_analysis

    mock_llm_client.generate_analysis.assert_called_once_with(
        system_prompt=SYSTEM_PROMPT, user_prompt=build_user_prompt(sample_ticket)
    )


def test_analyze_ticket_when_llm_unavailable(sample_ticket):

    mock_llm_client = Mock(spec=LLMClient)

    mock_llm_client.generate_analysis.side_effect = RuntimeError(
        "LLM provider unavailable"
    )

    classifier = IncidentClassifier(mock_llm_client)

    with pytest.raises(RuntimeError, match="LLM provider unavailable"):
        classifier.analyze(sample_ticket)
