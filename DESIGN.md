# FolioForge: an evidence compiler, not a chat transcript

Design decision before implementation: prefer an agent that can show the two records behind its answer over one that writes a fluent guess. The compilation unit is a **folio**: a source-located fact with a stable ID, subject, field and literal value. Policy prose is kept verbatim even when its structure is weak. Generated agents carry their own evidence snapshot, not absolute file paths.

| Demonstration | Sources | Hard question | Boundary |
|---|---|---|---|
| Silent-film loan desk | Fictional edition cards and exhibition agreements (Markdown) | Follow an edition's agreement code to its screening limit; the edition alone cannot answer. | Missing edition: clarify. Never grant a new license or promise a booking. |
| Community loom desk | Fictional loom inventory (CSV) and reservation bands (Markdown) | Look up a loom's reservation band, then find its session cap. | Missing loom: clarify. No live availability or actual reservations. |

## Stage contracts

1. Intake: `(brief, catalog preview, optional interview) -> Requirements`.
   Zero questions unattended; interactive answers and defaults are recorded.
2. Guard: `Requirements x corpus -> per-topic witness IDs or gaps`.
   Removing unsupported work from a prompt alone is not enough: retain it in the refusal boundary. An entirely unsupported request cannot compile.
3. Synthesis: `guarded requirements -> Definition`. Tool requests are intersected with host policy; no generated Python, arbitrary URLs or shell commands.
4. Test construction: build source-backed single facts, join paths, requests without a subject and prohibited intents. Freeze the cases **before** chat inference. The runner never sees test IDs, expected facts or partitions.
5. Judge: match action, references and expected atoms independently; semantic assessment in local-model mode can veto, never overrule a deterministic fail.
6. Optimizer: bounded, single-field edits on development failures; reject regressions and evaluate a sealed audit subset only after selection.
7. Ship: immutable inputs, frozen suite, decisions, answer/retrieval traces, before/after deltas, selected definition and limitations together.

Two execution profiles: **reference** is deterministic and transparent for offline rehearsal; **ollama** exercises small-model inference with validated JSON. Never substitute one for the other when a model is unavailable. CLI and auditability take priority over hosting, UI and prompt tournaments.
