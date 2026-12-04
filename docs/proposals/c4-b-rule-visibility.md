# C4 design decision · B chooses the clue

26 November 2026. Design discussion based on `f5eed8dc9c36e517b09b23d2a0bbd3cbf1db7e58`. The counts below come from enumerating the ordered 64-word bank. No model calls were made. Sunday's presentation uses the previously recorded Kev episode and remains with the release owner.

**Decision for Rudi:** is the first pilot about **B's ability to choose a useful clue**, or **C's ability to use the disclosed rule**? My first choice is the former, with the rule hidden from C as in the released baseline. A small paired disclosure test at `wood` would answer the second question on the same bank. The existing [standalone B spec](../../prototypes/framework_lab/examples/elision-choice.json) already offers three choices and provides the source word to B. The next research step is connecting that choice to C.

## Exactly what the rule reveals

Here `first_half` **retains** the first four letters, `second_half` retains the last four, and `alternating` retains positions 1, 3, 5 and 7. The host applies B's chosen rule. C always knows the possible rules, the word bank and the fragment. In the revealed condition C also receives the rule actually used. The experimenter keeps the source word and correctness out of both receiver requests.

The 64 targets and three rules generate **192 word–rule pairs and 104 distinct clue strings**. The first halves yield 23 distinct strings, last halves 19, and alternating letters 63. Exactly **one** string occurs under more than one rule.

| C's information | Compatible targets in the current bank |
|---|---|
| `wood`, active rule hidden | `woodland`, `woodwork`, `firewood`, `hardwood`, `milkwood`, `rosewood`, `softwood` |
| `wood`, first half retained | `woodland`, `woodwork` |
| `wood`, second half retained | `firewood`, `hardwood`, `milkwood`, `rosewood`, `softwood` |
| `fire`, rule hidden or first half disclosed | `fireball`, `firewood`, `firework` |

For the other 103 strings the clue already identifies the rule under these mechanics. Giving C the rule could still change a model's response by making the decoding task easier. Use `fire` as a control for that effect. The only alternating clue shared by two targets is `fohl` (`foothill`, `foothold`); disclosing the rule does not distinguish those two.

Under **independent uniform targets and rules**, `wood` occurs in 7/192 assignments. An ideal exact-match guesser gets 104/192 correct in expectation with hidden rules and 105/192 with disclosed rules, a gain of **0.52 percentage points**. Every word–rule pair is equally likely, and each distinct observed clue (or rule–clue pair) permits one correct best guess. This arithmetic describes the uniform host baseline. A strategic B induces a different distribution; no Kev or Phi result is implied. If `wood` is deliberately oversampled, report that contrast separately from a bank-wide estimate.

## Two comparisons that a paired design can distinguish

1. **Does B choose effectively?** Fix A's targets and their analysis weights before the comparison. Keep the active rule hidden from C. For each target, obtain B's probabilities for the three rules and C's response under each resulting fragment, using the same bank, instruction and public history. Apply either the prespecified sampling policy or argmax. Compare B to a host assigning the rules uniformly on the same targets. An additional control permutes B's chosen rules across targets in a balanced block, preserving the overall rule mix. That asks whether matching a rule to a *particular word* helps beyond B's general preference for one rule.
2. **Does disclosure help C?** For each fixed target, rule and resulting fragment, compare the receiver with the active rule hidden versus revealed. Hold B's policy fixed across those comparisons. Record both actual public requests. Measure C's change in mass on the target and on the compatible set, and whether the winning word changes. Revealing that **B** chose the rule introduces another information treatment; keep the source undisclosed unless that social cue is itself the question.

Matching the host's target, rule, fragment, and visible history **exactly** to B's produces the same receiver request when the selector is hidden. The same recorded vector can then support both conditions. This is a useful identity check. B's policy value comes from changing how often a particular rule is used for each target. For a sampling policy, multiply each rule's probability by C's probability of the target given that clue, sum over rules, then average over the specified targets. If C plays argmax, use the indicator that its top action was correct instead. Changed receiver prompts and later histories require new inference.

## Bank density and top K

Before increasing cardinality, change the **pattern of ambiguity** at fixed size. As a concrete candidate, replacing `sandhill` in its existing slot with `campfire` yields two cross-rule clues in a 64-word bank: `wood` and `fire`. In that bank `fire` can be the prefix of three original words or the suffix of `campfire`. The replacement changes the model-visible menu; the arithmetic was checked offline, and model behavior would need fresh paired calls. Include unchanged control clues and vary positions across matched comparisons if attributing an effect to overlap.

A larger bank can test whether target rank and captured probability mass deteriorate as distractors accumulate. A bank of arbitrary words has no inherent distance between adjacent actions. To study continuous-like resolution, first choose an ordered quantity or an explicit notion of distance, then vary resolution while holding the range and objective fixed. For either experiment, score **all** legal actions first. Display top K afterward and record target rank, top-K recovery, retained mass and omitted mass. On `wood` even a top-seven hit can conceal poor ordering among the seven compatible words. A top-K restriction on what C can play is a different intervention. Menus beyond 64 also require a qualified conventional codebook or another full-action scoring route. [Scoring and capacity plan](provider-portability.md#preserve-every-action)

### Reproduce the bank check

From the design checkout in PowerShell:

```powershell
@'
from collections import defaultdict
from pathlib import Path

bank = Path("prototypes/framework_lab/framework_lab/words.txt").read_text("ascii").splitlines()
for label, words in [("original", bank), ("candidate", ["campfire" if w == "sandhill" else w for w in bank])]:
    assert len(words) == len(set(words)) == 64
    clues = defaultdict(lambda: defaultdict(list))
    for word in words:
        for rule, clue in [("first_half", word[:4]), ("second_half", word[4:]), ("alternating", word[::2])]:
            clues[clue][rule].append(word)
    collisions = {clue: dict(groups) for clue, groups in clues.items() if len(groups) > 1}
    print(label, len(clues), collisions)
'@ | python -B -
```
