# C4 closeout · December 4, 2026

The [December 1 reproduction guide](../../examples/c4/2026-12-01/README.md) covers offline verification and fresh Windows collection. Private `main` received the [December freeze](https://github.com/moses-b-alexander/cincog/commit/0e19245e98b3681aee4d17c578e91c1dd9573649) followed by the [November retirement](https://github.com/moses-b-alexander/cincog/commit/cca1f72deaaa8205215ab0813cb933452ae419f5). The [publication index](../../examples/c4/publication.json) lists both completed run IDs.

## Implementation report

The SHA-256 index covers the twelve original panel files, both Kev scripts and the three public evidence archives. The Kev collection wrapper matches the executed copy identified by the run manifest. The two framework adapter files have explicit CRLF checkout rules because the historical starter checks their on-disk bytes.

The retirement removed the superseded pilot, migration comparison, planning material, standalone prototypes and reports from the active tree. The older source and results are recoverable at [the last revision before the freeze](https://github.com/moses-b-alexander/cincog/tree/3b668d826b28b70ab67d4bcc6d3c9378ed91209d). The released C4 command and mixed C2/C4 proof and replay inputs have current callers. Three study modules and an evidence verifier moved under the framework’s test fixtures to preserve coverage. The rare-bank comparison remains a research follow-up.

## Verification and independent review

The checks below used Python 3.12.7. The retirement candidate had Git tree `3549bb17cb7b5ac8eb9a0518a60c26bc552a87cd` before adding this report.

- `python -I -B examples/c4/2026-12-01/verify.py --replay` passed from fresh clones of both the freeze and the retirement commit with `core.autocrlf=false`. With sockets blocked, all six rebuilt panel exports matched the publication. The panel admitted 1,739 conditions from 1,551 native replies with an empty redo queue. The separate Kev replay matched all three decisions.
- On the retirement candidate, an independent reviewer rendered all 1,739 scheduled requests using the frozen collector and compared each with the raw request for its recorded source row. All matched. With the service and tracker simulated, the fresh collection command checked the 47 bindings, opened offline tracking and wrote the exact first request. This exercises live startup up to the transport boundary.
- The framework lab’s `unittest` discovery passed all 75 tests with sockets blocked. The first discovery after relocation exposed an old verifier import. Moving that verifier alongside its test fixture fixed it. The released `python -m studies.c4 run` and `replay` commands passed on a temporary scripted record.
- In `prototypes/framework_lab`, `python -B replay_live.py evidence/local-smoke.zip` replayed 60 decisions. `python -B qualify.py ../../examples/json_agents/evidence/records.zip` reproduced 125 C2 and 125 C4 decisions in each of three framework implementations. Both checks ran with sockets blocked.
- Independent review checked source bytes, archive digests, dependencies and documentation links. The final dependency list retains the original collector referenced by the December starter and the five files used by the mixed-study replay and proof.

### Documentation and JSON audit

The follow-up pass covered 62 Markdown files and 26 JSON files, including the new publication index. All JSON files and five Markdown JSON examples parsed with duplicate-key and nonfinite-number checks. Local file links, linked headings and pinned Git references resolved. The index’s run IDs and counts matched the publication archives. Offline replay again matched all six panel exports and all three Kev decisions.
