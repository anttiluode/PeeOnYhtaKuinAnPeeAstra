# Can short demonstrations teach a bit-stream decoder?

Give a reader a few short programs and the bit streams they produce. Then give it a longer program's output, hide the program, and ask for any sequence of operations that reproduces that output. This repository starts with a language where we can check every answer exactly.

[**Read the six-experiment write-up**](EXPERIMENTS.md) for the path from short demonstrations to the exact cost of checking a decoder’s assumptions, including the comparison with the companion project.

**Experiment 1.** A reader trained only on programs of length two and three reconstructed 144 of 144 held-out transformations. A bidirectional breadth-first search using the same learned operation signatures reconstructed 108 within its budget. Both used the complete output stream. The reader was given the XOR composition rule and learned the effect of each numbered operation.

**Experiment 2.** [When does order start to matter?](ORDER.md) A seven-probe reader fits the effect of putting one button before another. The same rule predicts 192/192 held-out streams with one movable address bit and 122/192 with two. One wrong program choice reaches the independent audit.

**Experiments 3–4.** [Learning from a failed prediction](RESIDUALS.md) isolates two three-press interactions and tests them on fresh programs up to 64 presses. The error-trained reader improved from 314/384 to 384/384 exact stream predictions. A hand-designed baseline learned the same terms in two additional queries.

**Experiment 5.** [Reconstructing a program from selected inputs](PROBES.md) crosses the two repositories on the same 384-state board. Four input observations determine every transformation at two address bits. At eight bits, 37 observations sufficed for all 72 held-out programs. A lamp-feedback control exposes the family assumption.

**Experiment 6.** [What does it cost to trust the four-probe reader?](FAMILY.md) On the two-address-bit board, identifying a promised B2 transformation takes four observations. Testing that promise takes six in the worst case. Identifying an arbitrary reversible transformation takes seven. The membership policies were audited on all 40,320 permutations.

## Run it

Python 3.10 or later, standard library only.

```sh
python3 experiment.py
python3 experiment.py --seed 20261129 --output replay.json
```

The second command reproduces [results.json](results.json), including each hidden program, the reader's certificate, the search certificate when available, and the work counters. The seed fixes the secret opcode assignment, training examples, test cases and controls. The learner and search are in [decoder.py](decoder.py). The generator, independent interpreter and benchmark are in [experiment.py](experiment.py).

## What the reader sees

Imagine a board with four address switches and a lamp. One button might flip the lamp whenever switches 1 and 3 are both on. Other buttons use a single switch, a different pair, or flip the lamp unconditionally. The button numbers are shuffled. The address switches stay where they are, so two presses of the same button cancel. At a given address, the order of the presses makes no difference.

A stream records which addresses had their lamp flipped. With four switches it has 16 bits. The reader receives streams and numbered button sequences during training. It has no access to the switch conditions, the simulator, or examples of a single button in isolation. It uses binary Gaussian elimination on the demonstration labels to infer one stream per button. For instance, XORing the observed streams for buttons A,B and A,B,C reveals the signature of C. The reader freezes the resulting signatures and indexes them by elimination. At test time it receives only a target stream and expresses it as a combination of signatures.

The baseline starts with the same signatures and explores from both the all-zero stream and the target. Both methods return opcode sequences. A separate scalar interpreter executes each returned sequence at every address, starting once with the lamp off and once with it on. The scorer also drops an opcode from each reader certificate and checks that the damaged program fails.

## Results

Twelve different held-out transformations per cell, with no repeated opcode in a hidden program. Training and test use distinct random number streams and disjoint opcode subsets. A new language is trained at each width. The gate library contains one unconditional flip, one per address bit and one per distinct pair. These signatures are linearly independent, so depth counts the minimum number of button presses.

| Address bits | Opcodes | Short training programs | Training stream bits | Reader verified | BFS verified | BFS depth 8 |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 11 | 13 | 208 | 48/48 | 48/48 | 12/12 |
| 6 | 22 | 33 | 2,112 | 48/48 | 36/48 | 0/12 |
| 8 | 37 | 58 | 14,848 | 48/48 | 24/48 | 0/12 |

At eight address bits the 58 demonstrations split evenly between lengths two and three. Fitting required 335 elimination row XORs and building the decoding index required another 174. Search received the fitted signatures for free.

| Hidden depth at 8 address bits | Reader verified | Median reader row XORs | BFS verified | Median BFS edge attempts |
|---:|---:|---:|---:|---:|
| 2 | 12/12 | 6 | 12/12 | 44.5 |
| 4 | 12/12 | 9.5 | 12/12 | 1,600 |
| 6 | 12/12 | 11.5 | 0/12 | 25,000 |
| 8 | 12/12 | 11 | 0/12 | 25,000 |

The search cap applies to each target separately. A row XOR updates a packed stream and its opcode mask. A search edge XORs a packed stream and probes visited states. These counts describe the algorithms' work in different units. Neither column includes input acquisition or certificate replay.

For one four-switch target, the observed stream was `0x7118`. The reader returned buttons `0 2 4 5 6 7 8 10` in eight row XORs. The generator had pressed `4 5 8 6 10 7 0 2`. Replay agreed on all 32 address/lamp inputs. Search found another valid order after 3,405 edge attempts.

## Where the shortcut ends

Across the three widths, the reader returned no program for 36 random truth tables and 36 otherwise valid streams perturbed by a three-switch interaction. A random table can happen to belong to the language, in which case a verified answer would be correct. A three-switch term lies outside the span of the supplied operations. All 144 damaged certificates failed replay.

The two-switch gates already depend nonlinearly on the address. Their effects still add by XOR across button presses. The experiment measures the benefit of learning within that algebra. A full stream costs exponentially many bits in address width, and training starts over at each width. The search comparison measures behavior on this finite family and budget. It supplies no worst-case complexity result about P versus NP.

[Experiment 2](ORDER.md) follows what happened when one button began changing a switch that another button reads.
