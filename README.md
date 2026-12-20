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
- Deterministic business rules for detecting classification inconsistencies.
- Read-only tools for application ownership, deployment history, and dependencies.
- Agentic investigation with LangGraph orchestration.
- Validated tool arguments and structured outputs.
- OpenAI and OpenRouter integration.
- Bounded investigation loops and execution logging.
- Local semantic search of historical incidents.
- Comparative evaluation of lexical, semantic, and hybrid retrieval methods.
- Automated unit and regression testing.
- Metadata-filtered historical incident retrieval.
- RAG-augmented incident investigation with historical references.
- Comparative evaluation of agent workflows with and without RAG.

## Architecture

The project provides three implementations of IT incident analysis.

| Version | Implementation | Capabilities |
|---|---|---|
| V1 | Structured classification | Direct LLM analysis with Pydantic validation |
| V2 | Manual agent loop | Tool calling, evidence collection, and bounded iterations |
| V3 | LangGraph | Shared state, conditional routing, and graph-based orchestration |

The implementations reuse domain models, prompt templates, and business logic
where applicable, providing a foundation for comparative evaluations.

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

### Historical Incident Retrieval

The retrieval module searches previously resolved incidents using locally
generated embeddings.

```mermaid
flowchart TD
    A[Historical Incidents] --> B[Embedding Model]
    B --> C[In-memory Document Vectors]
    D[Incoming Query] --> E[Query Embedding]
    C --> F[Cosine Similarity]
    E --> F
    F --> G[Top-K Historical Incidents]
    G --> H[Previous Resolutions]
```

The retrieval implementation uses:

- Sentence Transformers with `all-MiniLM-L6-v2`.
- 384-dimensional normalized embeddings.
- NumPy-based vector similarity and ranking.
- In-memory document vectors computed during initialization.
- Top-K retrieval with similarity scores and historical resolutions.

Embeddings are generated from incident summaries and descriptions.
Previous resolutions are returned as contextual information after retrieval.

The retrieval module currently operates independently of the incident
investigation agent.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenAI SDK | Synchronous and asynchronous LLM communication |
| OpenRouter | Multi-provider LLM access |
| LangGraph | Agentic workflow orchestration |
| Pydantic | Data validation and structured outputs |
| Hugging Face | Pretrained model distribution |
| Sentence Transformers | Local text embeddings |
| NumPy | Vector similarity and ranking |
| Rank-BM25 | Experimental lexical retrieval baseline |
| Pytest | Automated testing |
| unittest.mock | Dependency simulation |
| Ruff | Static code analysis and linting |
| uv | Dependency and environment management |
| Jupyter | Experimentation and prototyping |

## Project Structure

```text
ai-incident-manager/
├── data/
│   └── historical_incidents.json
├── notebooks/
│   ├── 01_incident_classification.ipynb
│   ├── 02_structured_outputs.ipynb
│   ├── 03_tool_calling.ipynb
│   ├── 04_langgraph_orchestration.ipynb
│   └── 05_semantic_search.ipynb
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
│       └── retrieval.py
├── tests/
│   ├── conftest.py
│   ├── test_rules.py
│   ├── test_classifier.py
│   ├── test_llm_client.py
│   ├── test_agent.py
│   └── test_retrieval.py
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
- An internet connection for dependency installation and the initial model download.
- An OpenAI or OpenRouter API key for live LLM experiments.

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

### Running the Project

Open the notebooks using the project's Python environment.

| Notebook | Purpose |
|---|---|
| `01_incident_classification.ipynb` | Initial LLM experiments and provider comparison |
| `02_structured_outputs.ipynb` | Structured data models and output validation |
| `03_tool_calling.ipynb` | Asynchronous programming and manual agent investigation |
| `04_langgraph_orchestration.ipynb` | Graph-based incident investigation |
| `05_semantic_search.ipynb` | Local embeddings, historical incident retrieval, and retrieval evaluation |

The notebooks contain examples using synthetic tickets. Running live LLM
cells may incur API charges depending on the selected provider and model.

The semantic search notebook uses a locally executed embedding model and
does not require a paid inference API.

## Testing

Run the automated test suite:

```bash
uv run pytest -q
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

The manual and LangGraph agents share parameterized regression scenarios to
verify consistent behavior across implementations.

Automated tests do not require live LLM calls or pretrained model inference.

## Experimental Results

### Automated Validation

| Metric | Result |
|---|---|
| Automated tests | 27 passed |
| Agent regression test cases | 6 passed |
| Retrieval test cases | 4 passed |
| Live API calls during tests | 0 |

### Historical Incident Retrieval

Four retrieval methods were evaluated on eight synthetic historical
incidents and five manually annotated queries.

| Retrieval Method | Mean Recall@3 |
|---|---:|
| Jaccard | 70% |
| BM25 | 70% |
| Semantic (all-MiniLM-L6-v2) | **90%** |
| Hybrid (Reciprocal Rank Fusion) | 70% |

Semantic retrieval performed better on the application performance
scenario, where the lexical methods failed to retrieve the relevant incident
within the top three results.

Hybrid retrieval did not improve the observed results. Semantic retrieval
was therefore retained for the current implementation because it achieved
higher recall with a simpler architecture.

These results are preliminary. A larger, independently annotated dataset
is required before drawing general conclusions about retrieval performance.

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

### RAG-Augmented Investigation

A synthetic incident was evaluated with and without historical
incident retrieval using gpt-5.4-mini-2026-03-17.

| Metric | Without RAG | With RAG |
|---|---:|---:|
| Total tokens | 5,042 | 4,399 |
| Execution time | 13.57 s | 9.57 s |
| LLM calls | 5 | 3 |
| Executed tools | 3 | 3 |
| Retrieved historical incidents | 0 | 3 |

The RAG-enabled agent provided historical references and requested
all three investigation tools in a single LLM response.

The experiment covers one synthetic incident and one execution
per configuration. The observed performance differences may be
influenced by model variability and tool-calling behavior.

## Data Privacy

This project uses synthetic IT support tickets, historical incidents,
and application data.

No confidential enterprise data, customer information, or internal
production credentials are included.

Historical incident embeddings are generated locally. Live LLM experiments
send synthetic ticket information to the configured external provider.

The current tools are read-only. The agent provides recommendations and
does not autonomously modify tickets or execute corrective actions.

Historical resolutions must be treated as investigation context rather
than confirmed root causes for new incidents.

## License

MIT