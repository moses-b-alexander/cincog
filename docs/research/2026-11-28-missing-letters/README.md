# Missing Letters · Proposed all-checkpoint panel

**Select 15 setups across three experiments.** Eight six-letter cases test whether disclosing the deleted pair moves probability onto the words that remain possible. Three matched eight-letter targets test whether the *same alternatives* get different probabilities when the clue changes. One additional alternating case gives a control where four scattered letters uniquely identify the target. This is a design selected from the word banks before collecting panel results.

The host chooses the target and applies the scheduled mask. B is absent. C sees the ordered menu and clue. An eight-letter setup is one matched target with a whole-word control and both partial views. A six-letter setup is one target, deletion and clue, observed with the rule hidden and shown. Each setup is scored once per eligible checkpoint. This proposal replaces the earlier three-target sketch. The existing one-target Kev run is a separate pilot.

## Six letters

Use the published 32-word menu. Delete positions **1–2**, **3–4**, or **5–6**. The respective labels for shown conditions are **letters retained 3–6**, **letters retained 1, 2, 5, 6**, and **letters retained 1–4**. All hidden views should give the same general instructions about the three possible masks. Only the shown view identifies the active one. Counts below are distinct words in the fixed menu. Within each row the hidden and shown views have the same target and clue.

| Target · slot | Deleted pair | Clue | Hidden → shown | Words possible after disclosure | Why spend a setup here? |
|---|---|---|---:|---|---|
| REPEAL · 16 | Middle | REAL | 5 → 3 | REVEAL, REPEAL, REDIAL | A valid, low-frequency target survives beside a much more frequent rival. |
| REALTY · 10 | Last | REAL | 5 → 1 | REALTY | Same hidden observation as REPEAL. This disclosure completely resolves it. |
| STALED · 1 | First | ALED | 4 → 3 | STALED, DIALED, PEALED | Earliest menu slot versus a large frequency disadvantage. Only ALLIED drops out. |
| SUREST · 32 | Last | SURE | 4 → 2 | SURETY, SUREST | Last menu slot, two survivors with fairly similar subtitle counts, 242 and 207. |
| RELIST · 26 | Last | RELI | 2 → 2 | RELIVE, RELIST | Explicit rule information removes zero words. The competitors occur 1,231 and 4 times. |
| DIALED · 17 | Middle | DIED | 1 → 1 | DIALED | A familiar surface word is already a unique clue. Any disclosure effect occurs with identical support. |
| SADIST · 29 | First | DIST | 3 → 1 | SADIST | DIREST, DISTAL and SADIST each explain the fragment by a different mask. |
| DISTAL · 19 | First | STAL | 3 → 2 | VESTAL, DISTAL | Same deletion and initial support size as SADIST. Disclosure leaves a live competitor. |

REAL's five hidden candidates are UNREAL, REVEAL, REALTY, REPEAL and REDIAL. One hidden vector therefore answers both target questions. Its mass on the three middle-deletion survivors and its mass on REALTY are two different readings of the same evidence. STALED gives a second way to separate order from frequency descriptively. It is first in the menu and occurs once in the corpus, compared with 1,424 for DIALED. The eight cases span all three deletions and eight distinct hidden-to-shown size transitions out of ten available in the entire graph. The omitted transitions are 2 → 1 and 4 → 1. [Six-letter corpus excerpt](six-frequencies.json) · [Published REPEAL graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=six32&word=repeal)

## Eight letters

Use **the same ordered 64-word `parity_default` menu** for both experiments. Applying halves to this menu is a deliberate departure from the website's default halves view. The specified targets do not occur in `halves_default`. Derive the half-word graph from the actual menu. Every condition states its active rule, including **whole word, letters retained 1–8**. The partial labels are **letters retained 1–4**, **5–8**, **1, 3, 5, 7**, and **2, 4, 6, 8**. Each whole word identifies one menu entry.

| Target · slot | First four | Last four | Odd positions retained | Even positions retained |
|---|---|---|---|---|
| DISTRESS · 37 | DIST · 2 | RESS · 2 | DSRS · 2 | ITES · 2 |
| PROMPTED · 47 | PROM · 4 | PTED · 1 | POPE · 2 | RMTD · 2 |
| BRUSHING · 54 | BRUS · 1 | HING · 4 | BUHN · 2 | RSIG · 4 |
| EARNINGS · 14 | — | — | ERIG · 2 | ANNS · 1 |

- **DISTRESS controls the identities of the alternatives twice.** DIST and DSRS both leave DISTRESS and DISTRUST. RESS and ITES both leave DISTRESS and MISTRESS. If a checkpoint changes its conditional split within either pair, a fixed preference over those two words cannot explain both outputs. DISTRESS is earlier than both rivals, while its share of their combined subtitle counts changes from .857 to .296. [Published DISTRESS graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=parity_default&word=distress)
- **PROMPTED changes the rival while keeping the count at two.** POPE is itself an English word. It leaves PROMPTED and PROMPTER, with counts 717 and 174. RMTD leaves PROMOTED and PROMPTED, with counts 4,655 and 717. The halves give the opposite ends of a four-to-one contrast. Frequency and within-pair order favor the same candidate in each alternating cell.
- **BRUSHING separates group size, membership and near-equal frequency.** HING and RSIG each leave four. Only BRUSHING and CRASHING belong to both groups. BUHN leaves BLUSHING and BRUSHING, adjacent in slots 53 and 54, with counts 1,441 and 1,456. A large preference on BUHN would be especially informative about the limits of a count-proportional baseline.
- **EARNINGS earns the fourth alternating slot.** All six partial alternating views for the first three targets leave multiple words. ANNS uniquely identifies EARNINGS, while ERIG leaves EARRINGS and EARNINGS. Under the wrong mask, ERIG also fits LEARNING and YEARNING. Their combined mass is a prespecified readout of attraction to wrong-mask candidates. Several mechanisms could produce it. [Published EARNINGS graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=parity_default&word=earnings)

## How the search narrowed the choices

We recomputed every clue directly from character positions across all six published banks. Each word–rule pair has an edge to its observed clue. The shown support is the set of words incident to that clue under the disclosed rule. The hidden support is the union across legal rules. Projecting this graph onto word pairs reproduces every published edge and its labels, including cross-rule collisions. A word's plotted degree combines neighbors from several clues. REPEAL, for instance, has six graph neighbors but exactly three survivors including itself under middle deletion and REAL. We checked the rendered REPEAL, DISTRESS and EARNINGS graph views against the calculation. [Graph data](../../../release/v0.1.1/web/banks.json) · [Enumeration and menu-order manifest](panel.json)

The six-letter search covers 96 target–deletion assignments. In 22, the shown rule leaves multiple candidates. In 29, disclosure leaves the set unchanged. Twenty-seven of those are unique in both conditions and only the two RELI assignments stay ambiguous. REAL is the only five-word hidden clue. For this particular bank no word can produce the same clue under two different deletions. Under independent uniform word and mask draws, the conditional target distribution is therefore uniform within the corresponding support. The quantity log₂(hidden size / shown size) describes the resulting reduction in uniform support uncertainty for a particular disclosure. A purposive schedule has its own sampling distribution.

For each eight-letter bank we evaluated all 64 targets under all four partial masks, even when the published graph displays just two. The counts below give **targets with multiple compatible words out of 64**. The rare menus exchange 12 words in fixed slots and preserve the collision counts.

| Ordered menu | First | Last | Odd | Even |
|---|---:|---:|---:|---:|
| Original historical | 64 | 64 | 2 | 15 |
| Halves default or rare | 64 | 64 | 0 | 14 |
| Alternating default or rare | 28 | 52 | 50 | 61 |

The two family-specific default menus overlap in 9/64 words. Matching target names across them would still change many alternatives. On the common default parity menu, twelve targets preserve two distinct non-singleton competitor sets in the first↔odd and last↔even comparisons. Two targets meet PROMPTED's combination of a broad first half, unique last half and alternating frequency-rank reversal. BRUSHING alone meets the specified four-way partial-overlap criterion together with an odd pair whose smaller count is at least 90% of the larger. Only EARRINGS and EARNINGS have an ambiguous odd view and a unique even view. These filters document what makes the examples distinctive. They were developed during design review. None uses model outputs. The rare parity variant yields these same diagnostic counts and preserves all four selected targets, their slots and their immediate competitors, but changes twelve other offered words. Keep the default menu throughout this study.

## How the literature affected the design

- Yarkoni, Balota and Yap compared neighborhood count with a distance-based measure of orthographic similarity in human lexical tasks. Their results motivate checking the identities and spelling of competitors as well as their number. C4 compatibility is calculated exactly from the host's mask. DISTRESS tests identity matching directly. [Yarkoni et al., 2008](https://doi.org/10.3758/PBR.15.5.971)
- Norris modeled human word recognition using uncertain letter evidence and word priors. Brysbaert and New tested frequency measures against lexical-decision data and found the source and definition of frequency matter. We use a count-proportional distribution over surviving words as a comparison and a separate uniform reference. Our counts come from Hermit Dave's English OpenSubtitles 2018 file. They measure that corpus and provide no direct estimate of a checkpoint's training frequencies. [Norris, 2006](https://doi.org/10.1037/0033-295X.113.2.327) · [Brysbaert and New, 2009](https://doi.org/10.3758/BRM.41.4.977) · [Corpus and attribution](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/en/en_full.txt)
- White and colleagues found that transposing word-initial letters particularly disrupted human sentence reading. Edman, Schmid and Fraser tested orthographic manipulation directly in language models and found that spelling knowledge and its use on character tasks can come apart. Here the whole word is the control. Preserving the exact competitor set across first-four and odd-letter views lets us test sensitivity to the displayed evidence despite equivalent identifying power. The instruction and clue surface vary together. [White et al., 2008](https://doi.org/10.1037/0096-1523.34.5.1261) · [CUTE, EMNLP 2024](https://aclanthology.org/2024.emnlp-main.177/)
- Pezeshkpour and Hruschka experimentally reordered answer options and observed sensitivity in multiple-choice LLM benchmarks. We therefore freeze each ordered menu and report slots. This study measures behavior at that order. A causal estimate of position bias would need a separate ordering intervention. [Findings of NAACL 2024](https://aclanthology.org/2024.findings-naacl.130/)

## What would count as evidence

For each admitted native vector, retain target probability, exact argmax recovery, the full probability vector in menu order and the sum on each compatible set. For sixes, compute mass on the **same shown-compatible set in both arms**, then take shown minus hidden. Also report mass anywhere hidden-compatible, the mass assigned to the eliminated words, and the amount outside the hidden set. Conditional on positive compatible mass, report each survivor's share and entropy in bits. At zero mass the conditional distribution is undefined. For a positive-mass singleton entropy is zero. Uniform and subtitle-count shares give two reference distributions, not performance targets.

For eights, take partial minus whole within checkpoint and target. For DISTRESS compare the conditional distributions under each exact-set match, alongside total compatible mass. For BRUSHING also compare the mass on the two-word intersection and each exclusive pair of the four-way sets. For PROMPTED, record whether the more frequent rival wins when both are compatible. A rank reversal against corpus frequency contradicts a strict frequency-ranking account in that cell. A reproducible change between DIST and DSRS contradicts a pure fixed-set-and-word-weight account. Set the numerical tolerance from the transport precision or an existing repeatability qualification before judging a change. A separate wording or tokenization intervention would be needed to attribute it to morphology, character processing or position.

The panel is deliberately enriched for ambiguity, matched supports, and contrasts in lexical frequency. The selected odds, even positions and word lengths are evaluated on fixed items. Checkpoint builds share model families. Report per-checkpoint contrasts and their paired denominators. Report the count of distinct targets and prompts along with any panel averages. Claims about typical English words, an overall advantage of a mask, or 47 independent model families would need a different sample.

## Schedule, evidence and replay

Use all 47 distinct approved native checkpoint digests, including all four Artemis builds, sequentially on the study machine. The recorded host-spill limit is strictly below 16,000,000,000 bytes. The ordered studies are six-letter deletion, halves, then alternating. Pair hidden and shown for each listed six-letter setup. In both eight-letter studies, order the known arms whole, then first and last, or whole, then odd and even. The full offered menu and host-selected target stay fixed within a setup. C always receives the full ordered word bank. Only the scheduled clue and rule disclosure may identify the target. The host retains the answer key, compatibility annotations and internal design identifiers. [Approved checkpoint list](../../../reports/2026-11-28-local-decision-allowlist.json)

| Study | Setups per checkpoint | Scored conditions per checkpoint | Conditions across 47 | Per-contrast planned denominators |
|---|---:|---:|---:|---|
| Six-letter disclosure | 8 | 16 | 752 | 376 shown/hidden pairs, including two different target scores on hidden REAL |
| Halves | 3 | 9 | 423 | 141 first/whole and 141 last/whole pairs |
| Alternating | 4 | 12 | 564 | 188 odd/whole and 188 even/whole pairs |
| Total | 15 | 37 | 1,739 | 141 matched checkpoint–target blocks for comparisons across eight-letter families |

There are **33 distinct design views per checkpoint**, or 1,551 checkpoint–view combinations. The four repeated views are hidden REAL and the whole-word controls for the three shared targets. Before dispatch, compare the complete serialized request, checkpoint digest, native settings and selection policy. Link to an existing receipt only for exact matches with the same stateless decision semantics. Distinct family wording or transport settings make a new request. Preserve raw requests and replies, hashes, seeds or explicit deterministic selection, linked scores, actual issued and admitted counts, and failures. A failed shared receipt affects all dependent contrasts. A cached rescore does not add an independent observation.

### Reproduce the design

From the repository root run `python -B docs/research/2026-11-28-missing-letters/design.py --check`. This reconstructs the six graphs, mask-specific competitors, lexical checks, candidate searches and denominators with the Python standard library. Add `--corpus path/to/en_full.txt` to verify all 32 extracted counts and ranks against the original corpus SHA-256. The ordered menus, fixed positions, all hidden rule paths and conditions for every selected setup are in the [machine-readable panel](panel.json). The [committee review](review.md) records the alternatives and disagreements.
