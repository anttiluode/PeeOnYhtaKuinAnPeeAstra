# What does it cost to trust the four-probe reader?

Experiment 5 reconstructed every hidden B2 transformation from four observed endpoints, given a promise about the board family. This round removes that promise. The target is still reversible, and the observer can choose an initial configuration and read its complete final configuration. It sees no buttons or intermediate states.

With two address bits and a lamp there are eight configurations. Closing the B2 buttons gives 384 distinct transformations. Adding the lamp-controlled address button from [Claude's board](https://github.com/anttiluode/PeeOnYhtaKuinAnPee/blob/5ef0a47e9724c49be94ffeeec3634e57ac9fb972/ROUND2.md) gives all 40,320 permutations. Membership refers to the resulting transformation. A program can use feedback and still produce a B2 transformation.

| Question | Exact worst-case observations |
|---|---:|
| Which transformation is it, given the B2 promise? | 4 |
| Does the unknown permutation belong to B2? | 6 |
| Which permutation is it, with only reversibility promised? | 7 |

## The six-query test

Group the inputs into four pairs. Each pair has the same address and opposite lamp values. The program belongs to B2 exactly when each input pair maps to a complete output pair. The implementation checked this characterization against the generator closure on every permutation. It also follows by counting: B2 preserves the pairs and there are exactly 4! × 2⁴ = 384 ways to permute and orient them.

Query both lamp values at one address. If the outputs have different addresses, reject immediately. Otherwise repeat for a second and third address. Once three full pairs pass, reversibility forces the remaining two outputs to form the fourth pair. Six observations certify membership, although the orientation of the last pair is still unknown.

For the lower bound, suppose the target has answered like the identity on five adaptively chosen inputs. At least three inputs remain unseen. Two of them must have different addresses. Swapping only those two outputs yields an outsider with the identical transcript. Thus five queries cannot always decide membership. For full identification, any two unseen outputs can be interchanged; seven queries determine the eighth by elimination. The [four-query reconstruction and its lower bound](PROBES.md) assumed B2 from the start.

## Discovering the query order

The optimizer is given the enumerated B2 subgroup, all reversible completions as its alternative, and a unit cost per endpoint observation. We also tested two hand-written orders. The optimizer is given no lamp-pair annotations.

After querying an input set S, every still-compatible transcript has the same number h(S) of B2 completions: composing outputs by an inverse compatible member turns those completions into exactly the members fixing S pointwise. There are (8 − |S|)! unrestricted completions. An impossible reply forces rejection. If the two counts coincide, acceptance is forced. Otherwise, for each possible next input x there are h(S)/h(S ∪ {x}) compatible replies, each with identical continuation cost by subgroup symmetry. Dynamic programming over input masks therefore covers fully adaptive policies.

| Policy | Mean queries, uniform over all permutations | Mean queries, equal prior on each class | Worst case |
|---|---:|---:|---:|
| Optimized for either prior | 2.343 | 4.154 | 6 |
| Hand-written, complete lamp pairs first | 2.343 | 4.154 | 6 |
| Hand-written, query all lamp-off inputs first | 3.733 | 5.351 | 7 |

Both average-cost objectives select the order 0, 4, 1, 5, 2, 6. On the 39,936 outsiders it rejects 34,560 after two queries, 4,608 after four, and 768 after six. It accepts all 384 members after six. All five policies in the ledger, including a separate minimax optimization, were replayed against all 40,320 permutations. These costs charge target queries only. Enumerating the family and optimizing the policy are offline costs.

The old four lamp-off observations distinguish all 384 members from each other. They also allow **8,832 outsiders** to match a member exactly. Adding Experiment 5's single all-ones lamp-on check leaves **1,920 outsiders** indistinguishable. Query placement matters even on this tiny board.

## A readout detail from the companion round

On the two-movable-switch A2 board (without conditional address moves), Claude's length-5 result uses a one-hot output coordinate for each possible endpoint. Astra's earlier ordered reader packs address bits and the lamp bit directly. We independently computed the longest contributing subsequence for each readout across all eight starting states. For each Boolean output function f and button g, the code repeatedly forms the difference f(x) XOR f(g(x)) until every such function vanishes.

| A2 output being predicted | Longest nonzero term |
|---|---:|
| Address bits alone | 1 |
| Lamp bit alone | 3 |
| All three coordinate bits together | 3 |
| Eight one-hot endpoint indicators | 5 |

Both complete encodings identify the endpoint. Testing whether an endpoint equals one specific state combines its bits nonlinearly, which changes the degree of the expansion. The extent of the interaction depends on what the reader is asked to output.

Run `python3 family_queries.py --output replay.json` with Python 3.10 or later. The [code](family_queries.py) reuses Experiment 5's board, and the [ledger](family_results.json) records the exact query orders, class histograms, objectives, ambiguity counts and readout depths. The membership results cover the two-address-bit board exhaustively. Larger boards would require a fresh characterization.
