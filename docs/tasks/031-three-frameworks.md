# Task 031 — Three clean-room coordination frameworks

## User decision

Compare three executable designs with different levels of experiment-specific code, using the published C4 word and fixed-personnel C2 quarterback experiments as behavioral references. The user may select any candidate for further development. See the [comparison, class diagrams and author walkthrough](../../prototypes/framework_lab/README.md) and the [self-contained design brief](../../prototypes/framework_lab/DESIGN.md).

## Implementation report

**Implementation tested:** local branch `codex/framework-three-prototypes`, code revision `24b02973cea95a2704a4950d54eb12dff344b771`, based on `1c656444b327f4a300e974ff19463df5e36e79b7`. The branch carries the three candidates in one separately installable Python package. The existing Cincog runtime was left in place. The earlier working-tree handoff and task 030 audit were outside the implementation commit.

Three independent software-engineer agents received a newly written behavioral brief before implementation. Their inputs specified observable facts, domain mathematics, the fixture API and a common comparison adapter. They worked in separate staging directories, without the prior implementation or each other's code as a design template. One integrator wrote the repository files. Shared inputs are the 64 published words and the public numerical rules. The new yardage implementation uses integer minimum-cost grid transport and an independent keyed shock generator. Historical replay feeds the original exogenous shocks into the new physics. The three decision boundaries, workflow engines and executions were written independently. None imports the legacy Cincog code or another candidate.

Three additional agents served as **simulated** research users. They supplied requirements before implementation, exercised the resulting APIs and joined small design discussions. The statistician specified matched assignment units and failure denominators, the researcher specified observation and extension tests, and the economist distinguished incentives, scoring and delivered feedback. No humans were recruited and no outside reviewers were contacted.

### Reference scope and results

| Check | Observation |
|---|---|
| Published cases | Each candidate replayed all 25 paired blocks, 125 C4 decisions and 125 C2 decisions. This is 250 historical inputs exercised three ways. Calibration and free episodes were separate. Reconstructed observations, objective dictionaries, admissions, delivered fragments, physical moves, yards and scores matched. Floats use absolute tolerance `1e-12`. |
| Agent evidence | The legacy raw assistant text and shocks were replayed. Prompt wording, response schemas and transport implementation were independently authored. Live model outputs are separately available. |
| Schema and host admission | On four rosters per candidate, all 324 integer endpoint pairs agreed between JSON Schema, host admission and an independent legality predicate. Four explicit holds were schema-valid on each candidate. Workload tests also cover fractional/boolean cell representations, duplicate keys, illegal moves, extra fields, failed decisions and valid unwanted answers. |
| Physics and objectives | 200 generated fixed-personnel roster pairs agreed exactly with a second optimal assignment calculation for the joint transport distance. An injected five-play sequence of `[0,0,0,0,10]` scored 0.5 for its two windows, including the exact-ten threshold. |
| Information | Each candidate gave identical complete first/second attempts for a fixed QB public view under two different private defenses. The C4 receiver likewise received identical requests for `firework` and `firewood` when it saw `fire`. The fourth-arm study delivered an empty string as a real message. |
| Package and public API | Built the wheel offline, verified both recipe JSON resources and the word bank in it, installed it without dependencies in a fresh environment, and ran all six CLI combinations from an external working directory. All six completed four free decisions. The external four-arm and economic study scripts also ran against the installed wheel. |
| Fresh local inference | Two local models, one five-decision trial per case and implementation, including calibration. The archive contains 12 trials with a shared decoding seed, temperature zero and raw Ollama requests/responses. See the results below. |

The prototypes implement the model-facing QB decision and physical consequences of the fixed personnel commitments. The coach and coordinator decisions in this baseline are fixed inputs. The prototypes omit separate scripted coach-message and coordinator-event ledgers. There is no claim of equivalence to all C2 variants. New shocks use a different sequence for a given seed. The comparison establishes the effect of a given configuration, accepted action and realized shock. Provider construction is stateless per call in the supplied Ollama adapter. An arbitrary author-supplied conversational provider may carry memory across participants.

### Small elephant–goldfish committees

We followed the role and context separation in [Google's elephant–goldfish model](https://github.com/google/elephant-goldfish-model). Each elephant was the engineer who knew the design decisions. Each goldfish was a different fresh agent given only the self-contained design, relevant source and public API. Each reported a reproducible challenge to both the engineer and the integrator. The engineers answered and revised the candidates. The goldfish returned independently to the revised source for retesting. Research users subsequently discussed the implications with each engineer. This was an adapted small-group review of prototypes, conducted using fresh agent contexts. The formal plugin was not invoked. Selection and approval belong to the user.

| Group | Challenge and resolution | Research-user discussion |
|---|---|---|
| A · Scripted | Opposite hidden defenses could yield identical complete traces on clipped high shocks; total provider failure could also erase the treatment. The API now retains resolved private settings even with zero plays. Goldfish retested accepted and exhausted runs. Integer spelling was made explicit; standard JSON Schema alone accepts some numerically equivalent decimal spellings. A stateful provider could guess all three words by remembering the sender; the guide identifies this trust boundary. | The statistician found two deliberately censored episodes among 12 assigned pairs. Comparing ten survivors to twelve controls manufactured a 0.624748-yard gain. The ten paired differences were zero. The group agreed that any future batch product needs a pre-dispatch assignment manifest to detect never-started trials. |
| B · Objects | On first-call service failure, hidden rosters were lost. The revision snapshots resolved private settings before the first decision. The goldfish verified opposite defenses remained distinct, the actual public requests were identical, and later caller mutation left the audit intact. | Researcher and engineer agreed the additional objects prevented no extra error on the four-arm example. Field/form reuse and a single-use decision ID on the effect path had separate unit-test evidence. Neither finding establishes strategic superiority. |
| C · Recipes | The reviewer constructed a circular loop result, a shadowed loop accumulator, and a malformed menu that accepted a reply violating its own schema. Scope checks, snapshots of previous rows, and catalog validation corrected them. The goldfish retested all three, including zero provider calls for malformed catalogs. | The economist reused the workflow and changed the operation constructing the QB question. A forced four-move trace yielded 30 gross yards and 18 net at a price of three. A newly instructed price-responsive policy held and earned 22 net. Researchers need to inspect records of delivered feedback separately from ex-post settlement. |

Integration checks also reject duplicate dynamic decision IDs before a second recipe dispatch and check object form/field names at construction. The external user's empty-string delivery exposed a truthiness assumption in the original recipe. The shipped recipe branches on sender availability. The [external study](https://github.com/moses-b-alexander/cincog/blob/3b668d826b28b70ab67d4bcc6d3c9378ed91209d/prototypes/framework_lab/studies/four_arm_study.py) preserves the test of this distinction across all three APIs.

### Live observations

The retained paired smoke design fixes world seed 91001, model seed 61101, temperature zero, context 8192 and output budget 128. The version of Ollama returned by the local service was 0.40.15. The selected local models were Qwen2.5 3B (`357c53fb659c`) and Granite 3.3 2B (`07bd1f170855`); the raw records preserve their complete digests. C4 assigned `firewood` before free choice and the three deliveries. C2 separately assigned a move from 0 to 4 before four free plays. No models were downloaded.

An exploratory four-play B connection check and a first two-model sweep exercised the adapter during development. The final sweep ran against the identified code revision. Inferential sample size is one trial per model, case and design per sweep. The original 25 historical blocks and the new local calls have different purposes. Pooling them would conflate replay and inference.

| Final sweep | First-attempt admissions | C4 assigned word | C2 assigned move |
|---|---:|---:|---:|
| A · Scripted | 20/20 | 2/2 | 2/2 |
| B · Objects | 20/20 | 2/2 | 1/2 |
| C · Recipes | 20/20 | 2/2 | 2/2 |

Granite returned `do_nothing` for B's assigned 0→4 move. The command was legal, the isolated calibration recorded a hold, and assignment match was false. The free episode still proceeded. The same miss appeared in the preliminary sweep with the same fixed seed. Each design has different prompt text and schema serialization, so these observations cannot identify the cause or establish a model-level error rate. All twelve final records replayed against the frozen code. Their archive SHA-256 is `594dd0c24680c3d854d834d045ac1f23fda26a9d627f44ba5322000d0c49df2f`.

### Selection considerations

My technical preference for the user's composable Python API is **B**. It gives the framework a reusable action contract and an optional single-use application boundary, while the author can express a fork or loop in ordinary Python. Its free C4 model-facing schema measured 962 compact UTF-8 bytes. A's complete-command catalog used 3,451 and C's used 3,479. On the default C2 board these measurements were 1,190, 1,597 and 1,625 bytes for B, A and C respectively. These are schema bytes, not token counts or reliability estimates.

A is a credible selection for programmer-led exploratory studies. It completed the same external extension with fewer concepts. C was preferred by the economist for swapping the incentive-bearing question operation and initially by the statistician for configuration and play numbering. A and B now retain private conditions on failure as well. C adds a new control language to learn and still depends on registered Python functions for novel mechanics. The object proposal does not dominate either alternative on the empirical tasks.

For any selection, the next research-facing boundary is assignment and provider isolation. These prototypes execute trials. The individual trial record cannot reconstruct a study's missing assignment manifest, and an API cannot erase the private memory of a caller-supplied provider. None formally proves prompt privacy, semantic correctness of custom effects, agent comprehension, or external exactly-once execution.

### Commands

These checks ran from `prototypes/framework_lab` in the [tested November checkout](https://github.com/moses-b-alexander/cincog/tree/24b02973cea95a2704a4950d54eb12dff344b771/prototypes/framework_lab). For the published C4 results, use the [December reproduction guide](../../examples/c4/2026-12-01/README.md).

```console
python -B -m unittest discover -q
python -B -m studies.four_arm_study
python -B -m studies.economic_checks
python -B qualify.py ../../examples/json_agents/evidence/records.zip
python -B replay_live.py evidence/local-smoke.zip
```

The 30 standard-library tests passed. All three normal and all three failure-path four-arm trials passed. The economic controls reproduced the numerical results above. The global schema checks used `jsonschema.Draft202012Validator`; the independent transport check used `scipy.optimize.linear_sum_assignment` on 200 seeded roster pairs. Neither library is a runtime dependency.

Packaging used `python -m pip wheel --no-index --no-deps --no-build-isolation` on a temporary copy, then `python -I -m pip install --no-index --no-deps <wheel>` in a fresh virtual environment. Each outside-package author script was executed using that environment's isolated Python. The two-model sweep invoked `python -B -m framework_lab <candidate> <case> --ollama <model> --config <fixture> --output <new-file>` for each combination. See [the raw local archive](../../prototypes/framework_lab/evidence/local-smoke.zip) and [historical replay script](../../prototypes/framework_lab/qualify.py).

The inherited repository suite, `python -B -m pytest -q tests -p no:cacheprovider` from the checkout root in its existing project environment, passed 136 tests with one skip and the existing PettingZoo actor-naming warning. The restricted-environment invocation stopped advancing at the subprocess tests and was interrupted once the suite completed with local subprocess and loopback access.

### Independent report check

The candidate B reviewer opened all four Objects records in the final archive and verified its reported SHA-256. All 20 decisions were admitted on their first attempt. Granite returned `{"action":"do_nothing","args":{}}` on the assigned 0→4 move. The record marks calibration false and contains all four subsequent free plays. The other three calibrations matched their assignments. In an independent failure-path run, the reviewer placed all six defenders in cell 0 or cell 8 and raised `ConnectionError` on the first provider call. Both episodes had identical decision records and zero plays. Each retained its own private defense after return, including after mutation of the caller’s input roster.
