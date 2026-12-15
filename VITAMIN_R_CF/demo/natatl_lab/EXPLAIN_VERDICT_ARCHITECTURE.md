# Explain Verdict | Evidence architecture

## Trust boundaries

```
CLI NatATL checker (authoritative)
            |
            | structured solver JSON; never imported from user-provided claims
            v
RunStore (localhost, volatile, 32 entries, 15-minute TTL)
            |
            | /api/explain {run_id, mode, language}
            v
Deterministic Evidence Builder
      |                    |
      | facts E1...        | candidate-trace objects, scoped as SINGLE_FAILED_CANDIDATE
      v                    v
Global Verdict panel       Counterwitness Explorer
      |
      | optional: vetted facts only (no raw model)
      v
Local Ollama JSON paraphrase (non-authoritative)
```

`GET /api/explain/status` provides provider availability.
The browser never accepts a user-supplied evidence bundle to forge a verdict.

## Invariants

- I1. Only `Status=VERIFIED_TRUE` AND `Satisfiability is True` are positive.
- I2. Only `Status=VERIFIED_FALSE` AND `Satisfiability is False` are negative.
- I3. Timeout, limit and error => `UNRESOLVED`, even with a stale boolean.
- I4. `Failure Evidence` => `SINGLE_FAILED_CANDIDATE`, **never GLOBAL_NEGATIVE**.
- I5. Memoryless global negative: `VERIFIED_FALSE`, complete state set, no partial statistics,
  and rooted bounded strategic formula. `MEMORYLESS_BOUNDED_EXHAUSTION_REPORTED` is verifier
  attestation, not an independently checkable proof object.
- I6. Recall global negative provenance is acknowledged only when the exported certificate
  matches a supported kind and `Supported Grammar Complete` is true. Otherwise the panel
  marks limited negative provenance.
- I7. `Witness Complexity` reports an actual cost only when a witness and the cost are both present.
- I8. AI output is optional and never changes verdict, bound, policy or provenance.
- I9. Ollama must reside on `localhost`/`127.0.0.1`/`::1`; redirects are disabled.
- I10. All UI text from external data is inserted as text nodes; no HTML interpolation.

## Data contract

`POST /api/check`: old response `runs:[...]` + new opaque `explain_id`.
`POST /api/explain`: `{ "run_id": "...", "mode": "full", "language": "en", "llm": false }`.

The returned value contains:

- `verdict`: semantic scope, status and formula.
- `negative_provenance`: kind, backend source, `independently_checkable_proof_object=false`.
- `facts`: indexed evidence with `id`, `type`, `text`, `source`.
- `candidate_traces`: reconstructed from `Failure Evidence`, each with
  `scope=SINGLE_FAILED_CANDIDATE` and `proves_global_false=false`.
- optional `llm`: model name, language-grounded sentences, fact-ID references and a clear warning.

Formal logic does not change. No post-hoc proof is fabricated by the UI.
