"""Deterministic business rules for IT ticket analysis."""

from .schemas import Ticket, TicketAnalysis


def has_priority_mismatch(ticket: Ticket, analysis: TicketAnalysis) -> bool:
    """Check whether the suggested priority differs from the original."""

    if (ticket.priority is None) or (analysis.suggested_priority is None):
        return False

    return analysis.suggested_priority != ticket.priority


def has_typology_mismatch(ticket: Ticket, analysis: TicketAnalysis) -> bool:
    """Check whether the predicted typology differs from the original."""

    if (ticket.typology is None) or (analysis.predicted_typology is None):
        return False

    return analysis.predicted_typology != ticket.typology
