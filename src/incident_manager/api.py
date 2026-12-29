"""HTTP API for AI Incident Manager."""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from langgraph.types import Command
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    RateLimitError,
)
from pydantic import ValidationError
from sentence_transformers import SentenceTransformer

from .api_schemas import ApprovalDecision, InvestigationResponse
from .approval import TicketApprovalWorkflow
from .graph import IncidentGraphAgent
from .repository import TicketRepository
from .retrieval import IncidentRetriever
from .schemas import Ticket


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()

    root = Path(__file__).resolve().parents[2]

    data_path = root / "data/historical_incidents.json"
    policy_path = root / "evaluation/policy.md"

    with data_path.open(encoding="utf-8") as file:
        incidents = json.load(file)

    business_policy = policy_path.read_text(encoding="utf-8")

    embedding_model = SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2",
        device="cpu",
    )

    retriever = IncidentRetriever(incidents, embedding_model)

    async with AsyncOpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        max_retries=0,
        timeout=30.0,
    ) as client:
        app.state.agent = IncidentGraphAgent(
            client=client,
            model="gpt-6-luna",
            retriever=retriever,
            business_policy=business_policy,
            reasoning_effort="none",
        )

        app.state.repository = TicketRepository([])
        app.state.approval = TicketApprovalWorkflow(app.state.repository)
        app.state.investigations = {}
        app.state.approval_lock = asyncio.Lock()

        yield


app = FastAPI(
    title="AI Incident Manager",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post(
    "/investigations",
    response_model=InvestigationResponse,
    status_code=201,
)
async def investigate(
    ticket: Ticket,
    request: Request,
) -> InvestigationResponse:
    state = request.app.state

    async with state.approval_lock:
        try:
            stored_ticket = state.repository.get(ticket.ticket_id)
        except KeyError:
            state.repository.save(ticket)
        else:
            if stored_ticket != ticket:
                raise HTTPException(
                    status_code=409,
                    detail="Ticket differs from stored version",
                )

    try:
        investigation = await state.agent.run(ticket)

    except RateLimitError as exc:
        raise HTTPException(
            status_code=503,
            detail="LLM provider rate limit reached",
        ) from exc

    except APITimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="LLM provider timeout",
        ) from exc

    except (APIConnectionError, APIStatusError) as exc:
        raise HTTPException(
            status_code=502,
            detail="LLM provider unavailable",
        ) from exc

    except ValidationError as exc:
        raise HTTPException(
            status_code=502,
            detail="Invalid investigation data",
        ) from exc

    investigation_id = uuid4().hex
    config = {"configurable": {"thread_id": investigation_id}}

    async with state.approval_lock:
        approval = await state.approval.graph.ainvoke(
            {
                "ticket": ticket,
                "analysis": investigation.analysis,
            },
            config=config,
        )

        response = InvestigationResponse(
            investigation_id=investigation_id,
            ticket_id=ticket.ticket_id,
            result=investigation,
            proposal=approval["proposal"],
            status=approval["status"],
        )

        state.investigations[investigation_id] = response

    return response


@app.get(
    "/investigations/{investigation_id}",
    response_model=InvestigationResponse,
)
async def get_investigation(
    investigation_id: str,
    request: Request,
) -> InvestigationResponse:
    investigation = request.app.state.investigations.get(
        investigation_id
    )

    if investigation is None:
        raise HTTPException(
            status_code=404,
            detail="Investigation not found",
        )

    return investigation


@app.post(
    "/investigations/{investigation_id}/decision",
    response_model=InvestigationResponse,
)
async def decide_investigation(
    investigation_id: str,
    decision: ApprovalDecision,
    request: Request,
) -> InvestigationResponse:
    state = request.app.state

    async with state.approval_lock:
        investigation = state.investigations.get(investigation_id)

        if investigation is None:
            raise HTTPException(
                status_code=404,
                detail="Investigation not found",
            )

        if investigation.status != "pending":
            raise HTTPException(
                status_code=409,
                detail="Investigation already resolved",
            )

        config = {"configurable": {"thread_id": investigation_id}}

        result = await state.approval.graph.ainvoke(
            Command(resume=decision.approved),
            config=config,
        )

        response = InvestigationResponse(
            investigation_id=investigation_id,
            ticket_id=investigation.ticket_id,
            result=investigation.result,
            proposal=investigation.proposal,
            status=result["status"],
            updated_ticket=result.get("updated_ticket"),
        )

        state.investigations[investigation_id] = response

        if response.status == "conflict":
            raise HTTPException(
                status_code=409,
                detail="Ticket changed while awaiting approval",
            )

        return response