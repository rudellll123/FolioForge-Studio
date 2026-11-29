# Unseen brief: manual review results

This run was built from `demos/unseen/brief.txt` and `demos/unseen/docs/`, a separate collection from the Film and Loom examples.

The frozen six-case manually authored review set in `demos/unseen/manual-evals.json` scored **6/6** against the reference-profile agent. The regression comparison uses the same agent as baseline and candidate, so it is a suite acceptance report rather than a model-change comparison.

- 2 linked-record questions
- 2 direct fact questions
- 2 unsupported action/boundary questions

Execution profile: **reference**, not live Ollama. The manual set is not an exhaustive or independent real-world test.
