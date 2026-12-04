# Task 033 — S1 finite-choice participants

The commands below apply to the [historical C4 study source](https://github.com/moses-b-alexander/cincog/blob/5f274600cf552b968d24f8942e3ac6c51dc0234e/prototypes/framework_lab/studies/distribution.py). The [December publication guide](../../examples/c4/2026-12-01/README.md) has the current reproduction commands.

The requested adapter is implemented on local feature branch `codex/s1-choice-adapter`, tested code commit `5f27460`, based on `ba23d7d`. The B staging and 0.1 review baseline remains `codex/agent-authored-pilots`. [Author guide and commands](https://github.com/moses-b-alexander/cincog/blob/5f274600cf552b968d24f8942e3ac6c51dc0234e/prototypes/framework_lab/framework_lab/objects/AUTHOR.md#use-a-jev-system-one-participant) · [Implementation](https://github.com/moses-b-alexander/cincog/blob/5f274600cf552b968d24f8942e3ac6c51dc0234e/prototypes/framework_lab/framework_lab/jev.py)

## Implementation report

B accepts the same `View`, `Decision` and `Form` objects and admits the same typed actions. Jev receives the role, observation, objective, instruction and a menu of finite legal forms. The model response provides an option, its full distribution and confidence. The adapter maps the selected option back to the existing action/arguments contract. Both maximum-probability selection and locally seeded sampling are supported. The provider's original reply is preserved separately from the translated action. Input or sampling differences between Ollama and Jev remain part of the participant specification. [Provider protocol](https://docs.typesafe.ai/primitives/choice)

The installed baseline CLI accepts `objects C2` and `objects C4` with `--jev MODEL`. The four-arm C4 study's `plan`, `run` and `check` commands support Jev. Each clue has eight assigned decisions. The summary reports selected words and mean probability for every word, with the contributing-vector denominator. An optional host legality predicate can still reject an individually valid Jev choice. An open-ended message form cannot be enumerated for this adapter.

From `prototypes/framework_lab`, the following checks were executed:

```console
python -B -m unittest discover -q
python -B replay_live.py evidence/local-smoke.zip
python -B qualify.py ../../examples/json_agents/evidence/records.zip
python -B -m studies.distribution check --output ../../.cache/lab032-pack-replay/c4
python -B -m studies.distribution plan --jev jev-1.14.0
```

All 43 tests passed, including eight Jev tests. They cover the published Choice example, request URL and authorization-header placement, strict response validation, B's legality and retry boundary, transport failure, seed-controlled sampling, tampering, and partial assignment accounting. The 32-assignment C4 exercise used synthetic wire replies. The prior Ollama checks replayed 60 baseline decisions and all 64 distribution-study decisions. The older qualification replay passed for 250 decisions per candidate.

The wheel was built with `pip wheel --no-index --no-deps --no-build-isolation` on a temporary copy of the package and installed without dependencies into a fresh environment. From outside the source package, the installed CLI exposed the new provider flag, an isolated Python client ran the baseline C4 object workflow against deterministic receipts, and the installed adapter reconstructed all 32 saved synthetic four-arm decisions. Local synthetic examples are labeled as fixtures.

## Review status

The documented HTTP contract and offline behavior were checked. This workspace had no `TYPESAFE_API_KEY`. Hosted authentication, acceptance of the actual 64-option request and live Jev response distributions remain unverified. The separate team review requested for the 0.1 baseline is deferred as directed by the researcher.
