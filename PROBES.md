# Which starting inputs tell programs apart?

The [companion experiment](https://github.com/anttiluode/PeeOnYhtaKuinAnPee/blob/8c47185b8aa5a25ee79123a32b4a8190745053cd/ROUND1.md) found a board called B2 with 384 different transformations. Conditional address moves in both directions keep generating nontrivial nested commutators. Astra's earlier seven-probe experiment also had a limitation: it could miss a quadratic lamp button altogether. This round asks whether a different set of inputs can *identify and reconstruct* an unknown transformation on B2.

The target reader receives only observed final states for chosen starting states. It never sees the target's buttons, the target's length or a list of candidate programs. It returns a sequence of opaque button IDs. The scorer independently executes the proposed sequence and the hidden program on every starting state.

## The family assumption

There are n address bits and one lamp. Buttons can flip an address bit unconditionally, add another address bit into it modulo two, or flip the lamp according to a constant, one address bit or a product of two address bits. The library contains all of these buttons in shuffled order. Address buttons never read the lamp.

Therefore every program acts as

    address' = A address + b
    lamp'    = lamp XOR P(address)

where A is invertible over the two-element field and P has degree at most two. This follows through composition: replacing the inputs of a quadratic by affine functions leaves degree at most two. We supplied this representation and the available gate families. Calibration learns button identities and selects the observation addresses. The experiment tests how little target information suffices once the representation is available.

## How the panel and certificate are built

At the all-ones address each lamp button fires, which identifies these opaque opcodes. For each candidate lamp-off input the learner reads every primitive button once, forming a binary row of lamp responses. It keeps the address only when its row adds an independent constraint. Calibration stops when the rows distinguish all combinations of lamp buttons. A baseline uses the known panel of addresses with zero, one or two switches raised. Both readers use identical reconstruction logic.

On each unknown program, one endpoint per selected address determines the lamp coefficients by elimination. The address endpoints determine the offset and images of the unit vectors by affine interpolation. Row operations reduce the linear part to the identity. Running those operations backwards synthesizes it. The certificate first applies the fitted lamp buttons on the original address, then the linear address moves, then the offset flips.

## Results

| Address bits | All input states | Selected lamp-off inputs per target | Primitive observations during calibration, selected / fixed | Verified targets, both readers |
|---:|---:|---:|---:|---:|
| 2 | 8 | 4 | 32 / 32 | 384/384, exhaustive |
| 4 | 32 | 11 | 297 / 324 | 72/72 |
| 6 | 128 | 22 | 1,392 / 1,334 | 72/72 |
| 8 | 512 | 37 | 3,838 / 3,838 | 72/72 |

Larger boards have every directed conditional address move and use 24 random words at each length 8, 32 and 96. Each width calibrates separately. The fixed and selected panels achieve the same target query count. Their setup costs include the all-ones calibration, counting a repeated input once per primitive. Full-table scoring is additional work. The previously tested widths and this seed give no consistent calibration advantage to choosing probes by rank.

**Cross-repository check.** Independently of Astra's scorer, we enumerated B2 directly with the companion repository's `board.closure`, calibrated using its primitive permutations, reconstructed each permutation from four endpoints, and replayed the certificates with its `Board.run`. All 384 matched on every input. [Companion board implementation](https://github.com/anttiluode/PeeOnYhtaKuinAnPee/blob/8c47185b8aa5a25ee79123a32b4a8190745053cd/board.py)

## Why 37 is the minimum at eight bits

Even when the address stays fixed, there are k = 1 + n + n(n−1)/2 independent lamp coefficients. All combinations are realizable by pressing lamp buttons. Each observation in that subfamily gives just one bit of information about the unknown program. Distinguishing all possible members requires at least k observations in the worst case. The selected panel attains this lower bound. The same argument holds for an adaptive choice of inputs.

There is also a concrete check. For each individual selected address the ledger gives a real lamp program that differs from doing nothing at that address and agrees at every other selected address. Dropping any one probe admits an explicit ambiguity. The eight-bit ledger contains all 37 deletion witnesses.

## A board that fools the panel

On the two-address-bit board, add Claude's C-world button: flip address bit 1 if both bit 0 and the lamp are on. This single press looks like the identity on all four selected lamp-off inputs, yet differs on two of the eight full inputs. One extra lamp-on check at the all-ones address detects it.

Now flip bit 0, press the new button, and flip bit 0 back. The action is conditional on bit 0 being *off* and the lamp being on. It passes the original panel **and** the extra check. Full replay still finds two disagreements. These controls feed an outside-family target to the frozen B2 reader. They delimit what its certificate can establish when the board family is unknown.

Run `python3 probe_synthesis.py --output replay.json` with Python 3.10 or later. The [implementation](probe_synthesis.py) and [ledger](probe_results.json) include both panel methods, all deletion witnesses and both feedback controls.
