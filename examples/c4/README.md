# C4 · Missing Letters

The host selects a target from an ordered word bank, applies the scheduled rule and gives the receiver the clue and menu. The receiver returns a probability for each word. Exact recovery counts a hit when the highest-probability choice equals the target. With the rule shown, compatible mass sums the probabilities of words that produce the clue under that rule. With the deletion rule hidden, each word counts once if any of the three possible deletions produces the clue.

## December 1 publication

The [publication index](publication.json) identifies the completed panel and Kev’s separate worked example. A fresh checkout includes their evidence and the panel’s frozen collector and inputs. [Verify the publication offline or collect a new panel](2026-12-01/README.md)

The 47 checkpoints saw the same scheduled clues. The eight-letter studies share the whole-word controls for DISTRESS, PROMPTED and BRUSHING. The alternating study also includes EARNINGS.

| Study | What the receiver saw | Exact recoveries |
|---|---|---|
| Six-letter pair deletion, 32-word menu | Same clue with the deletion position (first, middle or last pair) hidden or shown | Hidden 76/376 · shown 103/376 |
| Eight-letter halves, 64-word menu | Letters retained 1–8, 1–4 or 5–8, with the rule shown | Whole 132/141 · first four 50/141 · last four 31/141 |
| Eight-letter alternating, 64-word menu | Whole word, odd positions (1, 3, 5, 7) or even positions (2, 4, 6, 8), with the rule shown | Whole 177/188 · odd 9/188 · even 13/188 |

The publication run `missing-letters-p01-2026-12-01` contains 752 deletion, 423 halves and 564 alternating conditions. Of the 1,739 scores, 188 reuse a reply to an identical request. The scored archive pairs outcomes with the schedule. The replay archive supplies the original requests, replies and verification code. [Checkpoint atlas](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/cases.html#atlas) · [Scored data and schedule](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/scored-panel.zip) · [Offline replay archive](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/records.zip)

The separate December 1 Kev worked example (`icvxnwvl`) used one BASEBALL trial and its own ordered 64-word menu. Kev picked BASELINE from BASE and BASEBALL from both BASEBALL and BALL. Its three decisions are outside the publication denominators. [Play the clue](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/) · [Kev records and offline replay](https://moses-b-alexander.github.io/cincog-experiments/missing-letters/evidence/kev.zip)

## Framework fixtures

The installed `studies.c4` command is the 0.1 framework example. The combined C2/C4 replay fingerprints `plan.json`, `words.txt` and `projection.py` at their original paths. Its proof also imports `backend.py` and `core.py`. The December starter checks the original `run_panel.py` as a source reference before loading its own frozen collector. [Framework example](../../docs/registered-studies.md) · [December collector](2026-12-01/panel/run_panel.py)
