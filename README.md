# AI Incident Manager

An AI-powered investigation copilot designed to assist IT support analysts
in understanding and investigating IT incidents.

## Business Problem

IT support analysts spend a significant amount of time understanding incoming
tickets, investigating recurring issues, retrieving knowledge from previous
incidents, and identifying the appropriate teams to involve.

Fragmented knowledge, repetitive investigations, and unclear application
ownership can lead to duplicated work, delayed incident resolution, and
inconsistent support quality.

AI Incident Manager aims to reduce investigation time and improve
decision-making through structured analysis, historical incident retrieval,
and intelligent workflow automation, while maintaining human oversight.

## Current Features

- Structured IT ticket representation with Pydantic.
- LLM-powered incident classification and analysis.
- Identification of observed facts, potential causes, and missing information.
- Provisional priority and typology recommendations.
- Detection of ticket inconsistencies through deterministic business rules.
- Read-only tools for application ownership, deployment history, and dependencies.
- Agentic investigation with LangGraph orchestration.
- Validated tool arguments and structured outputs.
- OpenAI and OpenRouter integration.
- Bounded investigation loops and execution logging.
- Automated unit and regression testing.

## Architecture

The project provides three implementations of IT incident analysis.

| Version | Implementation | Capabilities |
|---|---|---|
| V1 | Structured classification | Direct LLM analysis with Pydantic validation |
| V2 | Manual agent loop | Tool calling, evidence collection, and bounded iterations |
| V3 | LangGraph | Shared state, conditional routing, and graph-based orchestration |

The implementations reuse domain models, prompt templates, and business logic
where applicable, providing a foundation for future comparative evaluations.

### LangGraph Workflow

```mermaid
flowchart TD
    START([Start]) --> A[Investigate]
    A --> B{Routing}
    B -->|Tool calls requested| C[Execute tools]
    C --> A
    B -->|Mandatory tool usage not satisfied| A
    B -->|Investigation complete| D[Synthesize]
    D --> END([Validated TicketAnalysis])
```

The agent investigates incidents by retrieving contextual information through
registered tools before generating a structured analysis.

Investigation and synthesis are separated to handle model-specific limitations
observed when combining tool calling and structured output constraints.

A maximum number of investigation turns limits uncontrolled API consumption.

### Investigation Tools

| Tool | Purpose |
|---|---|
| `get_application_info` | Retrieve application ownership, technical team, and business criticality |
| `get_recent_deployments` | Retrieve deployment versions, environments, and dates |
| `get_application_dependencies` | Identify application dependencies |

All tools are read-only and currently use synthetic application data.
Tool arguments are validated with Pydantic before execution.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenAI SDK | Synchronous and asynchronous LLM communication |
| OpenRouter | Multi-provider LLM access |
| LangGraph | Agentic workflow orchestration |
| Pydantic | Data validation and structured outputs |
| Pytest | Automated testing |
| unittest.mock | Dependency simulation |
| Ruff | Static code analysis and linting |
| uv | Dependency and environment management |
| Jupyter | Experimentation and prototyping |

## Project Structure

```text
ai-incident-manager/
├── data/
├── notebooks/
│   ├── 01_incident_classification.ipynb
│   ├── 02_structured_outputs.ipynb
│   ├── 03_tool_calling.ipynb
│   └── 04_langgraph_orchestration.ipynb
├── src/
│   └── incident_manager/
│       ├── __init__.py
│       ├── schemas.py
│       ├── config.py
│       ├── prompts.py
│       ├── rules.py
│       ├── llm_client.py
│       ├── classifier.py
│       ├── tools.py
│       ├── agent.py
│       └── graph.py
├── tests/
│   ├── conftest.py
│   ├── test_rules.py
│   ├── test_classifier.py
│   ├── test_llm_client.py
│   └── test_agent.py
├── .env.example
├── .gitignore
├── .gitattributes
├── pyproject.toml
├── uv.lock
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or later.
- uv.
- An OpenAI or OpenRouter API key for live LLM experiments.

### Installation

Clone the repository:

```bash
git clone https://github.com/Gan10/ai-incident-manager.git
cd ai-incident-manager
```

Install dependencies:

```bash
uv sync
```

### Environment Configuration

Create a local `.env` file from `.env.example`.

On Linux or macOS:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the API key for the provider you intend to use:

```dotenv
OPENAI_API_KEY=
OPENROUTER_API_KEY=
```

API credentials must remain local and should never be committed.

### Running the Project

Open the notebooks using the project's Python environment.

| Notebook | Purpose |
|---|---|
| `01_incident_classification.ipynb` | Initial LLM experiments and provider comparison |
| `02_structured_outputs.ipynb` | Structured data models and output validation |
| `03_tool_calling.ipynb` | Asynchronous programming and manual agent investigation |
| `04_langgraph_orchestration.ipynb` | Graph-based incident investigation |

The notebooks contain examples using synthetic tickets. Running live LLM
cells may incur API charges depending on the selected provider and model.

## Testing

Run the automated test suite:

```bash
uv run pytest -q
```

Check code quality:

```bash
uv run ruff check src tests
```

The test suite covers deterministic business rules, structured LLM responses,
dependency isolation, and agent execution safeguards.

The manual and LangGraph agents share parameterized regression scenarios to
verify consistent behavior across implementations.

Automated tests do not require live LLM API calls.

## Experimental Results

### Automated Validation

| Metric | Result |
|---|---|
| Automated tests | 23 passed |
| Agent regression scenarios | 6 passed |
| Live API calls during tests | 0 |

### LangGraph End-to-End Investigation

A synthetic application availability incident was used to verify tool
execution, evidence collection, and structured response generation.

| Metric | Result |
|---|---|
| Provider | OpenAI |
| Model | gpt-4o-mini-2024-07-18 |
| LLM calls | 3 |
| Executed tools | 2 |
| Execution time | 12.48 seconds |
| Structured output validation | Passed |

The agent retrieved application ownership and deployment information,
identified the relevant technical team, and generated investigation
recommendations grounded in the collected evidence.

Live LangGraph testing with OpenRouter was blocked by the free-tier daily
rate limit.

These results demonstrate functional integration on a single synthetic
incident and do not establish overall model reliability.

## Data Privacy

This project uses synthetic IT support tickets and application data.

No confidential enterprise data, customer information, or internal
production credentials are included.

The current tools are read-only. The agent provides recommendations and
does not autonomously modify tickets or execute corrective actions.

## License

MIT