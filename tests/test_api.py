"""Integration tests for the HTTP API."""

import asyncio
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import APITimeoutError

from incident_manager.api import app
from incident_manager.approval import TicketApprovalWorkflow
from incident_manager.graph import IncidentGraphAgent
from incident_manager.repository import TicketRepository
from incident_manager.schemas import InvestigationResult, Priority


@pytest.fixture
def api_client(monkeypatch, sample_analysis):
    sample_analysis.suggested_priority = Priority.HIGH

    agent = Mock(spec=IncidentGraphAgent)
    agent.run = AsyncMock(return_value=InvestigationResult(
        analysis=sample_analysis,
        evidence=[],
        historical_incidents=[],
        priority_mismatch=True,
        typology_mismatch=False
    ))

    @asynccontextmanager
    async def test_lifespan(app):
        app.state.agent = agent
        app.state.repository = TicketRepository([])
        app.state.approval = TicketApprovalWorkflow(app.state.repository)
        app.state.investigations = {}
        app.state.approval_lock = asyncio.Lock()
        yield

    monkeypatch.setattr(app.router, "lifespan_context", test_lifespan)

    with TestClient(app) as client:
        yield client


def test_health(api_client):
    response = api_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_create_investigation(api_client, sample_ticket):
    response = api_client.post("/investigations", json=sample_ticket.model_dump(mode="json"))

    data = response.json()

    assert response.status_code == 201
    assert data["status"] == "pending"
    assert data["updated_ticket"] is None
    assert data["proposal"]["changes"][0]["new_value"] == "High"

def test_approve_investigation(api_client, sample_ticket):
    response = api_client.post("/investigations", json=sample_ticket.model_dump(mode="json"))
    investigation_id = response.json()["investigation_id"]

    response = api_client.post(f"/investigations/{investigation_id}/decision", json={"approved": True})
    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "applied"
    assert data["updated_ticket"]["priority"] == "High"

def test_reject_investigation(api_client, sample_ticket):
    response = api_client.post("/investigations", json=sample_ticket.model_dump(mode="json"))
    investigation_id = response.json()["investigation_id"]

    response = api_client.post(f"/investigations/{investigation_id}/decision", json={"approved": False})
    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "rejected"
    assert data["updated_ticket"] is None

    stored_ticket = api_client.app.state.repository.get(sample_ticket.ticket_id)

    assert stored_ticket.priority == Priority.MEDIUM

def test_duplicate_approval(api_client, sample_ticket):
    response = api_client.post("/investigations", json=sample_ticket.model_dump(mode="json"))
    investigation_id = response.json()["investigation_id"]

    url = f"/investigations/{investigation_id}/decision"

    first = api_client.post(url, json={"approved": True})
    second = api_client.post(url, json={"approved": True})

    assert first.status_code == 200
    assert second.status_code == 409

def test_llm_timeout(api_client, sample_ticket):
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    api_client.app.state.agent.run.side_effect = APITimeoutError(request=request)

    response = api_client.post("/investigations", json=sample_ticket.model_dump(mode="json"))

    assert response.status_code == 504
    assert response.json()["detail"] == "LLM provider timeout"