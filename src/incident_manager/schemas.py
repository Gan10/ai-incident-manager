"""Data models for the AI Incident Manager application."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TicketType(str, Enum):
    INCIDENT = "Incident"
    REQUEST = "Request"


class TicketStatus(str, Enum):
    OPEN = "Open"
    ACKNOWLEDGED = "Acknowledged"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class IncidentTypology(str, Enum):
    APPLICATION_UNAVAILABLE = "Application unavailable"
    ABNORMAL_BEHAVIOUR = "Abnormal behaviour"
    COMPONENT_UNAVAILABLE = "Component unavailable"
    FUNCTION_UNAVAILABLE = "Function unavailable"
    INCORRECT_PROFILE = "Incorrect profile"
    LOGON_FAILURE = "Logon failure"
    LOW_PERFORMANCE = "Low performance"
    WRONG_OR_MISSING_DATA = "Wrong or missing data"
    WRONG_RESULT = "Wrong result"
    OTHER = "Other"


class Environment(str, Enum):
    PRODUCTION = "Production"
    PRE_PRODUCTION = "Pre-production"
    DEVELOPMENT = "Development"
    OTHER = "Other"


class Priority(str, Enum):
    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Ticket(BaseModel):
    """Represents an incoming IT support ticket."""

    model_config = ConfigDict(extra="forbid")

    ticket_id: str = Field(min_length=1)
    project: str = Field(min_length=1)

    ticket_type: TicketType
    typology: IncidentTypology | None = None

    application: str | None = None
    assignee: str | None = None

    summary: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=1)

    environment: Environment | None = None
    priority: Priority | None = None

    status: TicketStatus = TicketStatus.OPEN
    labels: list[str] = Field(default_factory=list)


class TicketAnalysis(BaseModel):
    """Represents the AI-generated analysis of an IT support ticket."""

    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)

    predicted_ticket_type: TicketType
    predicted_typology: IncidentTypology | None

    suggested_priority: Priority | None
    priority_justification: str = Field(min_length=1)

    observed_facts: list[str]
    possible_causes: list[str]

    missing_information: list[str]
    detected_inconsistencies: list[str]

    investigation_steps: list[str]

    recommended_owner: str | None
    teams_to_consult: list[str]
    reassignment_required: bool | None


class InvestigationResult(BaseModel):
    """Analysis together with the context a human reviewer needs to assess it."""

    model_config = ConfigDict(extra="forbid")

    analysis: TicketAnalysis
    evidence: list[dict]
    historical_incidents: list[dict]
    priority_mismatch: bool
    typology_mismatch: bool


class ApplicationLookup(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    application_name: str = Field(min_length=1)


class TicketChange(BaseModel):
    """Represents a proposed modification to a ticket."""

    model_config = ConfigDict(extra="forbid")

    field: Literal["priority", "typology", "assignee"]
    old_value: str | None
    new_value: str = Field(min_length=1)
    justification: str = Field(min_length=1)


class TicketChangeProposal(BaseModel):
    """Groups proposed modifications requiring human approval."""

    model_config = ConfigDict(extra="forbid")

    ticket_id: str = Field(min_length=1)
    changes: list[TicketChange] = Field(default_factory=list)
