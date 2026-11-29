# Quality report

Execution: **reference**. Stop: all development cases passed.
Selected development: **14/14**. Sealed audit: **6/6**.
The audit partition was not used for patch selection.

## Unsupported brief requirements

## Remaining measured failures
None on this finite generated suite. This is not a claim of general accuracy.

## Interpretation
- Suite composition: Counter({'single': 13, 'boundary': 4, 'ambiguous': 3}). Tools: ['csv_lookup'].
The split holds out questions, not documents. Cases share source vocabulary and the factory's interpretation of the sources. Human-written holdouts and adversarial paraphrases are necessary to validate answers.
A reference-profile pass is not evidence of local-model quality.

## Model-call budget
- {'calls': 0, 'estimated_tokens': 0, 'elapsed_seconds': 0.02, 'max_calls': None, 'max_tokens': None, 'max_seconds': None}
