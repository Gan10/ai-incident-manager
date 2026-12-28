"""Tests for incident evaluation metrics."""

from collections import Counter
from pathlib import Path

import pytest

from incident_manager.evaluation import (
    EvaluationCase,
    ExpectedAnalysis,
    compute_metrics,
    evaluate_case,
    load_evaluation_cases,
)
from incident_manager.schemas import IncidentTypology, Priority, TicketType


@pytest.fixture
def evaluation_case(sample_ticket):
    return EvaluationCase(
        ticket=sample_ticket,
        expected=ExpectedAnalysis(
            ticket_type=TicketType.INCIDENT,
            typology=sample_ticket.typology,
            priority=Priority.MEDIUM,
            owner="Application Support",
            reassignment_required=False,
        ),
        annotation_reason="Limited impact in pre-production.",
    )


@pytest.fixture
def correct_analysis(sample_analysis):
    return sample_analysis.model_copy(
        update={
            "recommended_owner": "Application Support",
            "reassignment_required": False,
        }
    )


def test_correct_prediction(evaluation_case, correct_analysis):
    result = evaluate_case(evaluation_case, correct_analysis)

    report = compute_metrics([result])

    assert report.total_cases == 1
    assert report.successful_cases == 1
    assert report.analysis_success_rate == 1.0
    assert report.ticket_type.accuracy == 1.0
    assert report.typology.accuracy == 1.0
    assert report.priority.accuracy == 1.0
    assert report.owner.accuracy == 1.0
    assert report.reassignment.accuracy == 1.0
    assert report.priority_macro_f1 == 1.0


def test_incorrect_priority(evaluation_case, correct_analysis):
    analysis = correct_analysis.model_copy(
        update={"suggested_priority": Priority.HIGH}
    )

    result = evaluate_case(evaluation_case, analysis)
    report = compute_metrics([result])

    assert report.priority.accuracy == 0.0
    assert report.typology.accuracy == 1.0
    assert report.owner.accuracy == 1.0


def test_request_excluded_from_incident_metrics(
    evaluation_case, correct_analysis
):
    case = evaluation_case.model_copy(
        update={
            "expected": ExpectedAnalysis(
                ticket_type=TicketType.REQUEST,
                typology=None,
                priority=None,
                owner=None,
                reassignment_required=None,
            )
        }
    )

    analysis = correct_analysis.model_copy(
        update={"predicted_ticket_type": TicketType.REQUEST}
    )

    result = evaluate_case(case, analysis)
    report = compute_metrics([result])

    assert report.ticket_type.accuracy == 1.0
    assert report.typology.total == 0
    assert report.priority.total == 0
    assert report.owner.total == 0
    assert report.reassignment.total == 0
    assert report.priority.accuracy is None
    assert report.priority_macro_f1 is None


def test_misclassified_incident_remains_in_metrics(
    evaluation_case, correct_analysis
):
    analysis = correct_analysis.model_copy(
        update={"predicted_ticket_type": TicketType.REQUEST}
    )

    result = evaluate_case(evaluation_case, analysis)
    report = compute_metrics([result])

    assert report.ticket_type.accuracy == 0.0
    assert report.priority.total == 1
    assert report.typology.total == 1


def test_correct_abstention(evaluation_case, correct_analysis):
    expected = evaluation_case.expected.model_copy(
        update={"priority": None}
    )

    case = evaluation_case.model_copy(
        update={"expected": expected}
    )

    analysis = correct_analysis.model_copy(
        update={"suggested_priority": None}
    )

    report = compute_metrics([evaluate_case(case, analysis)])

    assert report.priority.accuracy == 1.0
    assert report.priority_macro_f1 == 1.0
    assert report.analysis_success_rate == 1.0


def test_failed_analysis(evaluation_case):
    expected = evaluation_case.expected.model_copy(
        update={"priority": None}
    )

    case = evaluation_case.model_copy(
        update={"expected": expected}
    )

    report = compute_metrics([evaluate_case(case, None)])

    assert report.total_cases == 1
    assert report.successful_cases == 0
    assert report.analysis_success_rate == 0.0
    assert report.ticket_type.accuracy == 0.0
    assert report.priority.accuracy == 0.0
    assert report.priority_macro_f1 == 0.0


def test_priority_macro_f1(evaluation_case, correct_analysis):
    high_priority_case = evaluation_case.model_copy(
        update={
            "expected": evaluation_case.expected.model_copy(
                update={"priority": Priority.HIGH}
            )
        }
    )

    results = [
        evaluate_case(evaluation_case, correct_analysis),
        evaluate_case(evaluation_case, correct_analysis),
        evaluate_case(high_priority_case, correct_analysis),
    ]

    report = compute_metrics(results)

    assert report.priority.accuracy == pytest.approx(2 / 3)
    assert report.priority_macro_f1 == pytest.approx(0.4)


def test_empty_evaluation():
    report = compute_metrics([])

    assert report.total_cases == 0
    assert report.successful_cases == 0
    assert report.analysis_success_rate is None
    assert report.priority.accuracy is None
    assert report.priority_macro_f1 is None


def test_duplicate_ticket_ids(tmp_path, evaluation_case):
    path = tmp_path / "cases.json"

    case_json = evaluation_case.model_dump_json()

    path.write_text(
        f"[{case_json}, {case_json}]",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate ticket IDs"):
        load_evaluation_cases(path)


def test_dataset_integrity():
    path = (
        Path(__file__).resolve().parents[1]
        / "evaluation"
        / "cases.json"
    )

    cases = load_evaluation_cases(path)

    distribution = Counter(
        case.expected.ticket_type for case in cases
    )

    typologies = {
        case.expected.typology
        for case in cases
        if case.expected.ticket_type == TicketType.INCIDENT
        and case.expected.typology is not None
    }

    assert len(cases) == 30
    assert distribution[TicketType.INCIDENT] == 22
    assert distribution[TicketType.REQUEST] == 8
    assert typologies == set(IncidentTypology)