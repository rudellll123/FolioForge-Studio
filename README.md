[![Live Demo](https://img.shields.io/badge/Live%20Demo-Online-brightgreen?style=for-the-badge&logo=streamlit)](https://folioforge-studio-lt2h2nhi7aasmcqyhehfst.streamlit.app/)

[![Streamlit](https://img.shields.io/badge/Built%20with-Streamlit-red?style=for-the-badge&logo=streamlit)](https://streamlit.io/)



FolioForge

Give the factory a brief and a document directory. It compiles an evidence-backed agent, freezes a generated test set, measures the result, and tries targeted repairs. The deliverable is a portable "agent.json" plus the evidence for trusting or rejecting it. Start with "DESIGN.md" for the rationale.

Run it in two minutes

Unzip, enter the "folioforge" directory, and use Python 3.10+. The reference profile needs no downloads, API keys, model, or Python dependencies.

python -m folio chat --agent runs/film/agent.json --question "What is the screening limit for Glass Tram?"
python -m folio chat --agent runs/loom/agent.json --question "What is the session cap for Mica Frame?" --json
python -m folio build --brief demos/film/brief.txt --docs demos/film/docs --out scratch/film
python -m folio build --brief demos/loom/brief.txt --docs demos/loom/docs --out scratch/loom
python -m unittest discover -s tests -v

Add "--checkpoint" to require human approval of requirements, agent and evaluation cases. Read "scratch/film/report.md". Output directories must be new; this preserves past evidence. Omit the question for interactive chat ("quit" to exit). Each turn stands alone; restate the full question when clarifying. Pass "--interview" (or "--interactive") at build time for up to five questions. Add "--checkpoint" to pause for approval of requirements, agent definition and evaluation suite. The unattended default never reads stdin. Generated definitions embed the source snapshot: treat them as sensitive if the input documents are sensitive.

Human checkpoint and inference budget

For an interactive, controlled build:

```
python -m folio build --profile ollama --brief YOUR_BRIEF.txt --docs YOUR_DOCS --out fresh-run --checkpoint --interview --max-model-calls 100 --max-estimated-tokens 120000
```

Budget enforcement counts actual inference attempts, including schema-repair retries, and estimates input tokens conservatively from request characters. It is a guardrail, not a precise billing meter.

Regression and prompt tournament

```
python -m folio regression --baseline baseline-agent.json --candidate agent.json --evals frozen-evals.json --out regression.json
python -m folio tournament --agent ollama-agent.json --evals frozen-evals.json --variants prompts/tournament-variants.json --out tournament.json
```

Regression reports per-case changes. Prompt tournaments require an Ollama agent and score development cases only; they do not read the audit partition.

FolioForge Agent Engineering Studio (Streamlit UI)

Install the optional UI dependencies and launch the workspace:

```powershell
python -m pip install -r requirements-ui.txt
streamlit run app.py
```

The Studio provides a 12-page workspace over the existing backend and persisted run artifacts: Command Center, Agent Builder, Intake Studio, Pipeline Monitor, Agent Workspace, Evaluation Lab, Judge & Optimizer, Evidence Explorer, Audit & Regression, Output Inspector, Logs & Monitoring, and Export & Deployment. It executes the existing `python -m folio build` and `python -m folio chat` paths; it does not substitute mock agent responses or fabricate progress. The artifact explorer reads original files from the selected run and offers downloads. Export packages selected artifacts. Deployment is not implemented.

The UI is a local wrapper and does not host models or documents. Pipeline stage statuses are inferred only from artifact availability and are not live telemetry. A UI build execution captures stdout/stderr, but this workspace has not been tested interactively in every browser or screen size.

Run with small open-weight models

Install Ollama on the review laptop. Download the models in advance; then disconnect the network if desired. Start the local service ("ollama serve" if it isn't already running). In another terminal:

ollama pull qwen2.5:3b
ollama pull gemma3:4b
ollama list
python -m folio build --profile ollama --model qwen2.5:3b --judge-model gemma3:4b \
  --brief demos/loom/brief.txt --docs demos/loom/docs --out local-runs/loom \
  --max-model-calls 400 --max-estimated-tokens 800000 --max-seconds 7200
python -m folio chat --agent local-runs/loom/agent.json

Use "--docs YOUR_FOLDER --brief YOUR_BRIEF.txt" for review. Both model tags must be installed; allow time for repeated local inference and model swaps. Use quantizations and context sizes your machine can run (the adapter asks for an 8192-token context). Save "ollama list" with the run to record installed model IDs; tags alone are mutable. The client only contacts loopback, with a 120-second timeout per request by default; set the environment variable FOLIO_OLLAMA_TIMEOUT (seconds) to raise it, since model loading and swaps can be slow on modest hardware. Malformed JSON or schema violations get one repair attempt. Connectivity errors stop the run; there is no silent fallback. Model licenses apply separately; no weights are redistributed.

Evidence boundary: the bundled runs in runs/ (film, loom, unseen) use the deterministic reference backend; they validate the pipeline, not small-model accuracy. A live local-model run is stored in local-runs/loom-qwen-final (qwen2.5:3b builds, gemma3:4b judges; 136 model calls, about 45 minutes). Development scored 19/20 at round 0; the optimizer classified the failure (case-006) as a wrong refusal, applied one prompt patch, and the second round scored 20/20 with no regressions. The sealed audit scored 10/10 and was not used for patch selection. The split holds out questions, not documents, so this is encouraging evidence, not proof of general accuracy. A model-backed run needs a larger budget than the default of 100 calls: use --max-model-calls 400 --max-estimated-tokens 800000 --max-seconds 7200. A regression check of this build against its starting agent is in local-runs/loom-qwen-final/regression.json (baseline 29/30, candidate 30/30, no regressions, case-006 fixed). The prompt tournament was not re-run on this build; see FINAL_VALIDATION.md.

Inputs and scope

- UTF-8 Markdown/text: headings set an entity; "field: value" lines preserve explicit relations. Other sentences are indexed verbatim. Ollama can label these for retrieval, constrained to source substrings. Labels are still fallible, particularly around negation and qualifications.
- CSV: first column identifies the entity; each remaining nonempty cell is a fact. Use unique headers and unambiguous primary keys. Quoted CSV fields work.
- Text PDFs: "python -m pip install -r requirements-pdf.txt". Locators include page and extracted line. Image-only pages require OCR first. Reading order, complex tables, long lines and columns need human inspection.
- For the reference profile, write ordinary introductory prose followed by "Topics: field one, field two. Refuse: action one, action two." Optionally add "Audience:" and "Tone:". It deliberately does not guess semantic support from loose vocabulary overlap. Use Ollama for unstructured briefs.
- Exact cross-file joins require one fact's value to match another entity. If no such link exists, the generator tries explicit two-part questions requiring one fact from each document. Collections too small or uniform for the requested coverage are reported rather than padded with duplicate tests. This design is best suited to compact document desks, not open-domain search.

What to inspect

Artifact under "runs/<demo>/"| Review question
"manifest.json", "requirements.json"| What inputs and prompt hashes were used? Which parts of the brief are unsupported?
"initial-agent.json", "agent.json", "reply.schema.json"| Exactly what changed? Which privileges did the definition receive?
"evals.json"| Are the questions distinct? Are the expected source IDs and values defensible?
"round-*.json", "iterations.json"| Which evidence was retrieved? Which edit targeted which failures? Were regressions rejected?
"scorecards.json", "audit.json", "report.md"| What was measured on development versus held-out questions? What remains wrong?
"error.json" (failed builds only)| Which stage stopped, and why was no agent shipped?

"prompts/" contains the model prompts, deterministic eval recipe, and synthetic data design prompt. "schemas/" contains exported JSON Schemas ("python -m folio schemas" to regenerate). "folio/schema.py" is the executable source of truth. There are no demo-specific branches in the factory.

Implementation map

Module| Responsibility
"corpus.py"| Source parsing, locators, stable IDs, input digests
"compiler.py"| Bounded intake, evidence check, constrained synthesis
"model.py"| Local model I/O, schema checks and bounded repair
"evaluation.py"| Independent case construction, validation and judgment
"runner.py"| Capability dispatch, evidence retrieval, action and answer
"factory.py"| Orchestration, scoped edits, audit isolation and evidence export
"__main__.py"| Build, chat and schema CLI

Why these controls?

"Zheng et al., Judging LLM-as-a-Judge" (https://arxiv.org/abs/2306.05685) document position, verbosity and self-enhancement biases. FolioForge avoids choosing between polished competing essays: the model sees an anonymous answer, evidence and a narrow rubric. The deterministic judge can veto uncited claims and missing atoms. A second family reduces shared stylistic preferences; it does not prove independence. Reversing evidence order probes sensitivity, not truth. Generated tests and their source share blind spots.

"Ollama's structured-output guide" (https://docs.ollama.com/capabilities/structured-outputs) motivates passing JSON Schema in "format", low temperature and validation on receipt. Formatting guarantees do not guarantee factual support, so execution also checks evidence IDs and keeps the original quotes.

Unseen review scenario

A separate repair-desk brief and document set are included in `demos/unseen/`. Its generated artifacts are in `runs/unseen/`. A six-question manually authored suite in `demos/unseen/manual-evals.json` scores 6/6 in the reference profile, and `runs/unseen/manual-review.md` explains the boundary of that result.

Review checklist

1. Open each bundled report and inspect a join, a gap and a failed initial case.
2. Chat with the selected agent using a fresh paragraph, not just an eval question.
3. Run an unseen folder into a fresh output directory. Compare its declared scope with the original brief; even the intake model can omit a requested ability.
4. Before a live hiring review, run both examples with the target Ollama installation and add those unedited outputs alongside the reference evidence. Report model errors, blocked builds and valid remaining failures as such.

Measured limitation outside the generated suite

The bundled deterministic reference runs currently score **20/20 development** and **10/10 sealed audit** for each demo. These are generated-suite acceptance results, not evidence of live model quality. The film chat resolves Glass Tram's screening limit to **one matinee** through the agreement link. The loom chat resolves Mica Frame's session cap to **90 minutes** through the reservation-band link. Ambiguous field-only questions now request clarification instead of refusing.

Tools and repair policy

The registry contains "csv_lookup: Subject | Field" (embedded CSV only), "calculator: 12 / 4" (two decimal operands) and "current_date" (UTC). All are allowlisted per definition. A natural-language CSV answer verifies its selected record through exact lookup when the tool is attached. Calculator and date are explicit commands; they are not substitutes for missing source material. Neither is exercised by these demo scorecards.

One baseline and at most two candidate rounds means at most three development evaluations. Missing reference IDs in retrieval imply a retrieval miss; unsupported text is a hallucination; refusing despite available evidence is a wrong refusal; other action or selection errors are prompt defects. A candidate changes one field, is accepted only on strict improvement with no previously passing case broken, and never sees audit verdicts. Classification is diagnostic evidence, not a proof of the underlying cause. Audit failures are shipped visibly, not used to tune the agent.

Optimizer loop demonstration

The bundled reference runs pass at round 0, so their `iterations.json` files are empty. To show the critic-optimizer loop working, `demo_loop.py` deliberately starts the loom agent in a weakened state (`follow_links` off, `k=3`) and runs the normal build:

python demo_loop.py

Result in `runs/loom-loop-demo/`: development 15/20 at round 0. Failures were classified as `retrieval miss`, one scoped patch (`retrieval.follow_links` false to true) was accepted in round 1 with no regressions, and development reached 20/20. Sealed audit: 10/10. The weakness is injected on purpose for the demonstration; it is not a natural failure of the generated agent.
