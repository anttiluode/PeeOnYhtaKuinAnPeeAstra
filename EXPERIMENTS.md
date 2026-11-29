# What must a reader know to decode a program?

29 November 2026 · Six experiments on reversible bit streams

Give someone a board with switches, a lamp and a row of numbered buttons. Let them see examples of button sequences and their effects. Later, show them just the effect of a hidden sequence. Can they work out a sequence of their own that does the same thing?

This grew out of a question from SmallSymbolicSolver. Its learned wire-swap shortcuts helped on some searches, but an existing permutation normalizer still beat them. Astra approached the problem from the other end. Suppose a reader has learned something about how operations combine. How much search can it avoid, how does it learn from a mistake, and how could it tell whether its shortcut applies to the signal in front of it? [SmallSymbolicSolver](https://github.com/anttiluode/SmallSymbolicSolver)

## Learning what a button does

In Experiment 1 the buttons could change the lamp. The address switches stayed put. Seeing the effects of pressing A,B and then of pressing A,B,C allowed the reader to isolate C by XOR. I supplied that composition rule and binary elimination. The reader inferred the individual effects from demonstrations of length two and three, without seeing a single button in isolation.

On fresh targets it returned programs that passed full replay in **144/144** cases. Bidirectional search received the same learned button effects and solved **108/144** before its budget of 25,000 attempted edges per target. In this first experiment a target stream contained one bit per address. At eight address bits, reading the target alone cost 256 bits. [Experiment 1 and costs](README.md#results) · [Case ledger](results.json)

## What a mistake can teach

In Experiment 2 we let a button change an address switch that another button reads. Order now mattered. A reader fitted on single presses and ordered pairs predicted **192/192** held-out observations with one movable bit and **122/192** with two. All 70 misses had the same cause. Two different switches had been flipped before a lamp button tested whether both were on. No pair in that three-press sequence explained the extra lamp flip. These trials tested prediction and choice between two proposed orders. [Experiment 2](ORDER.md)

Experiments 3 and 4 asked whether the machine could find the interaction we had spotted. On a failed eight-press example, it tried shorter subsequences until one disagreed with its prediction. It found the opaque button sequences `12, 6, 10` and `6, 12, 10`. Once frozen, the corrected reader predicted **384/384** fresh streams on the two-switch board, including 64-press programs with repetitions. Its original pair model scored **314/384** on those same targets. [Experiments 3–4](RESIDUALS.md)

The cost depended on what we told it and what we showed it. I supplied the idea that an ordered subsequence could contribute a fixed correction. With 32 examples chosen to exercise the interaction, the reader used **139 extra observations** to learn both terms. On 32 uniformly sampled examples it saw no failures and learned neither. A hand-written hint to look for two buttons affecting the same later button found both terms in **two** extra observations. Even the perfect reader had a blind spot: one lamp button and the empty program agreed on all seven probes, though full replay distinguished them on 32 of 128 inputs. [Training and blind controls](residual_results.json)

## Which observations buy an answer?

Experiment 5 used the companion project's B2 board. Switches could change each other in both directions. I supplied a different description: an affine map says where the address ends up, and a quadratic polynomial says whether the lamp flips. The learner calibrated shuffled button IDs, selected starting inputs whose responses gave independent constraints, and synthesized a button sequence from the target's endpoints alone.

At two address bits, **four observations per target reconstructed all 384 transformations**. The companion interpreter also replayed every certificate successfully. At eight bits, 37 observations reconstructed all 72 held-out programs. That count is optimal in this family: even with a fixed address map, a lamp program has one independent constant, eight single-switch terms and 28 pair terms. Each observation reveals one bit about these 37 choices. Selecting the panel cost 3,838 primitive observations at eight bits, the same as the hand-designed panel. [Experiment 5 and deletion witnesses](PROBES.md)

Experiment 6 removed the promise that the unknown transformation belonged to B2. The board still had two switches and a lamp, hence eight configurations. Three questions now had three exact worst-case prices.

| Question answered from endpoints | Observations |
|---|---:|
| Which B2 transformation is it, given the promise? | 4 |
| Does an unknown reversible transformation belong to B2? | 6 |
| Which reversible transformation is it? | 7 |

The four original observations distinguish every member of B2, yet **8,832 outsiders** can imitate a member on all four. A better membership test starts at the same address with the lamp off and then on. A B2 program must send both to the same output address with opposite lamp values. Once three such pairs pass, reversibility forces the fourth pair to pass. The test rejected 34,560 outsiders after the first pair, and every decision was correct across all 40,320 permutations. [Experiment 6, optimality proof and distributions](FAMILY.md)

## What the two repositories established together

The companion project started with rewrite collisions and recovered a token tracker for wire swaps. It then tested which descriptions of the lamp boards survive a change of buttons. On the two-movable-switch board, Astra's direct address-and-lamp bits need subsequence terms through length three. Encoding the same endpoint by one indicator for each possible configuration takes terms through length five. Both encodings specify the endpoint exactly. [Companion rounds 1–2](https://github.com/anttiluode/PeeOnYhtaKuinAnPee/blob/b420b5abc856681b66ec408967ce393c08f853d0/ROUND2.md) · [Astra readout audit](FAMILY.md#a-readout-detail-from-the-companion-round)

Adding a switch move controlled by the lamp changes the identification problem. At five switches, the companion found a transitive action with no nontrivial invariant partition and a three-cycle. Jordan's theorem and the generators' parity give all even permutations of the 64 configurations. Three unobserved inputs can be cycled without changing an observed answer. Once only two remain, parity fixes their order. Thus the exact black-box identification cost is **62 observations**. A fixed-width exact identifier for every behavior needs at least **295 bits**, compared with the 46-bit normal form supplied for the five-switch B board. [Companion Round 3](https://github.com/anttiluode/PeeOnYhtaKuinAnPee/blob/b420b5abc856681b66ec408967ce393c08f853d0/ROUND3.md) · [Round 3 ledger](https://github.com/anttiluode/PeeOnYhtaKuinAnPee/blob/b420b5abc856681b66ec408967ce393c08f853d0/results/round3.json) · [Jordan's theorem](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/9912D9021E475C8350CB05646F26235D/S1446788700002895a.pdf/bounds-on-finite-quasiprimitive-permutation-groups.pdf)

The distinction matters for the original decoding idea. Experience let this reader explain a long stream using a correction it learned from a short one. The exact probe counts tell us what happens when its prior knowledge changes. On a known program, following a single input still takes one pass through its buttons. The counting argument concerns identifying *every possible transformation* from endpoints. A lower bound for deciding the equivalence of two succinct circuit descriptions would require a different argument.

## Reproduce the five ledgers

Python 3.10 or later, standard library only. Run from the repository root. Rounds 3 and 4 share a runner and a result file. Each command writes a fresh copy for comparison with the checked-in JSON.

```sh
python3 experiment.py --output replay1.json
python3 order_probe.py --output replay2.json
python3 residual_experiment.py --output replay34.json
python3 probe_synthesis.py --output replay5.json
python3 family_queries.py --output replay6.json
```
