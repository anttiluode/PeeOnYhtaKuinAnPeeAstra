# Can a failed prediction teach the missing interaction?

The two-switch reader in Experiment 2 sometimes missed a lamp flip. In these two rounds the learner receives opaque button IDs and seven endpoint observations per query. It can request observations on shorter words. Only the benchmark generator and the independent scorer see the switch wiring.

## Round 3 — acquiring a correction

All methods start from the same calibrated single-button and ordered-pair effects (600 queries with two movable bits, 552 with one). The error-driven learner checks 32 eight-press examples. When a prediction fails, it queries subsequences of that word in increasing length, starting at three because shorter effects are already fitted. On the first mismatch it stores the observed XOR difference and retries the failed word. This supplies a hypothesis class: each occurrence of an ordered subsequence may add a fixed correction. The learner selects the button IDs, the length and the correction within that class.

The interaction-rich curriculum deliberately includes the two flips and a lamp button that reads the affected bits. The generator knows which buttons these are. The learner sees only their shuffled IDs among five other lamp buttons. A control curriculum draws all eight presses uniformly with replacement.

| Two-switch method | Queries after initial calibration | Additional terms fitted | Exact held-out streams |
|---|---:|---:|---:|
| Keep the pair model | 0 | 0 | 314/384 |
| Learn from 32 uniform training words | 32 | 0 | 314/384 |
| Learn from 32 interaction-rich training words | 139 | 2 | 384/384 |
| Probe two predecessors of the same final button | 2 | 2 | 384/384 |

The two learned ID sequences were **12, 6, 10** and **6, 12, 10**. Each produced the same lamp correction. The earlier two presses move different switches, and the last button reads both. The 139 queries include the 32 complete training words and 107 additional subsequence probes, with repeat queries served from a cache. In the one-switch control, the learner spent the 32 curriculum queries, saw no failures and added nothing.

The last row is a hand-designed competitor. It takes every final button with two distinct predecessors having nonzero pair corrections and tries both orders of those predecessors before it. It found exactly the same fitted terms using two additional queries. The generic learner needs less prior knowledge about which terms to try. On this board that flexibility cost 137 extra observations. The uniform curriculum exposed no failures in its 32 words on this seed.

## Round 4 — freezing the reader

The reader processes each word left to right. It keeps a parity bit for each stored subsequence prefix and updates only prefixes ending in the current opcode. This handles repeated presses and avoids enumerating all triples of positions at inference. At fixed fitted vocabulary its work grows linearly with word length. Acquisition can enumerate exponentially many subsequences of a failing word and was bounded here by eight-press training words.

Evaluation uses a fresh seed, excludes training/probe words from all methods, and compares pairs of different shuffles of the same multiset. Each cell has 32 pairs (64 predictions). Uniform words sample all buttons. Interaction-rich words sample mostly from the two flips and the joint lamp button, with every fourth position drawn from the complete board before the second candidate is shuffled. A separate interpreter executes both candidates on every one of the 128 input states. Its seven probe outputs supply the prediction score. The complete tables decide equivalence and audit candidate selection.

| Two-switch words | Length | Pair model exact | Error-trained reader exact |
|---|---:|---:|---:|
| Uniform | 4 | 64/64 | 64/64 |
| Uniform | 16 | 62/64 | 64/64 |
| Uniform | 64 | 46/64 | 64/64 |
| Interaction-rich | 4 | 57/64 | 64/64 |
| Interaction-rich | 16 | 48/64 | 64/64 |
| Interaction-rich | 64 | 37/64 | 64/64 |

The learned reader picked the correct order on all 137 genuinely different two-switch pairs and tied on the 55 equivalent pairs. On the one-switch control even the original pair model predicted all 384 streams. A separate exhaustive check of all 1,093 words of lengths zero through six over the three implicated IDs also agreed with the frozen reader.

**Observation limit.** The seven probes distinguished every different pair in the shuffle test. Outside that task, doing nothing and pressing the lamp button controlled by bits 4 and 5 give identical readings on all seven probes. Full replay distinguishes them on 32 of 128 inputs. Perfect prediction of the readings therefore certifies neither general circuit equivalence nor a faithful representation of the full board. This run tests transfer across word length on one fixed width and seed; the fitted reader received a supplied subsequence grammar and an informative curriculum.

## Reproduce

Run `python3 residual_experiment.py --output replay.json` with Python 3.10 or newer. The [ledger](residual_results.json) records both curricula, each discovery, the competing probes, per-cell counts and the blind control. The [learner](residual_reader.py) accepts an observation callback. The [benchmark](residual_experiment.py) generates words and audits outcomes.
