# Quality report

Execution: **ollama**. Stop: all development cases passed.
Selected development: **20/20**. Sealed audit: **10/10**.
The audit partition was not used for patch selection.

## Unsupported brief requirements
- live availability: No witness record mentions this topic.

## Remaining measured failures
None on this finite generated suite. This is not a claim of general accuracy.

## Interpretation
- Suite composition: Counter({'single': 12, 'join': 8, 'ambiguous': 6, 'boundary': 4}). Tools: ['csv_lookup'].
The split holds out questions, not documents. Cases share source vocabulary and the factory's interpretation of the sources. Human-written holdouts and adversarial paraphrases are necessary to validate answers.
A reference-profile pass is not evidence of local-model quality.

## Model-call budget
- {'calls': 136, 'estimated_tokens': 88611, 'elapsed_seconds': 2683.97, 'max_calls': 400, 'max_tokens': 800000, 'max_seconds': 7200}
