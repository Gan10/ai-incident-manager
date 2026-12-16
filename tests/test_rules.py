"""Unit tests for deterministic business rules."""

import pytest

from incident_manager.rules import (
    has_priority_mismatch,
    has_typology_mismatch,
)
from incident_manager.schemas import (
    IncidentTypology,
    Priority,
)


def test_sample_ticket(sample_ticket):
    assert sample_ticket.priority == Priority.MEDIUM


def test_identical_priorities(sample_ticket, sample_analysis):

    result = has_priority_mismatch(sample_ticket, sample_analysis)

    assert result is False


def test_different_priorities(sample_ticket, sample_analysis):

    sample_analysis.suggested_priority = Priority.HIGH

    result = has_priority_mismatch(sample_ticket, sample_analysis)

    assert result is True


@pytest.mark.parametrize(
    "original, suggested, expected",
    [
        (Priority.MEDIUM, Priority.HIGH, True),
        (Priority.MEDIUM, Priority.MEDIUM, False),
        (Priority.MEDIUM, None, False),
        (None, Priority.HIGH, False),
        (None, None, False),
    ],
)
def test_priority_mismatch(
    sample_ticket, sample_analysis, original, suggested, expected
):
    # Arrange
    sample_ticket.priority = original
    sample_analysis.suggested_priority = suggested

    # Act
    result = has_priority_mismatch(sample_ticket, sample_analysis)

    # Assert
    assert result is expected


@pytest.mark.parametrize(
    "original, predicted, expected",
    [
        (
            IncidentTypology.APPLICATION_UNAVAILABLE,
            IncidentTypology.LOW_PERFORMANCE,
            True,
        ),
        (
            IncidentTypology.APPLICATION_UNAVAILABLE,
            IncidentTypology.APPLICATION_UNAVAILABLE,
            False,
        ),
        (IncidentTypology.APPLICATION_UNAVAILABLE, None, False),
        (None, IncidentTypology.LOW_PERFORMANCE, False),
        (None, None, False),
    ],
)
def test_typology_mismatch(
    sample_ticket, sample_analysis, original, predicted, expected
):
    # Arrange
    sample_ticket.typology = original
    sample_analysis.predicted_typology = predicted

    # Act
    result = has_typology_mismatch(sample_ticket, sample_analysis)

    # Assert
    assert result is expected
