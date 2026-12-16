"""Shared pytest fixtures."""

import pytest

from incident_manager.schemas import Ticket, TicketAnalysis


@pytest.fixture
def sample_ticket() -> Ticket:
    return Ticket(
        ticket_id="INC-001",
        project="Demo Project",
        ticket_type="Incident",
        typology="Application unavailable",
        application="Demo API",
        assignee="Application Support",
        summary="HTTP 503 after deployment",
        description="Multiple users cannot access the application.",
        environment="Pre-production",
        priority="Medium",
    )


@pytest.fixture
def sample_analysis() -> TicketAnalysis:
    return TicketAnalysis(
        summary="Application unavailable after deployment",
        predicted_ticket_type="Incident",
        predicted_typology="Application unavailable",
        suggested_priority="Medium",
        priority_justification="Incident affects pre-production",
        observed_facts=["HTTP 503 errors"],
        possible_causes=["Deployment issue"],
        missing_information=["Application logs"],
        detected_inconsistencies=[],
        investigation_steps=["Check application logs"],
        recommended_owner=None,
        teams_to_consult=[],
        reassignment_required=None,
    )
