"""Read-only investigation tools backed by synthetic IT data."""

from pydantic import ValidationError

from .schemas import ApplicationLookup

APPLICATION_CATALOG = {
    "Demo API": {
        "owner": "Application Support",
        "technical_team": "Backend Engineering",
        "criticality": "High"
    },
    "Payment API": {
        "owner": "Payment Support",
        "technical_team": "Payment Engineering",
        "criticality": "Critical"
    }
}

DEPLOYMENTS = {
    "Demo API": [
        {"version": "2.3.1", "environment": "Pre-production", "date": "2026-12-18"},
        {"version": "2.3.0", "environment": "Production", "date": "2026-12-01"}
    ],
    "Payment API": [
        {"version": "1.5.0", "environment": "Production", "date": "2026-12-15"}
    ]
}

DEPENDENCIES = {"Demo API": ["PostgreSQL", "Redis"],"Payment API": ["PostgreSQL", "Authentication API"]}

def get_application_info(application_name: str) -> dict:
    """Retrieve application ownership and business criticality."""
    return APPLICATION_CATALOG.get(application_name, {"error": "Application not found"})

def get_recent_deployments(application_name: str) -> dict:
    """Retrieve recent deployments, including environment, version and date."""
    deployments = DEPLOYMENTS.get(application_name)

    if deployments is None:
        return {"error": "Deployments not found"}

    return {"deployments": deployments}


def get_application_dependencies(application_name: str) -> dict:
    """Retrieve application dependencies."""
    dependencies = DEPENDENCIES.get(application_name)

    if dependencies is None:
        return {"error": "Dependencies not found"}

    return {"dependencies": dependencies}


FUNCTIONS = [get_application_info, get_recent_deployments, get_application_dependencies]

AVAILABLE_TOOLS = {func.__name__: func for func in FUNCTIONS}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": func.__doc__,
            "parameters": ApplicationLookup.model_json_schema()
        }
    }
    for func in FUNCTIONS
]

def execute_tool(name: str, arguments: str) -> dict:
    if name not in AVAILABLE_TOOLS:
        return {"error": "Unknown tool"}

    try:
        validated = ApplicationLookup.model_validate_json(arguments)
    except ValidationError:
        return {"error": "Invalid tool arguments"}

    return AVAILABLE_TOOLS[name](**validated.model_dump())