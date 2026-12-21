"""In-memory repository for IT support tickets."""

from .schemas import Ticket


class TicketRepository:

    def __init__(self, tickets: list[Ticket]):
        self._tickets = {ticket.ticket_id: ticket.model_copy(deep=True) for ticket in tickets}

    def get(self, ticket_id: str) -> Ticket:
        return self._tickets[ticket_id].model_copy(deep=True)

    def save(self, ticket: Ticket) -> None:
        self._tickets[ticket.ticket_id] = ticket.model_copy(deep=True)