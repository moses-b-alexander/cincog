# Cincog research and release handoff

**26 November 2026.** The 0.1 participant scope, acceptance criteria and review questions below record the November 24 release, which shipped. The [November 26 continuation](handoffs/2026-11-26-codex-continuation.md) records the presentation plan at the time. For the published Missing Letters studies and current C2 and C3 work, see the [project handoff](../HANDOFF.md). Research follow-ups begin under “System One experiments after the baseline.”

## Participant scope for 0.1

The 0.1 candidate is B's Python object API with the C2 and C4 workflows. For finite-choice probability experiments, the researcher's November 23 decision is to keep the local Ollama `/v1/systemone` adapter. It records the probability for every option, the provider's reported choice, and the action the study selected. Use the native implementation from `codex/c4-ollama-s1-sweep` for the release review. The earlier hosted prototype and its dated review are historical. [Native participant guide](../prototypes/framework_lab/framework_lab/objects/AUTHOR.md#use-a-native-ollama-decision-participant) · [Local C4 study](research/c4-native-choice.md)

## What a researcher should be able to do in 0.1

From a fresh installation, run `python -m studies.c2` or `python -m studies.c4`. Inspect the resolved experiment before spending compute. Register a new `studies.<name>` through the same public interface, run a control and an alternate, and reconstruct a result using the configuration and evidence from that run. The [registered study guide](registered-studies.md) describes these entry points.

| In the editable study configuration | In the saved run |
|---|---|
| Study name, importable workflow, experiment version, control and intervention, state, objective and horizon | Which study and interventions ran, resolved defaults, assignments, complete or missing outcomes |
| Agent roles, what each may observe, model and provider, prompt or instruction, exposed settings and seeds | Actual authorized requests, requested and returned model IDs where available, response evidence and reasons for failures |
| Action and tool names, typed arguments, how legal choices depend on state, retry and effect rules | Offered legal choices, attempts, accepted command, resulting state and measurement |
| Outcome of interest and intended comparison | Results with denominators, an inspectable link from a result to a trial, and an offline replay command |

The registry should feel like a W&B run configuration: the researcher can inspect what they set, what defaults resolved, and which run produced a number. Use a local configuration and portable records; an external tracking account is optional. A user's module owns game mechanics. Agent credentials stay in the environment. Preserve prior C2/C4 meanings and replayable records while cleaning up entry points.

## Review questions

The November 24 release review and targeted authoring review tested these questions with independent simulated researchers and software engineers. They authored an external study, changed its intervention, reconstructed paired outcomes from raw forecasts and tested whether a hidden outcome could leak despite successful replay. The [release report](tasks/038-registered-studies-release.md) records the fixed defects and what each committee could establish. A usability study with human researchers remains open.

Have each reviewer report independently before mixing groups. Draw mixed small committees with a recorded seed, exchange specific implementation and research challenges, and retest disputed claims. The top-level reviewer should report which findings changed the code or the interpretation, where groups disagreed, and what remains open. Human recruitment and synthetic agent review are different sources of evidence.

## System One experiments after the baseline

System One models are the current research focus. Consider a traditional agent for these experiments only if its native interface exposes predictions directly, such as probabilities or log probabilities for candidate tokens or actions, without requiring retrieval-augmented generation (RAG), low-rank adaptation (LoRA), or similar machinery.

In C4, 1,000 target draws × three delivery rules × five checkpoints produced 15,000 real decisions. At each of the 520 distinct checkpoint/input combinations, all repeats returned exactly the same 64 weights. One native call per distinct combination would reproduce the vector-based estimates for this run when joined back to the original assignment counts. One random action cannot recover its underlying distribution. Many independent draws may still be useful for realized trajectories, rare outcomes or a stochastic participant. [Baseline and replay evidence](research/c4-native-choice.md)

1. **Hold the vector fixed.** Rescore compatible-word mass, compare maximum-probability selection with sampling, or compute expected one-step utility as the sum of each action's probability times its payoff. For a prior over hidden targets, weight these conditional estimates by the intended target frequencies. Keep simulated draws labeled as such. In a sequential game a different action can lead to an unseen observation, which needs its own evaluation. If an objective or payoff is shown to the participant, changing that text is an input intervention.
2. **Change one visible feature at a time.** Start with the same checkpoints, targets, clues, menu and semantic objective. Pair the baseline with an equivalent paraphrase or a change to *delivered* formatting. Record exactly what was sent, including punctuation and field structure. Changing only how saved results are displayed is an offline comparison. For menu order, counterbalance several permutations across matched clues and compare probabilities using word identity after reordering.
3. **Treat the word bank as its own intervention.** Add or remove plausible distractors while holding target words and clues fixed. Report mass on the shared words and on alternatives introduced or removed. A word omitted from a menu was unavailable. Raw KL can be infinite on differing supports. Report full-menu changes and, if relevant, a separately labeled comparison conditioned on shared support.
4. **Check the assumption economically.** Record the checkpoint digest, quantization, runtime version and settings, actual request and ordered menu. Repeat selected identical inputs within each condition and after a restart or version change. If the vectors vary materially, use repeats to measure that variation. Report the number of unique stimuli, native calls, repeat checks and downstream samples separately. Cache reuse is a proposed study option and must be visible in the run record.

An initial comparison can use paired changes in probability mass on compatible words, full-vector total variation or Jensen–Shannon divergence, and a breakdown by clue ambiguity. With the bank and target schedule fixed, repeated calls on the same input provide a stability check. Generalization to other games, words or human behavior requires additional stimuli or independent evidence.

## After 0.1

- **Let B choose the clue.** In the C4 baseline, the experimenter fixes how A's word reaches C. B has no decision, so the effective interaction is A → C. Investigate giving B a native System One choice of which characters to keep. For `firewood`, the first half gives `fire`, the second half gives `wood`, and alternating characters starting with the first give `frwo`. Leave room to try other rules. Compare B's choices with experimenter-assigned rules on the same target words and word bank. Record which rule B chose, the clue C saw, and the probability C assigned to A's word. Decide whether C also sees the rule name.
- **What survives a language or script round trip?** Explore transliterating an English word into another script and back into Latin script. Look for cases where two spellings collapse to the same intermediate form and the return spelling is ambiguous. Explore meaning separately by translating the word into another language and back into English, where a synonym or a different sense may return. Keep the intermediate and returned forms so we can compare exact word recovery with preservation of meaning.
- **Measure the word preference behind `firework`.** Pair a no-clue baseline with the matched prefixes `fire`, `foot` and `hand`. Each has both a `-ball` and a `-work` candidate in the existing bank. Counterbalance menu order and conventional-model code assignments. The saved `fire` results vary by checkpoint; this proposed comparison asks how much the clue changes the relative odds. [Five-checkpoint results](research/c4-native-choice.md)
- **Score every legal action as menus grow.** Start with the same 25 C2 commands on D3 4B and test a physical batch of 2,048. The 1,025-token input fit the 4,096-token context but exceeded the original 512-token batch. For each backend, record which limit was reached and verify that every legal command has a score. The plan covers memory and quantization, context and native head limits, and scoring all conventional action codes when a provider returns only its top tokens. Apply top-K or cumulative displays after scoring. Record a hierarchical choice or changed menu as a separate experiment. [Action limits, remedies and checks](proposals/provider-portability.md#preserve-every-action)
- **Interactive authoring.** Put the experiment, actions, objectives, agent settings, word bank and follow-up prompt on one editable preview. A researcher can refine a payoff or temperature before a run.
- **Interactive results.** Selecting an existing C4 word should reveal its evidence. Selecting an untested word should show the study change, start an explicit new run, and preserve the earlier comparison. Regression and clustering recipes operate on identified runs.
- **Controlled fine-tuning.** Revisit how to orchestrate matched training and held-out evaluation from one checkpoint. The reciprocal-partner treatment was a proposal.
- **Remote access.** Texting Dot did not reach the local checkout in the user's test. Access to the same chat and execution while the PC is off remain separate things to verify.

[Researcher's design decisions](research/design-decisions.md) · [Phi–Qwen and Phi–Granite pilots](tasks/032-agent-authored-pilots.md)
