# Model controls and interpretation

## Three separate roles

| Role | Setting | Current behavior |
|---|---|---|
| External controller/orchestrator | Model selection in Codex, or OpenClaw `/model` | This chat is Codex. Cincog's phase scheduler is ordinary Python, not an evaluator model. A plan cannot change this chat's model. |
| Plaintext plan author | CLI `propose --author-model MODEL`; MCP `experiment_propose(author_model=MODEL)`; Python `propose_plan(..., client=...)` | Without an override, uses the base plan's `agents.model`, with separate 8192 context / 1536 output / temperature 0 settings. |
| Simulated participants | `agents.model` in `examples/c2/rolling-plan.json` or your saved plan; `stochastic-plan.json` remains the finite two-cycle example | One shared local model/client across roles and configurations. Context, output, temperature and history settings are adjacent. Per-role models are possible through a Python `BatchExperiment.policy_factory`, but are not JSON-plan fields yet. |

Implementation: `src/cincog/__main__.py` (`--author-model`), `src/cincog/mcp.py` (`experiment_propose`), and `src/cincog/authoring.py` (`propose_plan`, `execute_plan`). Each call inspector shows the actual model/options sent.

Edit `agents.model` in a new copy of the plan, retaining its provider/concurrency fields. The model must already be installed. If editing a wrapped authored plan, freeze the revision:

```powershell
.\.venv\Scripts\python.exe -m cincog freeze runs/edited-plan.json --output runs/revised-plan.json
```

Select a different author without changing participants:

```powershell
.\.venv\Scripts\python.exe -m cincog propose --prompt-file examples/c2/stochastic-request.txt --author-model YOUR_INSTALLED_OLLAMA_MODEL --output runs/new-plan.json
```

The current adapter accepts only loopback Ollama endpoints. Running the experiment beside Ollama on a cloud machine fits this contract. Hosted endpoints require an adapter or deliberate local tunnel. The tracker is a loopback researcher tool; cloud access still needs a tunnel or authenticated hosting.

## Claude Code

Claude Code was **not used in these implementation/review iterations**. Work used Codex, its delegated reviewers and local Ollama participants. `CLAUDE.md` remains an optional handoff entry point; the unused launcher was removed during task 010 cleanup. A larger Codex subscription does not itself improve Ollama participants. See [cloud options](cloud-options.md) for GPU hosting and model-serving choices.

## Text and privacy

`Communication.content` is a string; C2 caps it at 512 Unicode codepoints. Prose, JSON-in-text, numbers, symbols and coded conventions are possible. Typed vectors, audio/images and latent communication channels are not implemented. The string contract does not enforce English or human intelligibility.

There are addressed channels and actor-scoped observations/private cards. There is no reward or evaluator that encourages hiding meaning from a human. Transport, recipient visibility and an incentive to conceal meaning are separate choices.

## What looked weak

The saved batch has eight reports. Six explicitly report yardage and all six match the outcome within their stated decimal precision; two give no number. Both coordinators received the exact current yards. A defensive reward is negative yards, while public yardage/feedback is positive. The post-experiment page shows both.

Claims of effectiveness, disrupted rhythm and limited deep-ball opportunities are not validated by those numbers. The latter concepts are not measured by this case. These are unverified explanations, not evidence of intentional deception.

Model weakness is plausible but not isolated here: each coordinator has one legal card, QB has two choices, output is capped at 192 tokens, context at 4096, retained conversation history at one turn, and `think=false`. Prompts request concise messages. Larger models cannot create strategic options absent from the case.

A useful next comparison varies model capability and task richness separately. Ask reports for observed facts, evidence IDs, uncertain interpretations and alternatives, then audit against actual inputs. Forcing truthful copying inside the simulation would itself change the experiment and could suppress communication behavior under study.

## Next milestones

1. Check live tracking with the next actual agent run.
2. Finalize the numeric contract: declared distribution, realized sample, reward/evaluator mapping, units, clipping versus truncation, sample identity and coupling of paired branches. Distribution and sampling are complementary layers.
3. Select cloud/model bindings and preserve records independently of ephemeral compute.
4. Build an invented C3 coding case: user-specified task/repository, isolated workspaces, bounded tools, phase checkpoints, test/diff evidence and user-owned success criteria. Keep generic phase/communication/tracking machinery separate from case code.

These milestones are next work; cloud hosting and C3 are not implemented yet.
