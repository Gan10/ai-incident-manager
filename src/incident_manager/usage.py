"""LLM usage tracking for agent benchmarks."""

from types import SimpleNamespace

from openai import AsyncOpenAI
from pydantic import BaseModel


class LLMCallUsage(BaseModel):
    requested_model: str
    actual_model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    cached_input_tokens: int | None = None
    error_type: str | None = None


class UsageSummary(BaseModel):
    sdk_calls: int
    responses_received: int
    calls_with_usage: int
    reported_input_tokens: int
    reported_output_tokens: int
    reported_total_tokens: int
    reported_cached_input_tokens: int


class UsageTrackingClient:
    def __init__(self, client: AsyncOpenAI):
        self.client = client
        self.calls: list[LLMCallUsage] = []
        self.chat = SimpleNamespace(completions=self)

    async def create(self, **kwargs):
        requested_model = kwargs["model"]

        try:
            response = await self.client.chat.completions.create(
                **kwargs
            )

        except Exception as exc:
            self.calls.append(
                LLMCallUsage(
                    requested_model=requested_model,
                    error_type=type(exc).__name__,
                )
            )
            raise

        usage = response.usage

        details = getattr(
            usage, "prompt_tokens_details", None
        )

        self.calls.append(
            LLMCallUsage(
                requested_model=requested_model,
                actual_model=response.model,
                input_tokens=getattr(usage, "prompt_tokens", None),
                output_tokens=getattr(usage, "completion_tokens", None),
                total_tokens=getattr(usage, "total_tokens", None),
                cached_input_tokens=getattr(details, "cached_tokens", None),
            )
        )

        return response


def summarize_usage(calls: list[LLMCallUsage]) -> UsageSummary:
    return UsageSummary(
        sdk_calls=len(calls),
        responses_received=sum(
            call.error_type is None for call in calls
        ),
        calls_with_usage=sum(
            call.input_tokens is not None
            and call.output_tokens is not None
            for call in calls
        ),
        reported_input_tokens=sum(
            call.input_tokens or 0 for call in calls
        ),
        reported_output_tokens=sum(
            call.output_tokens or 0 for call in calls
        ),
        reported_total_tokens=sum(
            call.total_tokens or 0 for call in calls
        ),
        reported_cached_input_tokens=sum(
            call.cached_input_tokens or 0 for call in calls
        ),
    )