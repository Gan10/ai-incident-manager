# AI Incident Manager

An AI-powered investigation copilot designed to assist IT support analysts in understanding, investigating, and resolving IT incidents.

## Business Problem

IT support analysts spend a significant amount of time understanding incoming tickets, investigating recurring issues, retrieving knowledge from previous incidents, and identifying the appropriate teams to involve.

Fragmented knowledge, repetitive investigations, and unclear application ownership can lead to duplicated work, delayed incident resolution, and inconsistent support quality.

AI Incident Manager aims to reduce investigation time and improve decision-making through structured analysis, historical incident knowledge, semantic search, and intelligent workflow automation, while maintaining human oversight.

## Current Features

- Structured IT ticket representation with Pydantic.
- LLM-powered incident analysis.
- Identification of observed facts and potential causes.
- Detection of missing information and inconsistencies.
- Investigation step recommendations.
- Provisional priority and typology recommendations.
- Deterministic business rules.
- OpenAI and OpenRouter integration.
- Structured output validation.
- Modular architecture and dependency injection.
- Automated unit testing with Pytest and Mocking.

## Architecture

```text
Incoming Ticket
      |
      v
Incident Classifier
      |
      +--- Prompt Engineering
      |
      v
LLM Client
      |
      +--- OpenAI
      +--- OpenRouter
      |
      v
Pydantic Validation
      |
      v
Structured Ticket Analysis
```


## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenAI SDK | LLM communication |
| OpenRouter | Multi-provider LLM access |
| Pydantic | Data validation and structured outputs |
| Pytest | Automated testing |
| unittest.mock | Dependency simulation |
| Ruff | Code quality and formatting |
| uv | Dependency and environment management |
| Jupyter | Experimentation and prototyping |

### Agentic Investigation

The incident agent retrieves application ownership, deployment history,
and dependencies through read-only tools before producing a structured analysis.

The investigation and synthesis phases are separated to handle model-specific
tool-calling limitations.

Tool arguments are validated with Pydantic, and the agent uses bounded
execution loops.

## Project Structure

```text
ai-incident-manager/
├── data/
├── notebooks/
│   ├── 01_incident_classification.ipynb
│   └── 02_structured_outputs.ipynb
├── src/
│   └── incident_manager/
│       ├── __init__.py
│       ├── schemas.py
│       ├── config.py
│       ├── prompts.py
│       ├── rules.py
│       ├── llm_client.py
│       └── classifier.py
├── tests/
│   ├── conftest.py
│   ├── test_rules.py
│   ├── test_classifier.py
│   └── test_llm_client.py
├── .env.example
├── pyproject.toml
├── uv.lock
└── README.md
```

## Getting Started

Clone the repository:

```bash
git clone https://github.com/Gan10/ai-incident-manager.git
cd ai-incident-manager
```

Install dependencies:

```bash
uv sync
```

Create a local `.env` file using `.env.example` and configure the required API credentials.

## Testing

Run automated tests:

```bash
uv run pytest -q
```

Check code quality:

```bash
uv run ruff check src tests
```

Check code formatting:

```bash
uv run ruff format --check src tests
```


## Evaluation Objectives

The project will investigate several measurable indicators:

- Time required to identify relevant investigation steps.
- Relevance of retrieved historical incidents.
- Accuracy of classification recommendations.
- Quality and groundedness of generated analyses.
- LLM latency and cost.
- Reliability across different LLM providers.

## Data Privacy

This project uses synthetic IT support tickets for experimentation. No confidential enterprise data, customer information, or internal production credentials are included.

## Project Status

Under active development. The current version provides a modular foundation for structured incident analysis. Agentic investigation capabilities are the next development milestone.

## License

MIT