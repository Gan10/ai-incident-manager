"""Human approval workflow for controlled ticket modifications."""

from typing import NotRequired, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .proposals import apply_proposal, build_proposal
from .repository import TicketRepository
from .schemas import Ticket, TicketAnalysis, TicketChangeProposal


class ApprovalState(TypedDict):
    ticket: Ticket
    analysis: TicketAnalysis
    proposal: NotRequired[TicketChangeProposal]
    approved: NotRequired[bool]
    updated_ticket: NotRequired[Ticket]
    status: NotRequired[str]

class TicketApprovalWorkflow:

    def __init__(self, repository: TicketRepository):
        self.repository = repository
        self.graph = self.build_graph()

    def prepare_proposal(self, state: ApprovalState) -> dict:
        proposal = build_proposal(state["ticket"], state["analysis"])
        return {"proposal": proposal, "status": "pending" if proposal.changes else "no_changes"}

    def route_proposal(self, state: ApprovalState) -> str:
        return "review" if state["proposal"].changes else "end"

    def review_proposal(self, state: ApprovalState) -> dict:
        approved = interrupt(state["proposal"].model_dump(mode="json"))

        if not isinstance(approved, bool):
            raise TypeError("Approval must be a boolean")

        return {"approved": approved, "status": "approved" if approved else "rejected"}

    def route_review(self, state: ApprovalState) -> str:
        return "apply" if state["approved"] is True else "end"

    def apply_changes(self, state: ApprovalState) -> dict:
        if state.get("approved") is not True:
            raise PermissionError("Human approval is required")

        current_ticket = self.repository.get(state["proposal"].ticket_id)

        if current_ticket != state["ticket"]:
            return {"status": "conflict"}

        updated_ticket = apply_proposal(current_ticket, state["proposal"])

        self.repository.save(updated_ticket)

        return {"updated_ticket": updated_ticket, "status": "applied"}

    def build_graph(self):
        builder = StateGraph(ApprovalState)

        builder.add_node("prepare_proposal", self.prepare_proposal)
        builder.add_node("review", self.review_proposal)
        builder.add_node("apply", self.apply_changes)

        builder.add_edge(START, "prepare_proposal")
        builder.add_conditional_edges("prepare_proposal", self.route_proposal, {"review": "review", "end": END})
        builder.add_conditional_edges("review", self.route_review, {"apply": "apply", "end": END})
        builder.add_edge("apply", END)

        allowed_types = [
            "TicketType", "IncidentTypology", "Environment",
            "Priority", "TicketStatus", "Ticket", "TicketAnalysis",
            "TicketChange", "TicketChangeProposal"
        ]

        serializer = JsonPlusSerializer(allowed_msgpack_modules=[("incident_manager.schemas", name) for name in allowed_types])

        return builder.compile(checkpointer=InMemorySaver(serde=serializer))