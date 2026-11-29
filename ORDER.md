# When does order start to matter?

Experiment 1 gave the reader the XOR composition rule. Here a button can change an address bit that another button reads. Can short demonstrations teach a reader enough about order to recognize a longer program's effect?

Run `python3 order_probe.py --output order_results.json`. The [saved ledger](order_results.json) records both candidate programs in execution order, the target choice, their observed streams, the predictions and the outcomes. Each prediction is a pair in the order baseline, corrected. The seed is 20261129.

## What went into the reader

The board has six address bits and one lamp. The original 22 lamp buttons remain. One world adds an unconditional flip of address bit 0. The second adds flips of bits 0 and 1. Button IDs are opaque to the reader. It queries each single button and every ordered pair, including repetitions. Every query returns seven packed endpoint changes, one for address zero and one for each single active address bit, all starting with the lamp off. This costs 552 short training queries in the first world and 600 in the second, at 49 observed bits per query.

The baseline predicts a word by XORing the observed changes of its individual buttons. The second reader also learns an adjustment for each ordered pair. Its adjustment for A before B is the observed change of AB XOR the changes of A and B individually. The reader adds this adjustment for every earlier/later pair in a word, including nonadjacent pairs. Six ordered pairs had nonzero adjustments in the first world, twelve in the second. We supplied the pairwise formula. Only the adjustments were fitted.

## A limited recognition task

Each of 96 trials offers two shuffles of the same eight button presses and the observed target for a randomly chosen one. The word contains two address flips, the lamp button controlled by both bits 0 and 1, and five other distinct lamp buttons. The one-switch world uses its address flip twice. The two-switch world uses each flip once. Both worlds use the same placements, other lamp conditions, and target choices. This sampling deliberately exercises the interaction. Frequencies depend on that choice.

Each reader predicts the seven-probe stream for both orders. It chooses an order only if exactly one prediction matches the target. A separate wire interpreter compares complete transformations on all 128 inputs for scoring. Full replay also tells us when both candidates were genuinely equivalent. The seven probes distinguished all genuinely different alternatives in this run.

| Result | One movable bit | Two movable bits |
|---|---:|---:|
| Baseline exact stream predictions | 100/192 | 22/192 |
| Ordered-pair exact stream predictions | 192/192 | 122/192 |
| Genuinely different candidate pairs | 64/96 | 86/96 |
| Correct unique choices on different pairs, ordered reader | 64/64 | 51/86 |
| Wrong unique choices, ordered reader | 0 | 1 |
| Ties / neither prediction matched, ordered reader, all trials | 32 / 0 | 4 / 40 |

The baseline always predicts the same stream for two shuffles. It never uniquely selected a candidate. In the one-switch world every tie from the ordered reader corresponded to truly equivalent programs.

## The smallest counterexample

Start with both address bits at zero and the lamp off. Button A flips the first bit, B flips the second, and Q flips the lamp if both bits are on. A, B, Q in that order lights the lamp. None of the single presses or ordered pairs in that word lights it at this input. The pairwise lamp contributions therefore sum to zero. A third-order interaction is visible in three presses.

In all 192 two-switch streams we checked whether both address flips preceded Q. That condition held on exactly the 70 prediction errors. Algebraically, Q reads the product of two bits. Flipping both before reading produces an extra constant term beyond the separate effects of each flip. With only one movable bit, the corresponding mixed term cannot arise.

This run isolates one limit of the representation. It gives the reader two proposed orders, seven chosen probes and a supplied pairwise rule. Its score measures recognition between those alternatives. Open-ended program reconstruction and discovery of the composition rule remain open.
