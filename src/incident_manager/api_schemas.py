"""HTTP request and response models."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, StrictBool

from .schemas import InvestigationResult, Ticket, TicketChangeProposal


class InvestigationResponse(BaseModel):
    investigation_id: str
    ticket_id: str
    result: InvestigationResult
    proposal: TicketChangeProposal
    status: Literal["pending", "no_changes", "applied", "rejected", "conflict"]
    updated_ticket: Ticket | None = None


class ApprovalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approved: StrictBool