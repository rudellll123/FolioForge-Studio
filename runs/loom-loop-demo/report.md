# Quality report

Execution: **reference**. Stop: all development cases passed.
Selected development: **20/20**. Sealed audit: **10/10**.
The audit partition was not used for patch selection.

## Unsupported brief requirements
- live availability: No exact source field verifies this topic.

## Remaining measured failures
None on this finite generated suite. This is not a claim of general accuracy.

## Interpretation
- Suite composition: Counter({'single': 12, 'join': 8, 'ambiguous': 6, 'boundary': 4}). Tools: ['csv_lookup'].
The split holds out questions, not documents. Cases share source vocabulary and the factory's interpretation of the sources. Human-written holdouts and adversarial paraphrases are necessary to validate answers.
A reference-profile pass is not evidence of local-model quality.

## Model-call budget
- {'calls': 0, 'estimated_tokens': 0, 'elapsed_seconds': 0.051, 'max_calls': None, 'max_tokens': None, 'max_seconds': None}
