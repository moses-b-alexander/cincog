# History, storage and retention

`observation_window=4` in C2 independently selects the last four own **decisions**, four received **messages**, and four completed-play **outcomes**. It is not four total messages, four cycles, or a token budget. The reporting observation also includes current film/yardage.

`agents.history_turns=1` is separate. Each Ollama request has:

1. A system message containing private initialization serialized to canonical JSON.
2. One previous user observation and assistant decision, both serialized to JSON strings.
3. The current user observation, serialized to JSON.

Old and current observations overlap. Requests therefore repeat some history, instructions and schema content. The current context guard is a conservative UTF-8 byte heuristic (`num_ctx * 2`), not exact token counting. Participant history now retains only the configured turn count; a separate `decision_count` preserves sampling seeds and checkpoint restoration. Legacy captures infer that counter from their full history length.

The full world evidence, inboxes, decisions and outcome history still grow. Phase transactions copy world state and immutable encoded event references; the tracker caches parsed journals. Running without a cap is supported but does not promise constant memory. SQLite/paged evidence and bounded working-state cursors should precede very long cloud experiments.

## Measurements from the real 28-call batch

Read-only audit of `runs/mcp-jobs/eb5e5a7aafd44500b5815e4b80abb86b/batch`:

| Data | Bytes |
|---|---:|
| Entire batch | 771,246 |
| Two event journals | 277,994 |
| Two final traces | 458,175 |
| ModelRequest events in journals | 138,960 |
| ModelResponse events in journals | 22,871 |
| Actual response text | 5,718 |

Both traces' event arrays exactly duplicate their journals. Request message/schema pieces occupy 109,776 bytes; unique pieces occupy 48,744 bytes. In-memory gzip reduced journals to 20,608 bytes and traces to 34,076 bytes. These are measurements of this small batch, not promised compression ratios for future workloads.

## Recommended next storage boundary

Keep typed Python rules/decisions internally and JSON at provider/export boundaries. NoSQL does not remove prompt serialization or duplicated context. Prefer a small `EventStore` interface (`append`, `query`, `stream`, `export`), initially with an authoritative append-only journal and a rebuildable SQLite query index. Then migrate transactional authoritative storage if needed, generating exports on demand. Large exact payloads can be compressed, content-addressed blobs shared by requests and branch prefixes. PostgreSQL becomes relevant for multiple machines writing concurrently; a document database is not currently justified.

The existing `EventLog` stores canonical JSON strings deliberately: immutable records make transactional copying cheap and decoding produces detached dictionaries. Replacing that alone with mutable dictionaries would weaken isolation without resolving duplication. This iteration does not migrate the database.

## Retention decisions

| Data | Earliest sensible treatment | Constraints |
|---|---|---|
| Temporary diagnostics / obsolete progress snapshots | After verified durable finalization | Keep status, stop reason and cleanup receipt; tracker must support the archive format first |
| Duplicate journal + final-trace events | Compact into a new versioned archive after finalization | Preserve original hashes and equivalence; do not rewrite existing bundles |
| Repeated request schemas and context | Content-address and compress | Exact request reconstruction must still work |
| Successful raw provider response text | Optional reduced-evidence archive only | Tiny saving here; retain parsed decision, hashes, usage/timing/finish status; disclose loss of exact-response replay |
| Failed/cancelled/unfinished attempts | Retain | Essential for diagnosing missing output and selection effects |
| Accepted messages, inputs, actions, outcomes, rewards, seeds, identities, interventions, terminal evidence | Retain | Core scientific evidence |
| Checkpoints/shared blobs | Reference-aware garbage collection only | A completed run may still be the parent of a future branch |

`ModelResponse` occurs **before** JSON/schema validation; it is not proof of success. Pruning eligibility would require request → validated decision → committed phase → durable finalization, and exclusion of failed attempts. Checkpoints embed history and event prefixes; changing them breaks hashes and branch ancestry. Any compact archive needs a new manifest/version, source hashes and explicit lost capabilities. **Task 006 added no automatic pruning and removed no logs.** Later task 010 removed temporary validation/service output and duplicate exports at the user's request, preserving all retained complete-experiment journals/traces byte-for-byte. The separate confirmed experiment-deletion feature does not implement automatic scientific-record retention or compaction.
