"""Regression tests for controlled ticket modifications."""

import pytest
from langgraph.types import Command

from incident_manager.approval import TicketApprovalWorkflow
from incident_manager.repository import TicketRepository
from incident_manager.schemas import Priority


@pytest.fixture
def approval_workflow(sample_ticket, sample_analysis):
    sample_ticket.priority = Priority.MEDIUM
    sample_analysis.suggested_priority = Priority.HIGH
    sample_analysis.predicted_typology = sample_ticket.typology
    sample_analysis.reassignment_required = False

    repository = TicketRepository([sample_ticket])
    workflow = TicketApprovalWorkflow(repository)

    return workflow, repository


@pytest.mark.parametrize(
    "approved, expected_status, expected_priority",
    [
        (True, "applied", Priority.HIGH),
        (False, "rejected", Priority.MEDIUM)
    ]
)
def test_approval_decision(approval_workflow, sample_ticket, sample_analysis, approved, expected_status, expected_priority):

    workflow, repository = approval_workflow
    config = {"configurable": {"thread_id": "test-approval"}}

    result = workflow.graph.invoke({"ticket": sample_ticket, "analysis": sample_analysis}, config=config)

    assert result["status"] == "pending"
    assert repository.get(sample_ticket.ticket_id).priority == Priority.MEDIUM

    result = workflow.graph.invoke(Command(resume=approved), config=config)

    assert result["status"] == expected_status
    assert repository.get(sample_ticket.ticket_id).priority == expected_priority


def test_approval_conflict(approval_workflow, sample_ticket, sample_analysis):

    workflow, repository = approval_workflow
    config = {"configurable": {"thread_id": "test-conflict"}}

    workflow.graph.invoke({"ticket": sample_ticket, "analysis": sample_analysis}, config=config)

    current_ticket = repository.get(sample_ticket.ticket_id)
    current_ticket.summary = "Updated by another analyst"
    repository.save(current_ticket)

    result = workflow.graph.invoke(Command(resume=True), config=config)

    assert result["status"] == "conflict"
    assert repository.get(sample_ticket.ticket_id) == current_ticket


def test_no_changes(approval_workflow, sample_ticket, sample_analysis):

    workflow, repository = approval_workflow
    config = {"configurable": {"thread_id": "test-no-changes"}}

    sample_analysis.suggested_priority = sample_ticket.priority

    result = workflow.graph.invoke({"ticket": sample_ticket, "analysis": sample_analysis}, config=config)

    assert result["status"] == "no_changes"
    assert "__interrupt__" not in result
    assert repository.get(sample_ticket.ticket_id) == sample_ticket