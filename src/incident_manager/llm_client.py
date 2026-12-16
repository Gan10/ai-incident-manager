"""LLM client for structured IT ticket analysis."""

from openai import OpenAI

from .config import DEFAULT_MODEL, DEFAULT_TEMPERATURE
from .schemas import TicketAnalysis

"""LLM client for structured IT ticket analysis."""


class LLMClient:
    """Handles communication with an LLM provider."""

    def __init__(
        self,
        client: OpenAI,
        model: str = DEFAULT_MODEL,
        temperature: float = DEFAULT_TEMPERATURE,
    ):
        self.client = client
        self.model = model
        self.temperature = temperature

    def generate_analysis(self, system_prompt: str, user_prompt: str) -> TicketAnalysis:
        """Request a structured analysis of an IT support ticket."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        response = self.client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            messages=messages,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "ticket_analysis",
                    "strict": True,
                    "schema": TicketAnalysis.model_json_schema(),
                },
            },
        )

        if not response.choices:
            raise RuntimeError("No LLM response choices")

        choice = response.choices[0]

        if choice.message.refusal:
            raise RuntimeError(choice.message.refusal)

        if choice.finish_reason != "stop":
            raise RuntimeError("Incomplete LLM response")

        raw_response = choice.message.content

        if not raw_response:
            raise RuntimeError("Empty LLM response")

        return TicketAnalysis.model_validate_json(raw_response)
