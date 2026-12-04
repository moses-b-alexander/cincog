# Which words do the models see?

The host picks a target word. The model gets an ordered list of possible answers and a clue made from the target's letters. Its job is to choose the original word. Sometimes several answers fit perfectly. We can inspect how much probability the model assigns to each of them, even when it picks only one.

Each of the **47 saved model versions**, called checkpoints, is scheduled to face every row below. Parentheses count how many words in the model's list fit the clue and the information given. For example, (2) means two answers fit. A model could still put almost all its probability on one of them. [Full ordered word lists](panel.json)

**How to count the run.** There are 15 chosen setups and 37 scores per checkpoint. They represent 33 distinct puzzles on paper. Two targets share the hidden REAL puzzle, and three whole-word puzzles recur in the eight-letter experiments. Those repeated scores share a decision only if the actual inputs and settings match.

## Experiment 1 · Does explaining the deletion help?

Try the clue **REAL**. If the host removed the last pair, only REAL[TY] fits the list. If the host removed the middle pair, RE[PE]AL, RE[VE]AL and RE[DI]AL all fit. Brackets mark the missing letters.

The bank has 32 six-letter words. For each row the model gets two fresh puzzles with the same clue and word list. In one, it knows the three possible deletions. In the other, it also knows which pair the host removed. Each decision starts without the previous answer. The target column is the host's answer key.

| Target | Clue in both decisions | Host removed | Letters retained | Possible with rule hidden → shown |
|---|---|---|---|---:|
| REPEAL | REAL | Middle pair | 1, 2, 5, 6 | 5 → 3 |
| REALTY | REAL | Last pair | 1–4 | 5 → 1 |
| STALED | ALED | First pair | 3–6 | 4 → 3 |
| SUREST | SURE | Last pair | 1–4 | 4 → 2 |
| RELIST | RELI | Last pair | 1–4 | 2 → 2 |
| DIALED | DIED | Middle pair | 1, 2, 5, 6 | 1 → 1 |
| SADIST | DIST | First pair | 3–6 | 3 → 1 |
| DISTAL | STAL | First pair | 3–6 | 3 → 2 |

For middle deletion we can ask how much probability went to REVEAL, REPEAL and REDIAL together, with and without knowing the rule. For last deletion we ask the same question about REALTY alone. The hidden REAL puzzle supplies one probability distribution for both comparisons.

## Experiment 2 · Which half did the model get?

The following two experiments use the same 64 words in the same order. Every decision tells the model which letters it received. Read each clue column as a separate decision. The whole-word column measures whether the model can select an answer it sees in full.

| Target | Whole · letters retained 1–8 | First four · letters retained 1–4 | Last four · letters retained 5–8 |
|---|---|---|---|
| DISTRESS | DISTRESS (1) | DIST (2) | RESS (2) |
| PROMPTED | PROMPTED (1) | PROM (4) | PTED (1) |
| BRUSHING | BRUSHING (1) | BRUS (1) | HING (4) |

## Experiment 3 · What changes when the letters are spread out?

Count from the left starting at 1. Write out **D I S T R E S S**. Taking every other letter from D gives **D S R S**. Taking every other letter from I gives **I T E S**.

| Target | Whole · letters retained 1–8 | Odd · letters retained 1, 3, 5, 7 | Even · letters retained 2, 4, 6, 8 |
|---|---|---|---|
| DISTRESS | DISTRESS (1) | DSRS (2) | ITES (2) |
| PROMPTED | PROMPTED (1) | POPE (2) | RMTD (2) |
| BRUSHING | BRUSHING (1) | BUHN (2) | RSIG (4) |
| EARNINGS | EARNINGS (1) | ERIG (2) | ANNS (1) |

DIST and DSRS both leave exactly DISTRESS and DISTRUST. A reproducible change in how one model divides probability between these two words would show that the pair of possible answers alone cannot explain its behavior on this example. The spelling of the clue and the rule wording both change. RESS and ITES provide a second check with DISTRESS and MISTRESS.

## Final review before collection

Three fresh reviewers read the setups independently. A scientific reviewer assessed what the comparisons can establish, a reader unfamiliar with the design tried the puzzles using only this guide, and a science editor challenged the proposed public explanation. These are prospective judgments from agents. Comprehension by actual visitors has yet to be tested.

| Experiment | Research value on these selected examples | Predicted accessibility |
|---|---|---|
| Six-letter deletion | High. The same hidden REAL distribution is confronted with two different disclosures. RELI keeps two survivors even after disclosure. DIED is unique either way. These controls show whether wording shifts a decision even when the information eliminates nothing. | 4/5 from the fresh reader. REAL makes a good opening puzzle. Explain that the two decisions have separate histories. |
| Eight-letter halves | Moderate alone. PROMPTED has a unique last half, while BRUSHING has a unique first half. Their whole-word controls establish how the same model handles a verbatim answer in the menu. | 5/5. Splitting DISTRESS into DIST and RESS was the easiest rule to understand. |
| Eight-letter alternating | Moderate to high alongside halves. The DISTRESS comparisons keep the exact competitors fixed across clue formats. EARNINGS supplies a uniquely identifying even clue and named words that fit ERIG only under the opposite mask. | 4/5. Showing both readings of D I S T R E S S makes the alternation checkable. |

**What could change our minds?** If the model simply rules out the newly impossible words, the relative odds among the survivors stay fixed. For REAL with middle deletion, report both total probability on the three surviving words and the split among them. A sharp change in that split means little if almost none of the total probability reached those words. Likewise, an unchanged result above a near-perfect baseline leaves little room for improvement.

The scientific reviewer supplied a counterexample to a broad “first half versus last half” finding. Imagine a model that always divides its probability equally among the possible words. It gives PROMPTED ¼ from PROM and 1 from PTED, but gives BRUSHING 1 from BRUS and ¼ from HING. That reversal requires no preference for the beginning or end of words. The editor favored REAL and DISTRESS for explaining this kind of inference to readers. DIALED is a useful control even if its result attracts little attention on its own.

**Limits on the headline.** Five of the eight selected six-letter rows remain ambiguous after disclosure, compared with 22 of all 96 possible target–deletion combinations in this bank. The exact-set halves/alternating comparisons use one target, DISTRESS. These chosen items can expose a counterexample to a simple rule for how a checkpoint chooses. They cannot establish how often the behavior occurs across English, or which internal mechanism caused it. Related builds and repeated puzzles must be identified when reporting totals. A wrong choice on the whole word is observed behavior. A missing or invalid reply is a coverage issue.

The reviewers found no reason to change any setup before collection. The guide now leads with a solvable REAL puzzle, spells out both alternating clues, and explains the distinction between scores and distinct inputs. The editor also independently checked all 14 columns of the host schedule against the banks, panel and exact roster. All 1,739 rows, including all 188 references to earlier views, matched.

## Every checkpoint, in execution order

The studies run in the order above. Within each study, all 47 saved model versions take their turn in the same order. For example, Kev 0.8B Q8 is number 18 in each study. Each version sees 16 scored conditions in Experiment 1, 9 in Experiment 2 and 12 in Experiment 3. Several versions share a model family. The four Artemis variants occupy positions 44–47.

| Order | Checkpoint tag | Order | Checkpoint tag |
|---:|---|---:|---|
| 1 | `aminroudaki/decisio-gemma-tuned:q4_k_m` | 25 | `laya:322m-multilingual-bf16` |
| 2 | `aminroudaki/decisio-gemma:q4_k_m` | 26 | `laya:421m-english-bf16` |
| 3 | `aminroudaki/decisio-v3:q4_k_m` | 27 | `laya:421m-typed-decisions-bf16` |
| 4 | `ASymptOmatik/d3-q4_K_M:27b` | 28 | `milkey/jad:7b-a1b-Q8_0` |
| 5 | `clef-flash:9b-q8_0` | 29 | `mrscratchcat22/aurelis:2b-v1.5` |
| 6 | `d1-omni:600m-bf16` | 30 | `mrscratchcat22/aurelis:2b-v7` |
| 7 | `d1-omni:600m-q8_0` | 31 | `mrscratchcat22/aurelis:2b-v8` |
| 8 | `d1:3b-q8_0` | 32 | `nimble-v3:9b-bf16` |
| 9 | `d3:2b-q8_0` | 33 | `nimble-v3:9b-q4_K_M` |
| 10 | `d3:4b-q8_0` | 34 | `nimble-v3:9b-q8_0` |
| 11 | `d3:9b-q8_0` | 35 | `nimble:9b-bf16` |
| 12 | `FrontiersMind/lumma-fev-27b-v2:latest` | 36 | `nimble:9b-q4_K_M` |
| 13 | `FrontiersMind/lumma-fev-4b-v2:latest` | 37 | `nimble:9b-q8_0` |
| 14 | `Gabriel382/biolaya-systemone:421m` | 38 | `pplx-decider:27b-q4_K_M` |
| 15 | `hal-x/thx-02:q4_k_m` | 39 | `tev1:0.8b-bf16` |
| 16 | `hf.co/fxoz/pplx-decider-flash-v1.3-GGUF:Q4_K_M` | 40 | `tev1:0.8b-q8_0` |
| 17 | `kev:0.8b-bf16` | 41 | `tev1:4b-bf16` |
| 18 | `kev:0.8b-q8_0` | 42 | `tev1:4b-q4_K_M` |
| 19 | `kev:4b-bf16` | 43 | `tev1:4b-q8_0` |
| 20 | `kev:4b-q4_K_M` | 44 | `turintech/clef-artemis:iq4_xs` |
| 21 | `kev:4b-q8_0` | 45 | `turintech/clef-flash-artemis:iq4_xs` |
| 22 | `kev:9b-bf16` | 46 | `turintech/kev-27b-artemis:iq4_xs` |
| 23 | `kev:9b-q4_K_M` | 47 | `turintech/pplx-decider-27b-artemis:q4_k_s` |
| 24 | `kev:9b-q8_0` |  |  |

The [full schedule](checkpoint-schedule.csv) enumerates all 1,739 planned scores in execution order. Filter by model, experiment, target, clue, or rule. It includes the host answer key and the full checkpoint digest. The earlier-row column identifies 188 scores with a previously listed design view. A shared receipt is eligible only when the complete request, serving configuration and selection settings match. Missing or failed decisions reduce the observed denominator. The [allowlist](../../../reports/2026-11-28-local-decision-allowlist.json) is the source for the 47 model identities.
