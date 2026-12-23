# AI Incident Manager
[![CI](https://github.com/Gan10/ai-incident-manager/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Gan10/ai-incident-manager/actions/workflows/ci.yml)

An AI-powered investigation copilot that helps IT support analysts understand incidents, retrieve relevant historical context, and review proposed ticket updates before applying them.

The application combines LLM-powered analysis, historical incident retrieval, agentic workflows, human approval, and an HTTP API.

## Business Problem

IT support analysts spend a significant amount of time understanding incoming tickets, investigating recurring issues, retrieving knowledge from previous incidents, and identifying the appropriate teams to involve.

Fragmented knowledge, repetitive investigations, and unclear application ownership can lead to duplicated work, delayed incident resolution, and inconsistent support quality.

AI Incident Manager aims to reduce investigation time and improve decision-making through structured analysis, historical incident retrieval, and intelligent workflow automation, while maintaining human oversight.

## Current Features

- Structured IT ticket representation with Pydantic.
- LLM-powered incident classification and analysis.
- Identification of observed facts, potential causes, and missing information.
- Provisional priority and typology recommendations.
- Deterministic business rules for detecting classification inconsistencies.
- Read-only tools for application ownership, deployment history, and dependencies.
- Agentic investigation with LangGraph orchestration.
- Validated tool arguments and structured outputs.
- OpenAI and OpenRouter integration.
- Bounded investigation loops and execution logging.
- Local semantic search of historical incidents.
- Comparative evaluation of lexical, semantic, and hybrid retrieval methods.
- Metadata-filtered historical incident retrieval.
- RAG-augmented incident investigation with historical references.
- Comparative evaluation of agent workflows with and without RAG.
- Structured ticket change proposals with deterministic ownership checks.
- Human approval or rejection using LangGraph interrupts and checkpoints.
- Validated repository updates with stale-proposal detection.
- HTTP API exposing investigation and approval workflows.
- Interactive API documentation with Swagger UI.
- Duplicate approval protection and LLM provider error handling.
- Automated unit, regression, and API integration testing.

## Architecture

The project provides three implementations of IT incident analysis, a separate approval workflow for controlled ticket updates, and an HTTP API exposing the investigation and approval capabilities.

| Component | Implementation | Capabilities |
|---|---|---|
| V1 | Structured classification | Direct LLM analysis with Pydantic validation |
| V2 | Manual agent loop | Tool calling, evidence collection, and bounded iterations |
| V3 | LangGraph | Shared state, conditional routing, and graph-based orchestration |
| Approval workflow | LangGraph with checkpointing | Reviewable proposals, human approval, and controlled repository writes |
| HTTP API | FastAPI | External access to investigations, proposals, and approval decisions |

The implementations reuse domain models, prompt templates, and business logic where applicable, providing a foundation for comparative evaluations.

### System Overview

```mermaid
flowchart TD
    A[External Client / Swagger UI] --> B[FastAPI]
    B --> C[Pydantic Ticket Validation]
    C --> D[LangGraph Investigation Agent]

    D --> E[Read-only Investigation Tools]
    D --> F[Historical Incident Retriever]
    F --> G[Local Embeddings]
    D --> H[LLM Provider]

    E --> D
    G --> F
    F --> D
    H --> D

    D --> I[Validated Investigation Result]
    I --> J[Build Change Proposal]
    J --> K{Changes required?}

    K -->|No| L[No changes]
    K -->|Yes| M[Pending Human Approval]

    A -->|Approval decision| N[Approval Endpoint]
    N --> O[Resume Approval Workflow]
    M --> O

    O --> P{Decision}
    P -->|Reject| Q[Rejected]
    P -->|Approve| R[Validate Current Ticket]
    R -->|Conflict| S[Conflict]
    R -->|Valid| T[Update Local Ticket Repository]
```

### LangGraph Investigation Workflow

```mermaid
flowchart TD
    START([Start]) --> R{Retriever configured?}
    R -->|Yes| H[Retrieve history]
    R -->|No| A[Investigate]
    H --> A
    A --> B{Routing}
    B -->|Tool calls requested| C[Execute tools]
    C --> A
    B -->|Mandatory tool usage not satisfied| A
    B -->|Investigation complete| D[Synthesize]
    D --> END([Validated TicketAnalysis])
```

The agent investigates incidents by retrieving contextual information through registered tools before generating a structured analysis.

Investigation and synthesis are separated to handle model-specific limitations observed when combining tool calling and structured output constraints.

A maximum number of investigation turns limits uncontrolled API consumption.

An application missing from the catalog is a valid tool result: the analysis continues with that information. Unknown tools, invalid arguments, and lookups targeting another application than the ticket's are rejected and do not satisfy the mandatory tool usage requirement.

`analyze()` returns the `TicketAnalysis` alone. `run()` returns an `InvestigationResult`, which adds the collected evidence, retrieved historical incidents, and the priority and typology mismatches detected by deterministic rules.

### Investigation Tools

| Tool | Purpose |
|---|---|
| `get_application_info` | Retrieve application ownership, technical team, and business criticality |
| `get_recent_deployments` | Retrieve deployment versions, environments, and dates |
| `get_application_dependencies` | Identify application dependencies |

All tools are read-only and currently use synthetic application data.

Tool arguments are validated with Pydantic before execution.

### Historical Incident Retrieval

The retrieval module searches previously resolved incidents using locally generated embeddings.

```mermaid
flowchart TD
    A[Historical Incidents] --> B[Embedding Model]
    B --> C[In-memory Document Vectors]
    D[Incoming Query] --> E[Query Embedding]
    C --> F[Metadata Filtering and Cosine Similarity]
    E --> F
    F --> G[Top-K Historical Incidents]
    G --> H[Previous Resolutions]
```

The retrieval implementation uses:

- Sentence Transformers with `all-MiniLM-L6-v2`.
- 384-dimensional normalized embeddings.
- NumPy-based vector similarity and ranking.
- In-memory document vectors computed during initialization.
- Application and environment metadata filtering.
- Top-K retrieval with similarity scores and historical resolutions.

Embeddings are generated from incident summaries and descriptions. Previous resolutions are returned as contextual information after retrieval.

The LangGraph agent accepts an optional retriever. When one is provided, historical incidents matching the ticket's application and, when specified, environment are added to the investigation and synthesis prompts.

Historical resolutions are treated as investigation context rather than confirmed root causes of new incidents.

### Human-in-the-loop Approval Workflow

The investigation agent remains read-only. A separate approval workflow consumes the original ticket and its validated analysis, constructs a proposal, and pauses for human review when changes are required.

```mermaid
flowchart TD
    A[Original ticket and TicketAnalysis] --> B[Build proposal]
    B --> C{Changes required?}
    C -->|No| N([No changes])
    C -->|Yes| D[Human approval - interrupt]
    D -->|Reject| R([Rejected])
    D -->|Approve| E{Original snapshot still matches?}
    E -->|No| F([Conflict])
    E -->|Yes| G[Validate proposed updates]
    G --> H[Save to ticket repository]
    H --> I([Applied])
```

- `proposals.py` constructs explicit changes containing the field, old value, new value, and justification. Only priority, incident typology, and assignee are eligible. Reassignment recommendations must agree with the application ownership catalog.
- `approval.py` uses LangGraph checkpoints and interrupts to pause and resume the workflow. The stored proposal is reviewed as a whole; the resume value is a boolean decision, not a replacement proposal.
- `repository.py` provides in-memory ticket storage. The apply node requires approval, checks the original snapshot, and validates the updated ticket before saving it.

Domain types are explicitly registered with the checkpoint serializer.

An outdated proposal is refused if the stored ticket has changed during review.

The investigation agent cannot independently modify tickets. Ticket changes are constructed and applied by deterministic application logic.

### HTTP API

FastAPI exposes the investigation and approval workflows to external applications.

The application lifespan initializes the embedding model, historical incident retriever, asynchronous LLM client, investigation agent, ticket repository, and approval workflow.

The embedding model and historical document vectors are initialized once per application startup and reused across investigations.

Each investigation receives a unique identifier, which is also used as the LangGraph checkpoint thread identifier for the approval workflow.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health check |
| POST | `/investigations` | Run an incident investigation and prepare a change proposal |
| GET | `/investigations/{investigation_id}` | Retrieve investigation status, analysis, evidence, and proposal |
| POST | `/investigations/{investigation_id}/decision` | Approve or reject proposed ticket changes |

The API returns structured investigation results containing:

- Investigation and ticket identifiers.
- Validated ticket analysis.
- Evidence collected through investigation tools.
- Retrieved historical incidents.
- Detected priority and typology mismatches.
- Proposed ticket changes and their justifications.
- Current approval status.
- Updated ticket, when applicable.

#### Investigation Statuses

| Status | Meaning |
|---|---|
| `pending` | Waiting for human approval |
| `no_changes` | No ticket modifications are proposed |
| `applied` | Approved changes have been applied |
| `rejected` | Proposed changes have been rejected |
| `conflict` | The ticket changed before the proposal could be applied |

Approval decisions resume the existing workflow without requiring additional LLM calls.

Repeated decisions on completed investigations are rejected. An asynchronous lock serializes repository and approval operations performed through the current API process.

This mechanism is not a distributed concurrency guarantee or a substitute for transactional database operations.

#### Error Handling

| HTTP Status | Scenario |
|---|---|
| 200 | Successful consultation or approval decision |
| 201 | Investigation successfully created |
| 404 | Investigation not found |
| 409 | Duplicate decision or ticket modification conflict |
| 422 | Invalid HTTP request or ticket data |
| 502 | LLM provider failure or invalid investigation data |
| 503 | LLM provider rate limit reached |
| 504 | LLM provider timeout |

The LLM client uses a 30-second request timeout and disables automatic SDK retries.

The timeout applies to individual provider requests rather than the complete multi-step investigation.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenAI SDK | Synchronous and asynchronous LLM communication |
| OpenRouter | Multi-provider LLM access |
| LangGraph | Agentic workflow orchestration, checkpointing, and human approval |
| Pydantic | Data validation and structured outputs |
| FastAPI | HTTP API and interactive OpenAPI documentation |
| Uvicorn | ASGI application server |
| HTTPX | HTTP API integration testing |
| Hugging Face | Pretrained model distribution |
| Sentence Transformers | Local text embeddings |
| NumPy | Vector similarity and ranking |
| Rank-BM25 | Experimental lexical retrieval baseline |
| Pytest | Automated testing |
| unittest.mock | Dependency simulation |
| Ruff | Static code analysis and linting |
| uv | Dependency and environment management |
| Jupyter | Experimentation and prototyping |
| Docker | Application containerization and reproducible deployment |
| GitHub Actions | Continuous integration and automated validation |

## Project Structure

```text
ai-incident-manager/
├── .github/
│   └── workflows/
│       └── ci.yml
├── data/
│   └── historical_incidents.json
├── notebooks/
│   ├── 01_incident_classification.ipynb
│   ├── 02_structured_outputs.ipynb
│   ├── 03_tool_calling.ipynb
│   ├── 04_langgraph_orchestration.ipynb
│   ├── 05_semantic_search.ipynb
│   ├── 06_rag_investigation.ipynb
│   └── 07_human_in_the_loop.ipynb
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
│       ├── graph.py
│       ├── retrieval.py
│       ├── proposals.py
│       ├── repository.py
│       ├── approval.py
│       ├── api_schemas.py
│       └── api.py
├── tests/
│   ├── conftest.py
│   ├── test_rules.py
│   ├── test_classifier.py
│   ├── test_llm_client.py
│   ├── test_agent.py
│   ├── test_retrieval.py
│   ├── test_approval.py
│   └── test_api.py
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
- An internet connection for dependency installation and the initial model download.
- An OpenAI or OpenRouter API key for live notebook experiments.
- An OpenAI API key for the current HTTP API configuration.

API credentials are not required for local semantic search or automated testing.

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

### Running the HTTP API

Start the application:

```bash
uv run uvicorn incident_manager.api:app --reload
```

The local API is available at:

- API server: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI specification: http://127.0.0.1:8000/openapi.json
- Health endpoint: http://127.0.0.1:8000/health

The current API configuration uses OpenAI with `gpt-5.4-mini` for live investigation and a locally executed Sentence Transformers model for historical incident retrieval.

The initial startup may take longer if the embedding model needs to be downloaded.

## Running with Docker

Build the application image:

```bash
docker build -t ai-incident-manager:0.1.0 .
```

Start the container using local API credentials:

```bash
docker run --rm --name ai-incident-manager -p 127.0.0.1:8001:8000 --env-file .env ai-incident-manager:0.1.0
```

Swagger UI: http://127.0.0.1:8001/docs

The Docker image uses:

- Python 3.12 and uv with locked dependencies.
- CPU-only PyTorch on Linux.
- A pre-downloaded local embedding model.
- A non-root runtime user.
- Runtime environment variables for API credentials.

Development dependencies, notebooks, and secrets are excluded from the image.

### Continuous Integration

GitHub Actions runs automated validation on pushes and pull requests targeting
the main branch.

The CI workflow includes:

- Dependency installation from the lockfile.
- Ruff linting.
- Pytest execution.
- Docker image construction.
- Container startup and API health verification.

No live LLM requests or API credentials are required by the CI workflow.

The current workflow validates the application but does not automatically
deploy it to production.

### Example Investigation

Submit the following synthetic ticket using `POST /investigations` in Swagger UI:

```json
{
    "ticket_id": "INC-001",
    "project": "Demo Project",
    "ticket_type": "Incident",
    "typology": "Application unavailable",
    "application": "Demo API",
    "assignee": "Application Support",
    "summary": "HTTP 503 after deployment",
    "description": "Multiple users cannot access the application.",
    "environment": "Pre-production",
    "priority": "Medium"
}
```

The API runs the investigation, retrieves relevant historical incidents, executes investigation tools as needed, and returns a structured result with a change proposal.

If changes are proposed, the investigation enters the `pending` state.

Retrieve the investigation using:

```text
GET /investigations/{investigation_id}
```

To approve the proposal, send the following request to `POST /investigations/{investigation_id}/decision`:

```json
{
    "approved": true
}
```

To reject the proposal instead:

```json
{
    "approved": false
}
```

Approval applies validated changes to the local ticket repository. Rejection leaves the ticket unchanged.

The exact recommendations depend on the LLM response and available evidence.

Creating investigations may incur LLM API charges. Consulting existing investigations and submitting approval decisions do not require additional LLM calls.

### Running the Notebooks

Open the notebooks using the project's Python environment.

| Notebook | Purpose |
|---|---|
| `01_incident_classification.ipynb` | Initial LLM experiments and provider comparison |
| `02_structured_outputs.ipynb` | Structured data models and output validation |
| `03_tool_calling.ipynb` | Asynchronous programming and manual agent investigation |
| `04_langgraph_orchestration.ipynb` | Graph-based incident investigation |
| `05_semantic_search.ipynb` | Local embeddings, historical incident retrieval, and retrieval evaluation |
| `06_rag_investigation.ipynb` | Metadata filtering and investigation with and without RAG |
| `07_human_in_the_loop.ipynb` | Live incident investigation followed by approval, rejection, and conflict scenarios |

The notebooks contain examples using synthetic tickets. Running live LLM cells may incur API charges depending on the selected provider and model.

The semantic search notebook uses a locally executed embedding model and does not require a paid inference API. The approval scenarios reuse the already generated analysis and do not require additional LLM calls.

## Testing

Run the automated test suite:

```bash
uv run pytest -q
```

Run the API integration tests independently:

```bash
uv run pytest tests/test_api.py -v
```

Check code quality:

```bash
uv run ruff check src tests
```

The test suite covers:

- Deterministic business rules.
- Structured LLM responses and validation.
- Dependency isolation.
- Agent execution safeguards.
- Retrieval ranking.
- Embedding reuse and invalid retrieval inputs.
- Human approval, rejection, stale-proposal detection, and the no-change path.
- HTTP API health and investigation creation.
- Approval and rejection through the API.
- Preservation of the original ticket after rejection.
- Duplicate approval protection.
- LLM provider timeout handling.

The manual and LangGraph agents share parameterized regression scenarios to verify consistent behavior across implementations.

API integration tests use FastAPI's `TestClient` with a simulated investigation agent. The approval workflow and local repository remain real, allowing controlled ticket updates to be tested through HTTP requests without launching an external server.

A dedicated test lifespan avoids initializing the production LLM client and embedding model.

Automated tests do not require live LLM calls or pretrained model inference.

## Experimental Results

### Automated Validation

The project includes automated unit, regression, and API integration tests.

The test suite can be executed locally without API credentials or inference charges.

Functional correctness in these tests does not establish the accuracy or reliability of generated LLM analyses.

### Historical Incident Retrieval

Four retrieval methods were evaluated on eight synthetic historical incidents and five manually annotated queries.

| Retrieval Method | Mean Recall@3 |
|---|---:|
| Jaccard | 70% |
| BM25 | 70% |
| Semantic (all-MiniLM-L6-v2) | **90%** |
| Hybrid (Reciprocal Rank Fusion) | 70% |

Semantic retrieval performed better on the application performance scenario, where the lexical methods failed to retrieve the relevant incident within the top three results.

Hybrid retrieval did not improve the observed results. Semantic retrieval was therefore retained for the current implementation because it achieved higher recall with a simpler architecture.

These results are preliminary. A larger, independently annotated dataset is required before drawing general conclusions about retrieval performance.

### LangGraph End-to-End Investigation

A synthetic application availability incident was used to verify tool execution, evidence collection, and structured response generation.

| Metric | Result |
|---|---|
| Provider | OpenAI |
| Model | gpt-4o-mini-2024-07-18 |
| LLM calls | 3 |
| Executed tools | 2 |
| Execution time | 12.48 seconds |
| Structured output validation | Passed |

The agent retrieved application ownership and deployment information, identified the relevant technical team, and generated investigation recommendations grounded in the collected evidence.

An earlier live LangGraph experiment with OpenRouter was blocked by the free-tier daily rate limit. Later experiments used available providers and models as recorded in the notebooks.

These results demonstrate functional integration on a single synthetic incident and do not establish overall model reliability.

### RAG-Augmented Investigation

A synthetic incident was evaluated with and without historical incident retrieval using `gpt-5.4-mini-2026-03-17`.

| Metric | Without RAG | With RAG |
|---|---:|---:|
| Total tokens | 5,042 | 4,399 |
| Execution time | 13.57 s | 9.57 s |
| LLM calls | 5 | 3 |
| Executed tools | 3 | 3 |
| Retrieved historical incidents | 0 | 3 |

The RAG-enabled agent provided historical references and requested all three investigation tools in a single LLM response.

The experiment covers one synthetic incident and one execution per configuration. The observed performance differences may be influenced by model variability and tool-calling behavior.

These observations do not demonstrate that RAG consistently reduces token consumption or execution time.

### Human-in-the-loop Ticket Management

A live investigation of a synthetic HTTP 503 incident produced three proposed changes, which were then reviewed through the approval workflow.

| Field | Original value | Proposed value |
|---|---|---|
| Priority | Medium | High |
| Typology | Low performance | Application unavailable |
| Assignee | Payment Support | Application Support |

The priority recommendation was provisional; application criticality alone does not establish incident severity. The ownership recommendation agreed with the application catalog.

The notebook reuses the same investigation result for the following scenarios:

| Scenario | Observed outcome |
|---|---|
| Awaiting approval | Pending; original ticket unchanged |
| Approval | Applied; all three proposed changes saved |
| Rejection | Rejected; ticket unchanged |
| External modification while awaiting approval | Conflict; external change preserved |

These results demonstrate the approval mechanism on one synthetic incident.

They do not establish classification accuracy or production reliability.

### HTTP API Integration

A live investigation of a synthetic HTTP 503 incident was executed through the FastAPI application using Swagger UI.

| Verification | Observed outcome |
|---|---|
| Investigation creation | HTTP 201 |
| Historical incidents retrieved | 3 |
| Priority recommendation | Medium to High |
| Initial investigation status | Pending |
| Ticket modification before approval | None |
| Human approval through the API | Applied |
| Updated ticket priority | High |
| Repeated approval request | HTTP 409 |
| Investigation consultation after approval | Applied |

This experiment demonstrates the integration of LLM investigation, historical retrieval, human approval, and controlled repository updates through an HTTP API.

Automated API integration tests complement this live experiment by verifying application behavior with controlled LLM responses.

## Data Privacy

This project uses synthetic IT support tickets, historical incidents, and application data.

No confidential enterprise data, customer information, or internal production credentials are included.

Historical incident embeddings are generated locally. Live LLM experiments send synthetic ticket information and relevant investigation context to the configured external provider.

API keys are loaded from local environment variables and must not be committed.

The investigation tools are read-only. The investigation agent provides recommendations, and the separate approval workflow can update synthetic tickets in memory only after human approval.

No real tickets are modified and no corrective infrastructure actions are executed.

Historical resolutions must be treated as investigation context rather than confirmed root causes for new incidents.

## Current Limitations

- Experimental evaluations use a small synthetic dataset.
- Classification accuracy and investigation quality have not been established on a representative incident dataset.
- Priority recommendations remain provisional when no explicit business policy is available.
- Application catalog lookups currently depend on matching application names.
- Historical document vectors are stored in memory.
- Investigations, tickets, and approval checkpoints are stored in memory and lost when the application restarts.
- Human approval applies to the complete proposal rather than individual changes.
- Reviewer identity is not authenticated.
- Approval decisions are not durably audited.
- Authentication and authorization are not implemented.
- API concurrency protection is limited to the current application process.
- The API does not enforce a global token or monetary budget.
- No live Jira, Calitrack, or production infrastructure integration is implemented.

The application is intended for local experimentation and functional demonstration. It is not currently designed for production deployment.

## License

MIT