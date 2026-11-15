# Task 010 — Cleanup and cloud sizing

The user requested removal of unnecessary scripts and validation artifacts while preserving experiment records, plus a comprehensive comparison of affordable, convenient GPU hosting for several concurrent models with 16k contexts. Primary providers: RunPod, Modal, Hugging Face and DigitalOcean. The earlier budget is approximately $40/month, with a preference for avoiding subscription gates. Research does not authorize provisioning or paid model calls.

## Acceptance

- Remove superseded validation output, obsolete source backups, diagnostic smoke output, duplicate exports and the unused launcher. Preserve complete experiments and their authoring/configuration provenance.
- Verify retained records by content hashes before and after cleanup. Keep the documented reference checker.
- Explain shared-model versus separate-model memory, context and concurrency, practical multi-GPU choices, current prices and project-specific integration work. Separate verified facts from sizing estimates.
- Keep runtime behavior unchanged. Record results and independent review here.

## Implementation report

Cleanup completed by the root agent after a read-only independent inventory. Removed 90 files totaling 4,667,913 bytes (about 4.45 MiB):

| Removed | Reason |
|---|---|
| `runs/validation`, `validation-002` through `validation-009` | Temporary test reports, screenshots, QA fixtures, source snapshots and logs |
| `runs/refactor-backup/` | Obsolete copies of four source files |
| `runs/live-role-probe/` | One real diagnostic model exchange explicitly labeled a smoke test, not a complete experiment |
| `runs/user-trial-003.*` | Byte-identical plan export, author events duplicated inside retained plans, and stale launch/status responses |
| `runs/tracker-004*`, `005*`, `006*`, `008*`, `009*` | Superseded service logs; the current service was restarted with logs outside the experiment tree |
| `scripts/start-claude.ps1` | Unused optional launcher with a stale default task; ordinary Claude Code entry points remain documented |

Retained the complete `runs/mcp-jobs/eb5e5a7aafd44500b5815e4b80abb86b/` job (786,700 bytes) and `runs/relay-generalized/` comparison (103,594 bytes): **all 25 files, 890,294 bytes, identical by relative path, length and SHA-256 before/after cleanup**. Canonical plans preserve original authoring events. The empty `.cincog-deleted/` directory remains framework state. `scripts/check_c2_reference.py` remains the supported arithmetic checker.

Deletion targets were resolved and checked to be direct children of the intended `runs/` or `scripts/` directory; reparse points were rejected before any recursive removal. No blanket removal of the repository or experiment root was used. A temporary audit inventory is in ignored `.cache/cincog/cleanup-010.json`; this report is the durable summary. Historical task reports retain their original commands/results and now state that their temporary evidence was intentionally removed. Current guidance points to the canonical plan and uses `.pytest_cache/` for future QA artifacts.

Verified tracker process 31372 by executable and command line before restarting its virtual-environment launcher as process 12340. The launcher handed off to **server process 30924**, verified as the owner of `127.0.0.1:8765` using the listening socket and process command line. Current logs are `.cache/cincog/tracker.log` and `.cache/cincog/tracker.error.log`; the error log is empty. Browser navigation returned HTTP 200 and showed both retained collections, including the 28-call completed Ollama batch. No experiment is running.

Checks:

- `.venv\Scripts\python.exe scripts/check_c2_reference.py`: passed, 54 legal matchups; this is arithmetic validation, not model execution.
- `Tracker('runs').catalog()`: two complete experiment entries (the two-run Ollama batch and two-branch relay comparison), no discovery errors, no hidden entries.
- No runtime source, UI behavior or experiment configuration was edited. The previous runtime suite remains task 009's **119 passed, 1 platform skip**; it was not rerun for artifact/document cleanup. No model calls, cloud resources, commits or pushes.
- Current base HEAD is `4215703cb7b24764dd2a72718c557500ea082230`, with uncommitted implementation. Current package fingerprint is `59a516cc4c10249d514f9ba4f523e2dd013f93b50a71074304c8690a2a41795d`: SHA-256 of default `json.dumps(..., sort_keys=True)` over the relative-path-to-SHA-256 map of all 26 files under `src/cincog`, excluding `__pycache__`, using Windows path separators. This fingerprint uses its own serialization convention and is not a claim that HEAD contains the implementation.

Completed [cloud options](../cloud-options.md): nine weight-precision/sizing combinations, shared versus distinct models, KV calculations, current serial inference limits, a schema-validated three-worker configuration example, provider product/billing distinctions, multi-GPU options and $40/month examples. Official RunPod, Modal, Hugging Face, DigitalOcean, Qwen and Ollama sources were checked through gstack. The recommended first setup is a 48GB RunPod Secure A40 with persistent network storage; Modal is a subsequent option for automated batches and isolated C3 workers. Actual hardware throughput, account eligibility and live capacity were not measured. The report explicitly retains uncertainty about any separate HF Endpoint subscription fee; the conventional Spaces paid-plan requirement is documented separately.

## Review

Independent cleanup review verified every retained file's size/hash, absence of all intended deletion targets, JSON/JSONL validity, both completed catalog entries and full detail loading, current documentation references and the package fingerprint. Its process-liveness concern was resolved by checking the listener's actual child process and loading the tracker in the browser.

Independent GPU/architecture review verified KV calculations, hardware ranges, schema-valid configuration and cost arithmetic. Its only wording correction distinguished `commit` actions from communication; the report now uses exact phase labels and states that only OC sends a message during commitment. It also requested explicit preference for 96GB over a marginal 80GB allocation for three distinct 32B Q4 models; this is included. No blocking findings remain. No cloud setup or concurrency defaults were changed.
