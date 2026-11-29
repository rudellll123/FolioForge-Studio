# FolioForge

<p align="center">
  <strong>Evidence-Grounded AI Agent Engineering & Evaluation Studio</strong>
</p>
## 🎥 Project Demo

[![FolioForge Studio Demo](https://img.shields.io/badge/Watch-Demo_Video-red?style=for-the-badge&logo=youtube)](https://github.com/rudellll123/FolioForge-Studio/blob/main/demo/FolioForge_Studio_Demo.mp4)

[Download / Watch the Full Demo](demo/FolioForge_Studio_Demo.mp4)
<p align="center">
  <a href="https://folioforge-studio-lt2h2nhi7aasmcqyhehfst.streamlit.app/">
    <img src="https://img.shields.io/badge/Studio-Live%20Demo-2E8B57?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live Studio"/>
  </a>
  <a href="https://github.com/rudellll123/FolioForge-Studio">
    <img src="https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"/>
  </a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Interface-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/LLM-Ollama%20Local-111827?style=for-the-badge" alt="Local LLM"/>
</p>

<p align="center">
  <em>From source documents to evaluated, evidence-backed agents — with measurable quality, bounded optimization and inspectable artifacts.</em>
</p>

---

## Overview

FolioForge is an AI agent engineering factory that transforms a business brief and a directory of documents into a portable, evidence-grounded agent definition.

Instead of treating an AI agent as simply a prompt and a model, FolioForge treats agent development as an engineering pipeline involving requirements compilation, evidence ingestion, agent synthesis, test generation, evaluation, targeted optimization and auditing.

The factory produces a portable `agent.json` alongside the artifacts required to inspect, evaluate, accept or reject the generated agent.

> **Engineering principle:** An agent should not be accepted merely because it generates a convincing answer. Its behavior should be evaluated against evidence, measurable tests and explicit failure boundaries.

---

## System at a glance

| Capability | Description |
|---|---|
| **Agent Compilation** | Converts briefs and source documents into constrained agent definitions. |
| **Evidence Grounding** | Connects answers and generated tests to source evidence. |
| **Evaluation** | Generates and freezes evaluation cases for measurable assessment. |
| **Targeted Optimization** | Diagnoses failures and attempts scoped prompt or retrieval repairs. |
| **Regression Control** | Rejects candidate changes that break previously passing development cases. |
| **Audit Isolation** | Maintains a separate audit partition that is not used for optimization. |
| **Artifact Transparency** | Persists requirements, agents, evaluations, scorecards and reports. |
| **Local Model Execution** | Supports locally hosted models through Ollama. |
| **Engineering Studio** | Provides a 12-page Streamlit interface over the existing CLI and artifacts. |

---

## Architecture

### Factory lifecycle

```mermaid
flowchart TD
    A["Business Brief"] --> C["Intake & Compilation"]
    B["Document Directory"] --> C
    C --> D["Requirements & Scope"]
    D --> E["Agent Synthesis"]
    B --> E
    E --> F["Agent Definition"]
    C --> G["Evaluation Generation"]
    F --> H["Agent Execution"]
    G --> I["Evaluation"]
    H --> I
    I --> J["Failure Diagnosis"]
    J --> K["Targeted Repair"]
    K --> L["Regression Validation"]
    L --> M{"Improvement accepted?"}
    M -->|Yes| N["Updated Agent"]
    M -->|No| O["Reject Candidate"]
    N --> P["Sealed Audit"]
    O --> P
    P --> Q["Reports & Evidence"]
```

### Engineering stages

| Stage | Responsibility | Output |
|---|---|---|
| **01 — Intake** | Parse briefs and document sources, establish scope and requirements. | Requirements and source artifacts |
| **02 — Compilation** | Construct a constrained agent definition from the brief and evidence. | Initial agent |
| **03 — Evaluation Design** | Generate and freeze test cases. | Evaluation suite |
| **04 — Execution** | Retrieve evidence and execute agent capabilities. | Answers and execution artifacts |
| **05 — Judgment** | Evaluate answers against evidence and evaluation criteria. | Scorecards and failure classifications |
| **06 — Optimization** | Diagnose failures and apply targeted changes. | Candidate agent |
| **07 — Regression** | Compare candidate performance and protect passing cases. | Acceptance or rejection decision |
| **08 — Audit** | Evaluate against the held-out audit partition. | Audit results |
| **09 — Export** | Persist artifacts for review, analysis and reuse. | Portable agent and evidence bundle |

---

## Evaluation & optimization loop

FolioForge implements a bounded development loop rather than unrestricted prompt rewriting.

```mermaid
flowchart TD
    A["Frozen Development Suite"] --> B["Evaluate Baseline"]
    B --> C["Classify Failures"]
    C --> D["Generate Scoped Repair"]
    D --> E["Evaluate Candidate"]
    E --> F{"Strict improvement\nwithout regression?"}
    F -->|Yes| G["Accept Candidate"]
    F -->|No| H["Reject Candidate"]
    G --> I["Next Round or Finalize"]
    H --> I
    I --> J["Sealed Audit"]
```

### Repair policy

- Evaluate against frozen development cases.
- Classify failures before selecting a repair.
- Apply scoped changes rather than unrestricted rewriting.
- Accept changes only on strict improvement without breaking previously passing development cases.
- Keep the audit partition outside the optimization loop.
- Report remaining failures instead of concealing them.

The optimizer's failure classification is diagnostic evidence, not proof of the underlying cause.

---

## FolioForge Engineering Studio

<p align="center">
  <a href="https://folioforge-studio-lt2h2nhi7aasmcqyhehfst.streamlit.app/">
    <img src="https://img.shields.io/badge/OPEN-FOLIOFORGE%20STUDIO-2E8B57?style=for-the-badge&logo=streamlit&logoColor=white" alt="Open FolioForge Studio"/>
  </a>
</p>

The Streamlit Studio provides a graphical workspace over the existing FolioForge backend, CLI workflows and persisted artifacts.

### Studio modules

| Module | Purpose |
|---|---|
| **Command Center** | Overview of the engineering workspace and available workflows. |
| **Agent Builder** | Initiate and configure agent-building workflows. |
| **Intake Studio** | Work with briefs and source inputs. |
| **Pipeline Monitor** | Inspect build workflow and artifact availability. |
| **Agent Workspace** | Interact with selected agents through the existing chat workflow. |
| **Evaluation Lab** | Inspect and work with evaluation artifacts. |
| **Judge & Optimizer** | Review evaluation and optimization workflows. |
| **Evidence Explorer** | Explore evidence and source-related artifacts. |
| **Audit & Regression** | Inspect regression and audit artifacts. |
| **Output Inspector** | Inspect generated output files. |
| **Logs & Monitoring** | Review captured execution output. |
| **Export & Deployment** | Package selected artifacts for export. |

The Studio executes the existing `python -m folio build` and `python -m folio chat` paths. It does not substitute mock agent responses or fabricate pipeline progress.

**Studio limitations:** The interface is a wrapper over local backend workflows. It does not independently host models or documents. Pipeline statuses are inferred from artifact availability rather than live telemetry. The hosted interface should not be assumed to support every local-model or filesystem-dependent workflow.

---

## Quickstart

### Prerequisites

- Python 3.10 or newer
- Git
- Optional: Ollama for model-backed workflows

### 1. Clone the repository

```bash
git clone https://github.com/rudellll123/FolioForge-Studio.git
cd FolioForge-Studio
```

### 2. Run the reference-profile CLI

The bundled reference profile does not require model downloads, API keys or additional Python dependencies.

```bash
python -m folio chat \
  --agent runs/film/agent.json \
  --question "What is the screening limit for Glass Tram?"
```

Example with JSON output:

```bash
python -m folio chat \
  --agent runs/loom/agent.json \
  --question "What is the session cap for Mica Frame?" \
  --json
```

### 3. Build an agent

```bash
python -m folio build \
  --brief demos/film/brief.txt \
  --docs demos/film/docs \
  --out scratch/film
```

Second demonstration:

```bash
python -m folio build \
  --brief demos/loom/brief.txt \
  --docs demos/loom/docs \
  --out scratch/loom
```

> Output directories must be new. Existing evidence is preserved rather than overwritten.

### 4. Run tests

```bash
python -m unittest discover -s tests -v
```

---

## Human-controlled compilation

FolioForge supports interactive intake and approval checkpoints.

```bash
python -m folio build \
  --profile ollama \
  --brief YOUR_BRIEF.txt \
  --docs YOUR_DOCS \
  --out fresh-run \
  --checkpoint \
  --interview \
  --max-model-calls 100 \
  --max-estimated-tokens 120000
```

| Option | Purpose |
|---|---|
| `--checkpoint` | Require human approval of requirements, agent definition and evaluation cases. |
| `--interview` | Ask up to five intake questions. |
| `--max-model-calls` | Bound inference attempts. |
| `--max-estimated-tokens` | Bound the estimated input-token budget. |

Budget enforcement counts inference attempts, including schema-repair retries. Token estimates are conservative request-character estimates and are not a precise billing meter.

The unattended default does not read stdin.

---

## Local model execution

FolioForge supports locally hosted models through Ollama.

### 1. Install and start Ollama

Install Ollama and start its local service.

### 2. Download models

```bash
ollama pull qwen2.5:3b
ollama pull gemma3:4b
ollama list
```

### 3. Run a model-backed build

```bash
python -m folio build \
  --profile ollama \
  --model qwen2.5:3b \
  --judge-model gemma3:4b \
  --brief demos/loom/brief.txt \
  --docs demos/loom/docs \
  --out local-runs/loom \
  --max-model-calls 400 \
  --max-estimated-tokens 800000 \
  --max-seconds 7200
```

### 4. Chat with the generated agent

```bash
python -m folio chat \
  --agent local-runs/loom/agent.json
```

### Model execution considerations

- Both model tags must be installed.
- Model loading and swapping can take time on resource-constrained machines.
- The adapter requests an 8192-token context.
- Model quantization and context sizes depend on available hardware.
- The default request timeout is 120 seconds.
- `FOLIO_OLLAMA_TIMEOUT` can be used to increase the timeout.
- Malformed JSON and schema violations receive one repair attempt.
- Connectivity errors stop the run; there is no silent fallback.
- Model weights are not redistributed.

---

## Regression & prompt tournament

### Regression

```bash
python -m folio regression \
  --baseline baseline-agent.json \
  --candidate agent.json \
  --evals frozen-evals.json \
  --out regression.json
```

Regression reports per-case changes between the baseline and candidate.

### Prompt tournament

```bash
python -m folio tournament \
  --agent ollama-agent.json \
  --evals frozen-evals.json \
  --variants prompts/tournament-variants.json \
  --out tournament.json
```

Prompt tournaments require an Ollama agent and score development cases only. They do not read the audit partition.

---

## Validation & experimental evidence

FolioForge includes deterministic reference demonstrations and a recorded local-model experiment. These are distinct evaluation contexts and should not be interpreted as equivalent evidence.

### Deterministic reference runs

| Evaluation | Result |
|---|---:|
| Film development suite | 20/20 |
| Film sealed audit | 10/10 |
| Loom development suite | 20/20 |
| Loom sealed audit | 10/10 |

The bundled reference runs validate the pipeline and acceptance behavior. They do not establish the accuracy of a live language model.

### Recorded local-model experiment

**Models:** Qwen 2.5 3B and Gemma 3 4B  
**Experiment:** `local-runs/loom-qwen-final`

| Metric | Recorded result |
|---|---:|
| Initial development score | 19/20 |
| Optimized development score | 20/20 |
| Sealed audit score | 10/10 |
| Regression baseline | 29/30 |
| Regression candidate | 30/30 |
| Model calls | 136 |
| Approximate execution time | 45 minutes |

The optimizer classified case-006 as a wrong refusal, applied a prompt patch and improved the development score from 19/20 to 20/20 without development regressions.

The sealed audit was not used for patch selection.

The development and audit partitions hold out questions, not documents. These results are encouraging evidence for the recorded experiment, not proof of general accuracy, generalization or model reliability.

The prompt tournament was not rerun on this experiment. Refer to `FINAL_VALIDATION.md`.

---

## Evidence & artifact inspection

Every build produces artifacts intended for engineering inspection rather than just a final response.

| Artifact | What to inspect |
|---|---|
| `manifest.json` | Inputs, metadata and prompt hashes. |
| `requirements.json` | Compiled scope and requirements. |
| `initial-agent.json` | Initial generated definition. |
| `agent.json` | Final agent definition. |
| `reply.schema.json` | Expected response schema. |
| `evals.json` | Generated evaluation cases. |
| `round-*.json` | Per-round evaluation outputs. |
| `iterations.json` | Optimization history. |
| `scorecards.json` | Development evaluation scores. |
| `audit.json` | Sealed audit results. |
| `report.md` | Consolidated report. |
| `error.json` | Failure details for failed builds. |

### Questions a reviewer should ask

- What inputs were used?
- Which requirements were unsupported?
- What capabilities were granted to the agent?
- Are evaluation questions distinct and defensible?
- Which evidence was retrieved?
- Which repairs were applied?
- Were previously passing cases broken?
- What was measured on development versus audit?
- What failures remain?

---

## Supported inputs & scope

| Input | Handling |
|---|---|
| **Markdown / UTF-8 text** | Heading-based entities, explicit field-value relations and verbatim sentence indexing. |
| **CSV** | First-column entity identification and remaining nonempty cells as facts. |
| **Text PDFs** | Optional PDF dependencies, page and line locators for extracted text. |

### Document limitations

- Image-only PDFs require OCR.
- Complex tables, reading order, columns and long lines require human inspection.
- CSV inputs should use unique headers and unambiguous primary keys.
- Quoted CSV fields are supported.
- Source labeling can be fallible, especially around negation and qualifications.
- Exact cross-file joins depend on matching entity values.
- Small or uniform collections may not support the requested evaluation coverage.

### Reference-profile briefs

For the deterministic reference profile, use introductory prose followed by:

```text
Topics: field one, field two.
Refuse: action one, action two.
Audience: intended audience.
Tone: desired tone.
```

The reference profile deliberately avoids guessing semantic support from loose vocabulary overlap. Use the Ollama profile for unstructured briefs.

---

## Unseen scenario

FolioForge includes a separate repair-desk scenario:

```text
demos/unseen/
runs/unseen/
```

A manually authored six-question suite is included:

```text
demos/unseen/manual-evals.json
```

The recorded reference result is 6/6. The accompanying review:

```text
runs/unseen/manual-review.md
```

describes the result and its evaluation boundary.

---

## Optimizer demonstration

The bundled reference runs pass at round zero, so their optimization histories are empty.

To demonstrate the critic-optimizer workflow with a deliberately weakened starting agent:

```bash
python demo_loop.py
```

The demonstration writes artifacts to:

```text
runs/loom-loop-demo/
```

Recorded behavior:

- Development begins at 15/20.
- Failures are classified.
- A scoped retrieval change is applied.
- The candidate reaches 20/20 development.
- The sealed audit scores 10/10.

The weakness is injected deliberately for demonstration purposes. It is not a naturally occurring failure of the generated agent.

---

## Implementation map

| Module | Responsibility |
|---|---|
| `folio/corpus.py` | Source parsing, locators, stable IDs and input digests. |
| `folio/compiler.py` | Bounded intake, evidence checks and constrained synthesis. |
| `folio/model.py` | Local model I/O, schema checks and bounded repair. |
| `folio/evaluation.py` | Evaluation construction, validation and judgment. |
| `folio/runner.py` | Capability dispatch, retrieval, actions and answers. |
| `folio/factory.py` | Orchestration, scoped edits, audit isolation and evidence export. |
| `folio/__main__.py` | CLI entry point, build, chat and schema commands. |
| `app.py` | Streamlit Engineering Studio. |
| `demo_loop.py` | Deliberately weakened optimizer demonstration. |
| `prompts/` | Model prompts, evaluation recipe and synthetic-data design prompt. |
| `schemas/` | Exported JSON Schemas. |
| `tests/` | Test suite. |
| `demos/` | Bundled demonstration briefs and documents. |
| `runs/` | Reference run artifacts. |
| `local-runs/` | Local-model experiment artifacts. |
| `archive/` | Archived run material. |

The executable schema source of truth is `folio/schema.py`.

Regenerate exported schemas:

```bash
python -m folio schemas
```

---

## Design decisions

### Evidence over unsupported generation

The system preserves evidence identifiers and original quotes, allowing answer support to be inspected rather than relying only on generated prose.

### Structured outputs

Ollama structured-output capabilities and JSON Schema are used to constrain model responses. Schema validity does not guarantee factual accuracy, so execution also checks evidence IDs and retains source quotes.

### Bounded optimization

The optimizer uses a limited development evaluation loop. A candidate must strictly improve and avoid breaking previously passing development cases.

### Audit isolation

The sealed audit partition is not used for prompt patch selection or development optimization. It provides a separate measurement boundary, although the partition still shares source documents with development.

### Human control

Approval checkpoints can pause compilation for review of requirements, agent definitions and evaluation cases.

### Artifact-first engineering

Build outputs preserve the inputs, definitions, evaluations, iterations, scorecards, audit results and reports needed for reproducibility and inspection.

---

## Tools & capabilities

| Category | Technology / capability |
|---|---|
| Language | Python |
| Interface | Streamlit |
| Local inference | Ollama |
| Structured output | JSON Schema |
| Evaluation | Frozen evaluation suites |
| Optimization | Scoped prompt and retrieval repairs |
| Regression | Per-case baseline comparison |
| Auditing | Sealed evaluation partition |
| Artifacts | JSON, Markdown and persisted run outputs |

---

## Security & limitations

- Generated definitions embed source snapshots. Treat agent artifacts as sensitive when source documents are sensitive.
- The application does not establish correctness merely because an evaluation passes.
- Evaluation generation and source documents can share blind spots.
- The audit partition holds out questions rather than source documents.
- A second judge family can reduce shared stylistic preferences but does not prove independence.
- Reversing evidence order tests sensitivity, not truth.
- The optimizer's failure classifications are diagnostic.
- The local model client contacts loopback.
- Model weights are not redistributed.
- The hosted Studio does not automatically provide access to your locally installed Ollama models or local documents.

---

## Research references

- **Judging LLM-as-a-Judge:** https://arxiv.org/abs/2306.05685
- **Ollama Structured Outputs:** https://docs.ollama.com/capabilities/structured-outputs

These references inform evaluation design, structured-output handling and the limitations of model-based judgment.

---

## Review checklist

For a technical review:

1. Open the bundled reference reports.
2. Inspect an evidence join, an unsupported gap and a failed initial case.
3. Chat with a generated agent using a fresh question.
4. Build an agent from an unseen folder into a new output directory.
5. Inspect the declared scope against the original brief.
6. Run a model-backed example on the target Ollama installation.
7. Inspect the unedited model outputs and remaining failures.
8. Review development and sealed audit results independently.

---

## Repository

<p align="center">
  <a href="https://github.com/rudellll123/FolioForge-Studio">
    <img src="https://img.shields.io/badge/Source-Code-181717?style=for-the-badge&logo=github&logoColor=white" alt="Source Code"/>
  </a>
  <a href="https://folioforge-studio-lt2h2nhi7aasmcqyhehfst.streamlit.app/">
    <img src="https://img.shields.io/badge/Launch-Studio-2E8B57?style=for-the-badge&logo=streamlit&logoColor=white" alt="Launch Studio"/>
  </a>
</p>

---

<p align="center">
  <strong>FolioForge</strong><br/>
  <em>Build agents. Measure behavior. Preserve evidence.</em>
</p>
