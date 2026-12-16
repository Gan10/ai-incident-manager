"""IT ticket classification and analysis service."""

from .llm_client import LLMClient
from .prompts import SYSTEM_PROMPT, build_user_prompt
from .schemas import Ticket, TicketAnalysis


class IncidentClassifier:
    """Orchestrates the analysis of IT support tickets."""

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client

    def analyze(self, ticket: Ticket) -> TicketAnalysis:
        """Analyze an incoming IT support ticket."""

        user_prompt = build_user_prompt(ticket)

        analysis = self.llm_client.generate_analysis(
            system_prompt=SYSTEM_PROMPT, user_prompt=user_prompt
        )

        return analysis
