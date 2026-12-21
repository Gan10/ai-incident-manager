"""Build controlled ticket change proposals from incident analyses."""

import json

from .schemas import Ticket, TicketAnalysis, TicketChange, TicketChangeProposal
from .tools import get_application_info


def build_proposal(ticket: Ticket, analysis: TicketAnalysis) -> TicketChangeProposal:
    """Convert AI recommendations into proposed ticket changes."""

    changes = []

    if ticket.ticket_type != "Incident":
        return TicketChangeProposal(ticket_id=ticket.ticket_id)

    if analysis.suggested_priority is not None and analysis.suggested_priority != ticket.priority:
        change = TicketChange(
            field="priority",
            old_value=ticket.priority.value if ticket.priority is not None else None,
            new_value=analysis.suggested_priority.value,
            justification=analysis.priority_justification
        )
        changes.append(change)

    if analysis.predicted_typology is not None and analysis.predicted_typology != ticket.typology:
        change = TicketChange(
            field="typology",
            old_value=ticket.typology.value if ticket.typology is not None else None,
            new_value=analysis.predicted_typology.value,
            justification="The incident analysis suggests a different typology."
        )
        changes.append(change)

    if analysis.reassignment_required is True and ticket.application:
        application_info = get_application_info(ticket.application)
        catalog_owner = application_info.get("owner")

        if catalog_owner and analysis.recommended_owner == catalog_owner and ticket.assignee != catalog_owner:
            changes.append(TicketChange(
                field="assignee",
                old_value=ticket.assignee,
                new_value=catalog_owner,
                justification="The application catalog confirms the recommended owner."
            ))

    return TicketChangeProposal(ticket_id=ticket.ticket_id, changes=changes)

def apply_proposal(ticket: Ticket, proposal: TicketChangeProposal) -> Ticket:
    """Build a validated ticket containing the proposed changes."""

    if ticket.ticket_id != proposal.ticket_id:
        raise ValueError("Proposal does not match the ticket")

    data = ticket.model_dump(mode="json")

    for change in proposal.changes:

        if data[change.field] != change.old_value:
            raise ValueError("Ticket has changed since the proposal")

        data[change.field] = change.new_value

    return Ticket.model_validate_json(json.dumps(data))