# AI Incident Manager

[![CI](https://github.com/Gan10/ai-incident-manager/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Gan10/ai-incident-manager/actions/workflows/ci.yml)

An agentic AI copilot for IT support teams that investigates incidents,
retrieves historical knowledge, applies business policies, and proposes
ticket modifications subject to human approval.

Built with Python, LangGraph, FastAPI, and OpenAI, the application combines
agentic orchestration, retrieval-augmented generation, structured outputs,
and evaluation-driven model selection.

## Key Results

Evaluated against 28 annotated synthetic support tickets, with GPT-6 Luna
selected for the final demonstrator.

| Metric | Result |
|---|---:|
| Valid structured analyses | 100% |
| Ticket type accuracy | 100% |
| Incident typology accuracy | 100% |
| Priority accuracy | 90.5% |
| Application owner accuracy | 100% |
| Reassignment accuracy | 100% |
| Priority macro-F1 | 0.905 |
| Mean investigation latency | 8.79 s |
| Estimated LLM cost per investigation | $0.00054 |
| Automated tests | 63 passed |

The results come from a small synthetic benchmark following business
policy integration. They demonstrate functional capabilities and observed
performance on the evaluated cases, not production-level reliability.

## Business Problem

IT support analysts spend significant time understanding incoming tickets,
investigating recurring issues, retrieving historical knowledge, and
identifying the appropriate teams to involve.

Incorrect ticket classification, fragmented knowledge, and repetitive
investigations can delay incident resolution and increase operational costs.

AI Incident Manager assists analysts throughout this process while
maintaining human control over ticket modifications.

## Features

- Agentic incident investigation with tool calling and LangGraph.
- Structured classification and Pydantic output validation.
- Semantic retrieval of historical incidents with metadata filtering.
- Configurable business policies for classification, priority, and ownership.
- Evidence-grounded investigation and historical references.
- Identification of missing information and ticket inconsistencies.
- Deterministic ticket change proposals.
- Human approval, rejection, and stale-proposal detection.
- REST API with interactive Swagger documentation.
- Annotated evaluation dataset and multi-model benchmarking.
- Token consumption, latency, and cost measurement.
- Automated testing, Docker containerization, and continuous integration.

## Architecture

The project implements three approaches to incident analysis and a
separate approval workflow.

| Component | Implementation |
|---|---|
| V1 | Direct structured LLM classification |
| V2 | Manual agent loop with tool calling |
| V3 | LangGraph investigation with RAG and conditional routing |
| Approval | LangGraph interruptions and checkpointing |
| API | FastAPI |
| Evaluation | Deterministic metrics and automated benchmark runner |

The final application uses the LangGraph implementation.

### System Overview

```mermaid
flowchart TD
    A[External Client / Swagger UI] --> B[FastAPI]
    B --> C[Pydantic Ticket Validation]
    C --> D[LangGraph Investigation Agent]

    P[Business Policy] --> D
    D <--> E[Read-only Investigation Tools]
    D <--> F[Historical Incident Retriever]
    F <--> G[Local Embeddings]
    D <--> H[LLM Provider]

    D --> I[Validated Investigation Result]
    I --> J[Build Change Proposal]
    J --> K{Changes required?}

    K -->|No| L[No changes]
    K -->|Yes| M[Pending Human Approval]

    A -->|Approval decision| N[Approval Endpoint]
    N --> O[Resume Approval Workflow]
    M --> O

    O --> Q{Decision}
    Q -->|Reject| R[Rejected]
    Q -->|Approve| S[Validate Current Ticket]
    S -->|Conflict| T[Conflict]
    S -->|Valid| U[Update Local Ticket Repository]
```

### LangGraph Investigation Workflow

```mermaid
flowchart TD
    START([Start]) --> R{Retriever configured?}
    R -->|Yes| H[Retrieve History]
    R -->|No| A[Investigate]
    H --> A

    P[Business Policy] --> A
    P --> D[Synthesize]

    A --> B{Routing}
    B -->|Tool calls requested| C[Execute Tools]
    C --> A
    B -->|Mandatory tool usage not satisfied| A
    B -->|Investigation complete| D
    D --> END([Validated TicketAnalysis])
```

The agent retrieves contextual information before generating a
structured analysis.

Investigation and synthesis are separated to handle model-specific
limitations when combining tool calling and structured outputs.

Investigation loops are bounded by a configurable maximum number
of turns.

Invalid arguments, unknown tools, and lookups targeting a different
application from the ticket are rejected.

An application missing from the catalog is treated as a valid
investigation result rather than an execution failure.

The agent exposes two methods:

- `analyze()` returns a validated `TicketAnalysis`.
- `run()` returns an `InvestigationResult` containing the analysis,
  evidence, historical incidents, and detected inconsistencies.

### Investigation Tools

| Tool | Purpose |
|---|---|
| `get_application_info` | Retrieve application ownership, technical team, and criticality |
| `get_recent_deployments` | Retrieve deployment history |
| `get_application_dependencies` | Identify application dependencies |

All tools are read-only and use synthetic application data.

Arguments are validated with Pydantic before execution.

### Historical Incident Retrieval

```mermaid
flowchart TD
    A[Historical Incidents] --> B[Embedding Model]
    B --> C[In-memory Document Vectors]

    D[Incoming Ticket Summary and Description] --> E[Query Embedding]

    C --> F[Metadata Filtering and Cosine Similarity]
    E --> F

    F --> G[Top-K Historical Incidents]
    G --> H[Historical Context and Previous Resolutions]
```

The retrieval system uses:

- Sentence Transformers with `all-MiniLM-L6-v2`.
- 384-dimensional normalized embeddings.
- NumPy-based cosine similarity and ranking.
- Application and environment metadata filtering.
- In-memory document vectors initialized once per application startup.

Historical incidents are included in both investigation and
synthesis prompts.

Previous resolutions are treated as investigation leads, not
confirmed root causes of new incidents.

### Business Policy

The agent accepts a configurable business policy defining:

- Incident and service request classification.
- Impact-based priority recommendations.
- Application ownership and reassignment rules.
- Abstention when there is insufficient information.

The policy is injected during both investigation and final synthesis.

Application criticality alone does not determine incident priority.

Service requests are recognized during classification but do not
have a dedicated fulfillment workflow.

The agent's core architecture remains independent of the business
domain, although the current demonstration uses a synthetic
application catalog and payment-related scenarios.

### Human-in-the-loop Approval

```mermaid
flowchart TD
    A[Original Ticket and TicketAnalysis] --> B[Build Proposal]
    B --> C{Changes required?}

    C -->|No| N([No Changes])
    C -->|Yes| D[Human Approval - Interrupt]

    D -->|Reject| R([Rejected])
    D -->|Approve| E{Original snapshot still matches?}

    E -->|No| F([Conflict])
    E -->|Yes| G[Validate Proposed Updates]

    G --> H[Save to Ticket Repository]
    H --> I([Applied])
```

The investigation agent does not directly modify tickets.

A deterministic proposal builder converts recommendations into
candidate changes to:

- Priority.
- Incident typology.
- Assigned support team.

Reassignment recommendations must agree with the application
ownership catalog.

The approval workflow uses LangGraph interruptions and checkpoints
to pause and resume execution.

Approved changes are validated against the current ticket snapshot
before being applied to the repository.

Rejected and outdated proposals do not overwrite the stored ticket.

## HTTP API

FastAPI exposes investigation and approval capabilities.

The application lifespan initializes the embedding model, retriever,
business policy, asynchronous LLM client, investigation agent,
repository, and approval workflow.

The final API configuration uses GPT-6 Luna with
`reasoning_effort="none"`.

### Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health check |
| POST | `/investigations` | Investigate a ticket and prepare a proposal |
| GET | `/investigations/{investigation_id}` | Retrieve investigation details |
| POST | `/investigations/{investigation_id}/decision` | Approve or reject a proposal |

### Investigation Statuses

| Status | Meaning |
|---|---|
| `pending` | Waiting for human approval |
| `no_changes` | No changes proposed |
| `applied` | Approved changes applied |
| `rejected` | Proposal rejected |
| `conflict` | Ticket changed before approval |

Approval decisions resume the existing workflow without requiring
additional LLM calls.

Repeated decisions on completed investigations are rejected.

### Error Handling

| HTTP Status | Scenario |
|---|---|
| 201 | Investigation successfully created |
| 404 | Investigation not found |
| 409 | Duplicate decision or ticket modification conflict |
| 422 | Invalid request or ticket data |
| 502 | Provider failure or invalid investigation data |
| 503 | Provider rate limit reached |
| 504 | Provider timeout |

The LLM client uses a 30-second timeout per request and disables
automatic SDK retries.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| OpenAI SDK | LLM communication |
| OpenRouter | Multi-provider experimentation |
| LangGraph | Agentic orchestration and approval workflows |
| Pydantic | Data validation and structured outputs |
| Sentence Transformers | Local text embeddings |
| NumPy | Vector similarity |
| Rank-BM25 | Experimental lexical retrieval |
| FastAPI / Uvicorn | HTTP API |
| Pytest / HTTPX | Automated and API integration testing |
| Ruff | Static code analysis |
| uv | Dependency management |
| Jupyter | Experimentation and evaluation |
| Docker | Containerization |
| GitHub Actions | Continuous integration |

## Project Structure

```text
ai-incident-manager/
├── .github/
│   └── workflows/
│       └── ci.yml
├── data/
│   └── historical_incidents.json
├── evaluation/
│   ├── cases.json
│   ├── policy.md
│   └── results/
├── notebooks/
│   ├── 01_incident_classification.ipynb
│   ├── 02_structured_outputs.ipynb
│   ├── 03_tool_calling.ipynb
│   ├── 04_langgraph_orchestration.ipynb
│   ├── 05_semantic_search.ipynb
│   ├── 06_rag_investigation.ipynb
│   ├── 07_human_in_the_loop.ipynb
│   └── 08_agent_evaluation.ipynb
├── src/
│   └── incident_manager/
│       ├── __init__.py
│       ├── agent.py
│       ├── api.py
│       ├── api_schemas.py
│       ├── approval.py
│       ├── benchmark.py
│       ├── classifier.py
│       ├── config.py
│       ├── evaluation.py
│       ├── graph.py
│       ├── llm_client.py
│       ├── prompts.py
│       ├── proposals.py
│       ├── repository.py
│       ├── retrieval.py
│       ├── rules.py
│       ├── schemas.py
│       ├── tools.py
│       └── usage.py
├── tests/
│   ├── conftest.py
│   ├── test_agent.py
│   ├── test_api.py
│   ├── test_approval.py
│   ├── test_benchmark.py
│   ├── test_classifier.py
│   ├── test_evaluation.py
│   ├── test_llm_client.py
│   ├── test_retrieval.py
│   ├── test_rules.py
│   └── test_usage.py
├── .dockerignore
├── .env.example
├── .gitattributes
├── .gitignore
├── Dockerfile
├── LICENSE
├── pyproject.toml
├── uv.lock
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or later.
- uv.
- OpenAI API key with access to GPT-6 Luna.
- Docker, for containerized execution.

### Installation

```bash
git clone https://github.com/Gan10/ai-incident-manager.git
cd ai-incident-manager
uv sync --locked
```

Create a local `.env` file from `.env.example`.

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

On Linux or macOS:

```bash
cp .env.example .env
```

Configure API credentials:

```dotenv
OPENAI_API_KEY=
OPENROUTER_API_KEY=
```

OpenRouter is optional and is used in selected notebook experiments.

### Run Locally

```bash
uv run uvicorn incident_manager.api:app --host 127.0.0.1 --port 8000
```

- Swagger UI: http://127.0.0.1:8000/docs
- Health endpoint: http://127.0.0.1:8000/health

The first startup may require downloading the embedding model.

### Run with Docker

Build the image:

```bash
docker build -t ai-incident-manager:0.1.0 .
```

Start the container:

```bash
docker run --rm --name ai-incident-manager -p 127.0.0.1:8001:8000 --env-file .env ai-incident-manager:0.1.0
```

Swagger UI: http://127.0.0.1:8001/docs

The Docker image uses:

- Locked Python dependencies.
- CPU-only PyTorch.
- A pre-downloaded embedding model.
- Offline embedding model loading.
- A non-root runtime user.
- Runtime API credentials.
- The configured business policy.

Live investigations require network access to the LLM provider.

## Example Investigation

Submit the following synthetic ticket using `POST /investigations`:

```json
{
    "ticket_id": "DEMO-001",
    "project": "Demo Project",
    "ticket_type": "Incident",
    "typology": "Low performance",
    "application": "Payment API",
    "assignee": "Application Support",
    "summary": "Complete payment platform outage",
    "description": "All users are unable to access the production payment platform. Critical payment processing is completely blocked and no workaround is available.",
    "environment": "Production",
    "priority": "Medium",
    "status": "Open",
    "labels": []
}
```

The final Docker-based demonstration produced the following proposal:

| Field | Original Value | Recommended Value |
|---|---|---|
| Priority | Medium | Critical |
| Typology | Low performance | Application unavailable |
| Assignee | Application Support | Payment Support |

The agent retrieved application ownership and referenced a relevant
historical incident without presenting it as a confirmed root cause.

The proposal remains pending until explicitly approved.

To approve, use the returned investigation ID with
`POST /investigations/{investigation_id}/decision`:

```json
{
    "approved": true
}
```

The validated modifications are applied to the local repository.

A repeated approval request returns HTTP 409.

The demonstration uses synthetic tickets. No real enterprise
systems are modified.

## Testing and Continuous Integration

Run the automated tests:

```bash
uv run --locked pytest -q
```

Check code quality:

```bash
uv run --locked ruff check src tests
```

The test suite covers:

- Structured output validation and deterministic business rules.
- Tool execution and agent loop safeguards.
- Retrieval behavior.
- Human approval, rejection, and modification conflicts.
- REST API behavior and provider error handling.
- Evaluation metrics and benchmark execution.
- LLM usage tracking.

| Verification | Result |
|---|---|
| Automated tests | 63 passed |
| Ruff | Passed |
| Local Docker build | Passed |
| Container health check | Passed |
| Live end-to-end approval demonstration | Passed |

Automated tests use simulated dependencies and do not require live
LLM API calls.

GitHub Actions runs linting, tests, Docker builds, and container
health checks on pushes and pull requests targeting `main`.

The workflow does not automatically deploy the application to production.

## Experimental Results

### Historical Incident Retrieval

Four retrieval methods were evaluated on eight historical incidents
and five annotated synthetic queries.

| Retrieval Method | Mean Recall@3 |
|---|---:|
| Jaccard | 70% |
| BM25 | 70% |
| Semantic (all-MiniLM-L6-v2) | **90%** |
| Hybrid (Reciprocal Rank Fusion) | 70% |

Semantic retrieval was retained because it achieved the best
observed recall on this small dataset.

### RAG-Augmented Investigation

A synthetic incident was evaluated with and without RAG using
GPT-5.4 mini.

| Metric | Without RAG | With RAG |
|---|---:|---:|
| Total tokens | 5,042 | 4,399 |
| Execution time | 13.57 s | 9.57 s |
| LLM calls | 5 | 3 |
| Executed tools | 3 | 3 |
| Retrieved incidents | 0 | 3 |

The RAG-enabled agent referenced previous incidents and requested
all three investigation tools within a single LLM response.

This single-case experiment does not establish that RAG consistently
reduces latency or token consumption.

### Agent Evaluation Methodology

The evaluation dataset contains 30 annotated synthetic support tickets:

- 22 incidents.
- 8 service requests.
- 10 incident typologies.
- Incorrect initial classifications and priorities.
- Unknown applications and insufficient information.
- Prompt injection scenarios.

Two tickets were used for pilot experiments.

The comparative benchmark used the remaining 28 tickets,
including 21 incidents and seven service requests.

The evaluation engine measures:

- Ticket type, typology, priority, and ownership accuracy.
- Reassignment accuracy.
- Priority macro-F1.
- Structured analysis success rate.
- Execution latency.
- LLM calls and reported token consumption.

Incident-specific metrics exclude service requests based on
expected labels, not predicted classifications.

A failed analysis is counted as an evaluation failure.
Explicit abstention can count as correct when the expected
recommendation is unknown.

### Initial Model Comparison

The initial evaluation revealed weak priority and reassignment
recommendations for some models.

| Metric | GPT-4o-mini | GPT-5.4 mini | GPT-6 Luna |
|---|---:|---:|---:|
| Valid analyses | 100% | 100% | 100% |
| Ticket type accuracy | 85.7% | 96.4% | 100% |
| Typology accuracy | 42.9% | 81.0% | 85.7% |
| Priority accuracy | 19.0% | 61.9% | 81.0% |
| Owner accuracy | 85.7% | 90.5% | 95.2% |
| Reassignment accuracy | 14.3% | 85.7% | 95.2% |
| Priority macro-F1 | 0.083 | 0.523 | 0.769 |

Failure analysis identified incomplete business rules and a
prompt-construction defect preventing the configured policy from
reaching the LLM.

The business policy was completed and its injection corrected.

### Evaluation After Business Policy Integration

| Metric | GPT-4o-mini | GPT-5.4 mini | GPT-6 Luna |
|---|---:|---:|---:|
| Valid analyses | 100% | 100% | 100% |
| Ticket type accuracy | 89.3% | 100% | **100%** |
| Typology accuracy | 61.9% | 90.5% | **100%** |
| Priority accuracy | 66.7% | 81.0% | **90.5%** |
| Owner accuracy | 95.2% | 100% | **100%** |
| Reassignment accuracy | 76.2% | 95.2% | **100%** |
| Priority macro-F1 | 0.605 | 0.867 | **0.905** |

All three models completed all 28 investigations.

GPT-6 Luna achieved the highest observed business accuracy
and was selected for the final application.

### Latency and Cost Comparison

Results from the policy-enabled evaluation round:

| Metric | GPT-4o-mini | GPT-5.4 mini | GPT-6 Luna |
|---|---:|---:|---:|
| LLM SDK calls | 79 | 84 | 90 |
| Input tokens | 127,753 | 134,768 | 145,577 |
| Output tokens | 21,582 | 27,441 | 23,065 |
| Total tokens | 149,335 | 162,209 | 168,642 |
| Cached input tokens | 67,456 | 6,400 | 123,073 |
| Mean latency per ticket | 11.22 s | **7.55 s** | 8.79 s |
| Estimated LLM cost | $0.0271 | $0.2202 | **$0.0150** |

GPT-6 Luna achieved a 93.2% lower estimated LLM token cost than
GPT-5.4 mini on this experimental workload, while obtaining
higher observed business accuracy.

Estimates use reported token consumption, cached-input discounts,
and standard published model pricing.

Pricing references:

- [GPT-4o mini](https://developers.openai.com/api/docs/models/gpt-4o-mini)
- [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
- [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna)

These estimates exclude infrastructure costs, additional cache-write
charges where applicable, and other operational expenses.

### Key Findings

- Structured output validity does not guarantee business accuracy.
- Model selection materially affects investigation recommendations.
- Business-policy integration improved observed performance
  across all three models.
- Prompt-construction defects can significantly reduce agent quality.
- Token consumption alone is insufficient to evaluate monetary cost.
- Human oversight remains important despite high benchmark scores.

### Evaluation Limitations

The experiments use a small synthetic dataset and one execution
per model in each experimental round.

The second round reused the evaluated cases after failure analysis.
It is a diagnostic comparison rather than an independent
validation of generalization.

Observed improvements cannot be attributed exclusively to
business-policy integration because LLM variability may also
influence results.

Latency and cost depend on model settings, caching, provider
load, and ticket complexity.

GPT-6 Luna uses `reasoning_effort="none"` for compatibility
with tool calling through Chat Completions.

## Data Privacy

All tickets, historical incidents, and application metadata are synthetic.

No confidential enterprise data, customer information, or internal
production credentials are included.

Historical incident embeddings are generated locally.

Live investigations send synthetic ticket information and relevant
context to the configured external LLM provider.

API credentials are loaded through local environment variables
and excluded from version control and container images.

The system does not execute financial operations or autonomously
modify production infrastructure.

## Current Limitations

This application is a functional engineering demonstrator rather
than a production-ready ITSM platform.

- Evaluation results are not validated on representative enterprise data.
- Tickets, investigations, and approval checkpoints are stored in memory.
- Application state is lost when the service restarts.
- Application catalog lookups depend on matching application names.
- Approval applies to the complete proposal.
- Reviewer identity is not authenticated.
- Approval decisions are not durably audited.
- Authentication and authorization are not implemented.
- Concurrency protection is limited to the current API process.
- Global token and monetary budgets are not enforced.
- Jira, Calitrack, and production infrastructure integrations
  are not implemented.

## License

MIT