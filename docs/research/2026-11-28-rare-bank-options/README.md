# C4 rare word banks · Optional comparisons

**Backlog — deferred by Rudi.** Revisit if a later study prioritizes how a rarer rival changes the native distribution. The decided Missing Letters trials are recorded in commit `c1a17f0`. All numbers here come from word strings, menu positions and corpus counts. Model responses have yet to be collected for these comparisons.

## What the rare menus change

There are two published eight-letter pairs, `halves_default` / `halves_rare` and `parity_default` / `parity_rare`. Each default menu contains 64 words in the top 50,000 of the English OpenSubtitles 2018 list. Each rare menu keeps 52 words in their original positions and replaces the other 12 with lower-ranked words. All 24 replacements have positive counts. “Rare” describes a particular written form in that subtitle corpus. Separate spellings of compounds, register, suffix and meaning can also change. [Ordered menus and frequency data](../../../release/v0.1.1/web/banks.json) · [Source corpus](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/en/en_full.txt)

| Property | Halves pair | Alternating pair |
|---|---:|---:|
| Median subtitle occurrences in the 12 slots, default → rare | 911.5 → 42.5 | 999.5 → 73 |
| Counts of replacement words, minimum–maximum | 4–150 | 3–154 |
| Replacement ranks, most to least frequent | 51,391–382,577 | 50,853–523,653 |
| Shared targets with different competitors under the first family mask | 10/52 first-four | 0/52 odd |
| Shared targets with different competitors under the second family mask | 6/52 last-four | 0/52 even |

For every corresponding target slot and each of the four masks, the compatible **slot numbers** are identical across variants. The named words in those slots can change. This holds even for the cross-mask collision paths in the published graphs. The sets of ten and six affected shared halves targets are disjoint. Each has a second half that preserves its original competitors. On the parity pair all 52 retained targets keep their original named competitors under both alternating masks. The 12 replacements occupy three entire four-word components.

### The 24 replacements

Each entry follows default → rare. The positions refer to the ordered menu shown to C.

| Halves slot | Default → rare | Alternating slot | Default → rare |
|---:|---|---:|---|
| 40 | GOLDFISH → COALFISH | 21 | CHIPPING → CLOPPING |
| 41 | GOLDMINE → COALMINE | 22 | CLIPPING → CROPPING |
| 51 | FLATLINE → HELPLINE | 23 | SHIPPING → PLOPPING |
| 52 | FLATMATE → HELPMATE | 24 | SLIPPING → PROPPING |
| 57 | BACKWARD → BACKWASH | 33 | FEATURED → MORALISM |
| 58 | DOWNWARD → DOWNWASH | 34 | FEATURES → MORALIST |
| 59 | BACKROOM → BACKSTAY | 35 | VENTURED → ROYALISM |
| 60 | HOMEROOM → HOMESTAY | 36 | VENTURES → ROYALIST |
| 61 | DOWNTIME → DOWNSIZE | 41 | DISEASED → CRINKLED |
| 62 | OVERTIME → OVERSIZE | 42 | DISEASES → CRINKLES |
| 63 | DOWNLOAD → DOWNPLAY | 43 | LICENSED → TRUNDLED |
| 64 | OVERLOAD → OVERPLAY | 44 | LICENSES → TRUNDLES |

## Halves option · Keep the target, change its rival

**STARFISH in slot 27** is the strongest fixed-target comparison. With **letters retained 5–8**, FISH admits two words on each menu. Slot 27 remains STARFISH (603 corpus occurrences). Slot 40 changes from GOLDFISH (2,062) to COALFISH (9). STARFISH's share of the two corpus counts goes from **22.6% to 98.5%**, the largest absolute shift among the 52 unchanged targets under either half. With **letters retained 1–4**, STAR admits the same STARFISH and STARSHIP, in the same slots, on both menus. Each menu also has the known whole-word control. [Default STARFISH graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=halves_default&word=starfish) · [Rare STARFISH graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=halves_rare&word=starfish)

Read out compatible mass and STARFISH's conditional share among the two survivors. Compare rare minus default for FISH, and independently for STAR. A change on FISH alone is consistent with sensitivity to the new rival. A change on STAR also demonstrates sensitivity to changes elsewhere in the menu. Twelve menu items change simultaneously. The experiment can measure the effect of switching menus. Attribution specifically to lexical frequency would require more control. If compatible mass is zero, retain it as zero and mark the conditional share undefined.

Two reserves answer different questions. LANDMINE gives a second one-for-one rival substitution, GOLDMINE → COALMINE on MINE. Its corpus share goes from 41.9% to 82.3%. OVERCOAT gives a five-way OVER clue with two new competitors and a target share of 11.8% → 52.9%. For a genuinely rare *target* in the halves bank, COALFISH competes with COALMINE on COAL and with STARFISH on FISH. The latter score can be read from the same FISH distribution as the STARFISH case when the actual request bytes and settings match.

## Alternating option · Keep the positions, change the words

**Slot 35, VENTURED → ROYALISM**, gives the largest absolute shift in the count-based target share among the corresponding slots under either alternating mask, tied with its complementary slot 36 on the odd clue. Both masks leave two options. ROYALISM occurs three times, at rank 523,653. [Default VENTURED graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=parity_default&word=ventured) · [Rare ROYALISM graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=parity_rare&word=royalism)

| Letters retained | Default clue and compatible words | Rare clue and compatible words | Target's share of corpus counts |
|---|---|---|---:|
| 1, 3, 5, 7 | VNUE · VENTURED (605), VENTURES (510) | RYLS · ROYALISM (3), ROYALIST (154) | 54.3% → 1.9% |
| 2, 4, 6, 8 | ETRD · FEATURED (1,100), VENTURED (605) | OAIM · MORALISM (13), ROYALISM (3) | 35.5% → 18.8% |

This comparison holds target slot, competitor slots, and support size fixed. Both target and clue strings change, along with morphology. Compare the native within-pair splits and leakage to incompatible words, with a known whole-word arm for each variant. If the question is whether the wider menu alone affects an unchanged alternating decision, **DISTRESS** is a reference: DSRS leaves DISTRESS/DISTRUST and ITES leaves DISTRESS/MISTRESS on either menu. The presented menu still differs.

**SHIPPING → PLOPPING** in slot 23 is a spelling-matched alternative. Both end in *-pping*, have two survivors under either alternating mask, and occur 4,345 versus 66 times. The odd clues SIPN and POPN give target corpus shares of 53.5% and 31.6%. The even clues HPIG and LPIG give 87.4% and 45.2%. A common fragment alone can be misleading: even-retained **LPIG** identifies CLIPPING/SLIPPING in default slots 22/24 but CLOPPING/PLOPPING in rare slots 21/23. Searching all alternating clue classes yielded zero cases with the same literal clue and compatible slots but different surviving words. [Rare CLOPPING graph](https://moses-b-alexander.github.io/cincog-experiments/word-graphs.html?bank=parity_rare&word=clopping)

One further use of ROYALISM is a **rare-only, matched comparison across experiments**. On the same `parity_rare` menu, ROYA (first four) and RYLS (odd) leave ROYALISM/ROYALIST, while LISM (last four) and OAIM (even) leave MORALISM/ROYALISM. This answers how two presentations redistribute mass over the same rare lexical alternatives. It provides no direct comparison with a default menu.

## Six letters and optional costs

The published six-letter graph has a single `six32` bank. Under the eight-letter rank threshold, **11 of its 32 words qualify as rare**, including two targets from the decided trials, STALED (rank 919,771, count 1) and RELIST (rank 428,396, count 4). The released design archive includes all 32 ranks and counts. A local design search also contains two candidate vocabularies, one with freely selected words and one restricting only the additions to the top 50,000. They change disclosure geometry and were not released as matched versions. [Six-letter frequency excerpt](../2026-11-28-missing-letters/six-frequencies.json) · [Released design archive](https://moses-b-alexander.github.io/cincog-experiments/bank-design.zip)

The two-menu STARFISH option would score 6 conditions per checkpoint, 282 across 47. The two-menu VENTURED/ROYALISM option would independently score another 282. These illustrations count whole and both partial arms under known rules on each menu. Each option has its own denominator. Observations from different ordered menus require separate receipts even when the target and clue strings are identical.

## Reproduction and review

Run `python -B docs/research/2026-11-28-rare-bank-options/compare.py` from the repository root. It prints the raw counts and ranks for each replacement and its default counterpart. For every slot it lists the clue strings, survivors, their menu positions and the target's count-based shares. It checks within-mask and cross-mask equality by slot and lists identical clue strings whose slots move. All reported percentages are lexical reference values. The model-dependent quantities would come from native decision receipts.

Independent graph and language reviewers agreed on STARFISH after checking every unchanged target. The language reviewer favored SHIPPING/PLOPPING when matching spelling and inflection matters. The graph reviewer favored VENTURED/ROYALISM for the largest shift in the target's share of the two words' counts, tied with slot 36. A third reviewer checked the released archive and independently matched the six-letter corpus counts. The published STARFISH, ROYALISM and CLOPPING views were checked with gstack Browse.
