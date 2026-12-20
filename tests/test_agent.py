"""Regression tests for manual and LangGraph incident agents."""

import asyncio
import json
from unittest.mock import Mock

import pytest
from openai.types.chat import ChatCompletion

from incident_manager.agent import IncidentAgent
from incident_manager.graph import IncidentGraphAgent
from incident_manager.schemas import Ticket

ANALYSIS = json.dumps({
    "summary": "Application unavailable after deployment",
    "predicted_ticket_type": "Incident",
    "predicted_typology": None,
    "suggested_priority": None,
    "priority_justification": "Insufficient information to determine priority",
    "observed_facts": [],
    "possible_causes": [],
    "missing_information": [],
    "detected_inconsistencies": [],
    "investigation_steps": [],
    "recommended_owner": None,
    "teams_to_consult": [],
    "reassignment_required": None
})

TOOL_CALL = [{
    "id": "c1",
    "type": "function",
    "function": {
        "name": "get_application_info",
        "arguments": '{"application_name": "Demo API"}'
    }
}]


@pytest.fixture(params=[IncidentAgent, IncidentGraphAgent], ids=["manual", "langgraph"])
def agent_class(request):
    return request.param


def reply(content=None, tool_calls=None):
    return ChatCompletion.model_validate({
        "id": "x",
        "object": "chat.completion",
        "created": 0,
        "model": "fake",
        "choices": [{
            "index": 0,
            "finish_reason": "tool_calls" if tool_calls else "stop",
            "message": {"role": "assistant", "content": content, "tool_calls": tool_calls}
        }]
    })


class FakeClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []
        self.chat = self.completions = self

    async def create(self, **kwargs):
        self.calls.append({**kwargs, "messages": list(kwargs["messages"])})
        return self.replies.pop(0)


def run(client, agent_class, **kwargs):
    ticket = Ticket(
        ticket_id="INC-001",
        project="Demo",
        ticket_type="Incident",
        application="Demo API",
        summary="HTTP 503",
        description="Application unavailable after deployment."
    )

    return asyncio.run(agent_class(client, "fake", **kwargs).analyze(ticket))


def test_retries_when_required_is_ignored_then_executes_tool(agent_class):
    client = FakeClient([reply(ANALYSIS), reply(tool_calls=TOOL_CALL), reply("done"), reply(ANALYSIS)])

    assert run(client, agent_class).summary == "Application unavailable after deployment"

    assert [c.get("tool_choice") for c in client.calls] == ["required", "required", "auto", None]

    tool_message = client.calls[-2]["messages"][-1]
    assert tool_message["role"] == "tool"
    assert "Application Support" in tool_message["content"]

    final_message = client.calls[-1]["messages"][-1]
    assert final_message["role"] == "user"
    assert "Application Support" in final_message["content"]

    assert not any("tools" in c and "response_format" in c for c in client.calls)


def test_fails_explicitly_when_no_tool_is_ever_called(agent_class):
    client = FakeClient([reply(ANALYSIS)] * 2)

    with pytest.raises(RuntimeError, match="Maximum agent turns"):
        run(client, agent_class, max_turns=2)

    assert len(client.calls) == 2


def test_invalid_tool_arguments_do_not_satisfy_requirement(agent_class):
    invalid_tool_call = [{
        "id": "c2",
        "type": "function",
        "function": {
            "name": "get_application_info",
            "arguments": '{"application_name": 123}'
        }
    }]

    client = FakeClient([reply(tool_calls=invalid_tool_call), reply(ANALYSIS)])

    with pytest.raises(RuntimeError, match="Maximum agent turns"):
        run(client, agent_class, max_turns=2)

    assert [c.get("tool_choice") for c in client.calls] == ["required", "required"]
    assert "error" in json.loads(client.calls[1]["messages"][-1]["content"])
    assert len(client.calls) == 2

def test_history_is_available_during_investigation_and_synthesis():
    retriever = Mock()
    retriever.search.return_value = [{"ticket_id": "HIST-007", "resolution": "Corrected readiness probe configuration"}]

    client = FakeClient([reply(tool_calls=TOOL_CALL), reply("done"), reply(ANALYSIS)])

    run(client, IncidentGraphAgent, retriever=retriever)

    assert "HIST-007" in client.calls[0]["messages"][-1]["content"]
    assert "HIST-007" in client.calls[-1]["messages"][-1]["content"]
    retriever.search.assert_called_once()
