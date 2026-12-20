"""Tests for historical incident retrieval."""

from unittest.mock import Mock

import numpy as np
import pytest

from incident_manager.retrieval import IncidentRetriever

INCIDENTS = [
    {"ticket_id": "HIST-001", "summary": "HTTP 503", "description": "Service unavailable"},
    {"ticket_id": "HIST-002", "summary": "Login failure", "description": "Authentication error"},
    {"ticket_id": "HIST-003", "summary": "Deployment failure", "description": "Application unavailable"}
]


def test_search_ranks_incidents():
    model = Mock()

    model.encode.side_effect = [
        np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]]),
        np.array([1.0, 0.0]),
        np.array([0.0, 1.0])
    ]

    retriever = IncidentRetriever(INCIDENTS, model)

    results = retriever.search("Service unavailable", top_k=2)

    assert [r["ticket_id"] for r in results] == ["HIST-001", "HIST-003"]
    assert results[0]["score"] == pytest.approx(1.0)

    results = retriever.search("Authentication error", top_k=1)

    assert results[0]["ticket_id"] == "HIST-002"
    assert model.encode.call_count == 3


def test_empty_dataset():
    model = Mock()

    with pytest.raises(ValueError, match="Incident dataset cannot be empty"):
        IncidentRetriever([], model)

    model.encode.assert_not_called()


@pytest.mark.parametrize("query, top_k", [("", 3), ("HTTP 503", 0)])
def test_invalid_search_parameters(query, top_k):
    model = Mock()
    model.encode.return_value = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])

    retriever = IncidentRetriever(INCIDENTS, model)

    with pytest.raises(ValueError):
        retriever.search(query, top_k)

    model.encode.assert_called_once()