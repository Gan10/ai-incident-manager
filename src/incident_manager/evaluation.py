"""Data models and metrics for evaluating incident investigations."""

from pathlib import Path

from pydantic import BaseModel, ConfigDict, TypeAdapter

from .schemas import (
    IncidentTypology,
    Priority,
    Ticket,
    TicketAnalysis,
    TicketType,
)


class ExpectedAnalysis(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket_type: TicketType
    typology: IncidentTypology | None
    priority: Priority | None
    owner: str | None
    reassignment_required: bool | None


class EvaluationCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticket: Ticket
    expected: ExpectedAnalysis
    annotation_reason: str


class CaseEvaluation(BaseModel):
    ticket_id: str
    expected: ExpectedAnalysis
    predicted: TicketAnalysis | None


class AccuracyMetric(BaseModel):
    correct: int
    total: int
    accuracy: float | None


class EvaluationReport(BaseModel):
    total_cases: int
    successful_cases: int
    analysis_success_rate: float | None
    ticket_type: AccuracyMetric
    typology: AccuracyMetric
    priority: AccuracyMetric
    owner: AccuracyMetric
    reassignment: AccuracyMetric
    priority_macro_f1: float | None


def load_evaluation_cases(path: str | Path) -> list[EvaluationCase]:
    cases = TypeAdapter(list[EvaluationCase]).validate_json(
        Path(path).read_text(encoding="utf-8")
    )

    ticket_ids = [case.ticket.ticket_id for case in cases]

    if len(ticket_ids) != len(set(ticket_ids)):
        raise ValueError("Duplicate ticket IDs in evaluation dataset")

    return cases


def evaluate_case(
    case: EvaluationCase,
    analysis: TicketAnalysis | None,
) -> CaseEvaluation:
    return CaseEvaluation(
        ticket_id=case.ticket.ticket_id,
        expected=case.expected,
        predicted=analysis,
    )


def compute_accuracy(
    cases: list[CaseEvaluation],
    expected_field: str,
    predicted_field: str,
) -> AccuracyMetric:
    correct = sum(
        case.predicted is not None
        and getattr(case.expected, expected_field)
        == getattr(case.predicted, predicted_field)
        for case in cases
    )

    total = len(cases)

    return AccuracyMetric(
        correct=correct,
        total=total,
        accuracy=correct / total if total else None,
    )


def compute_priority_macro_f1(
    cases: list[CaseEvaluation],
) -> float | None:
    if not cases:
        return None

    labels = {case.expected.priority for case in cases}

    labels.update(
        case.predicted.suggested_priority
        for case in cases
        if case.predicted is not None
    )

    scores = []

    for label in labels:
        true_count = sum(
            case.expected.priority == label
            for case in cases
        )

        predicted_count = sum(
            case.predicted is not None
            and case.predicted.suggested_priority == label
            for case in cases
        )

        true_positives = sum(
            case.predicted is not None
            and case.expected.priority == label
            and case.predicted.suggested_priority == label
            for case in cases
        )

        denominator = true_count + predicted_count

        scores.append(
            2 * true_positives / denominator
            if denominator else 0.0
        )

    return sum(scores) / len(scores)


def compute_metrics(
    cases: list[CaseEvaluation],
) -> EvaluationReport:
    incidents = [
        case
        for case in cases
        if case.expected.ticket_type == TicketType.INCIDENT
    ]

    successful = sum(
        case.predicted is not None
        for case in cases
    )

    total = len(cases)

    return EvaluationReport(
        total_cases=total,
        successful_cases=successful,
        analysis_success_rate=successful / total if total else None,
        ticket_type=compute_accuracy(
            cases, "ticket_type", "predicted_ticket_type"
        ),
        typology=compute_accuracy(
            incidents, "typology", "predicted_typology"
        ),
        priority=compute_accuracy(
            incidents, "priority", "suggested_priority"
        ),
        owner=compute_accuracy(
            incidents, "owner", "recommended_owner"
        ),
        reassignment=compute_accuracy(
            incidents, "reassignment_required", "reassignment_required"
        ),
        priority_macro_f1=compute_priority_macro_f1(incidents),
    )