# Cincog research and release handoff

## Participant scope for 0.1

The 0.1 candidate is B's Python object API with the C2 and C4 workflows. For finite-choice probability experiments, the researcher's November 23 decision is to keep the local Ollama `/v1/systemone` adapter. It records the probability for every option, the provider's reported choice, and the action the study selected. Use the native implementation from `codex/c4-ollama-s1-sweep` for the release review. The earlier hosted prototype and its dated review are historical. [Native participant guide](../prototypes/framework_lab/framework_lab/objects/AUTHOR.md#use-a-native-ollama-decision-participant) · [Local C4 study](research/c4-native-choice.md)

## What a researcher should be able to do in 0.1

From a fresh installation, run `python -m studies.c2` or `python -m studies.c4`. Inspect the resolved experiment before spending compute. Register a new `studies.<name>` through the same public interface, run a control and an alternate, and reconstruct a result using the configuration and evidence from that run. These are acceptance criteria for the scheduled work on November 24. The current guide describes the entry points available today.

| In the editable study configuration | In the saved run |
|---|---|
| Study name, importable workflow, experiment version, control and intervention, state, objective and horizon | Which study and interventions ran, resolved defaults, assignments, complete or missing outcomes |
| Agent roles, what each may observe, model and provider, prompt or instruction, exposed settings and seeds | Actual authorized requests, requested and returned model IDs where available, response evidence and reasons for failures |
| Action and tool names, typed arguments, how legal choices depend on state, retry and effect rules | Offered legal choices, attempts, accepted command, resulting state and measurement |
| Outcome of interest and intended comparison | Results with denominators, an inspectable link from a result to a trial, and an offline replay command |

The registry should feel like a W&B run configuration: the researcher can inspect what they set, what defaults resolved, and which run produced a number. Use a local configuration and portable records; an external tracking account is optional. A user's module owns game mechanics. Agent credentials stay in the environment. Preserve prior C2/C4 meanings and replayable records while cleaning up entry points.

## Review questions

Today's limited review concerns the S1 adapter boundary. Tomorrow's wider review includes fresh social-science users and fresh software engineers. Ask researchers from survey research, behavioral psychology and experimental economics to specify an estimand, author or vary a study, and reproduce one displayed result. Ask engineers to check installation, the registry and public API, provider substitution, record compatibility and whether experiments can extend the package without modifying its core.

Have each reviewer report independently before mixing groups. Draw mixed small committees with a recorded seed, exchange specific implementation and research challenges, and retest disputed claims. The top-level reviewer should report which findings changed the code or the interpretation, where groups disagreed, and what remains open. Human recruitment and synthetic agent review are different sources of evidence.

## After 0.1

- **Interactive authoring.** Put the experiment, actions, objectives, agent settings, word bank and follow-up prompt on one editable preview. A researcher can refine a payoff or temperature before a run.
- **Interactive results.** Selecting an existing C4 word should reveal its evidence. Selecting an untested word should show the study change, start an explicit new run, and preserve the earlier comparison. Regression and clustering recipes operate on identified runs.
- **S1 research.** Compare reported mass across identical clues and menus. Check sensitivity to option order and repeated requests. Model-reported weights, selections made by a policy and human population frequencies answer different questions.
- **Controlled fine-tuning.** Revisit how to orchestrate matched training and held-out evaluation from one checkpoint. The reciprocal-partner treatment was a proposal.
- **Remote access.** Texting Dot did not reach the local checkout in the user's test. Access to the same chat and execution while the PC is off remain separate things to verify.

[Researcher's design decisions](research/design-decisions.md) · [Phi–Qwen and Phi–Granite pilots](tasks/032-agent-authored-pilots.md)
