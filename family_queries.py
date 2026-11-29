"""Exact point-query costs for membership in the two-address-bit B2 family."""
import argparse
from collections import Counter
from functools import cache
from itertools import permutations
import json
from math import factorial
from pathlib import Path

from probe_synthesis import all_behaviors, execute, make_board, step

SIZE = 8
INPUTS = tuple(range(SIZE))


def stabilizers(family):
    """Count members fixing every input in each mask (including the empty mask)."""
    fixed_masks = Counter(sum(1 << i for i, y in enumerate(p) if i == y) for p in family)
    return [sum(n for fixed, n in fixed_masks.items() if mask & fixed == mask)
            for mask in range(1 << SIZE)]


def optimize(h, member_weight, minimax=False):
    """All consistent transcripts on a given set are equivalent under output relabeling."""
    choices = {}

    @cache
    def cost(mask):
        remaining = SIZE - mask.bit_count()
        unrestricted = factorial(remaining)
        if h[mask] == unrestricted:
            return 0
        mass = unrestricted + (member_weight - 1) * h[mask]
        options = []
        for x in INPUTS:
            if mask >> x & 1:
                continue
            after = mask | (1 << x)
            branches, rem = divmod(h[mask], h[after])
            assert rem == 0
            # All incompatible replies terminate at this query.
            value = 1 + cost(after) if minimax else mass + branches * cost(after)
            options.append((value, x))
        best, choices[mask] = min(options)
        return best

    optimum = cost(0)
    mask = 0
    order = []
    while mask in choices:
        x = choices[mask]
        order.append(x)
        mask |= 1 << x
    return optimum, order


def compile_policy(order, family):
    prefixes = []
    for k in range(1, len(order) + 1):
        prefixes.append(Counter(tuple(p[x] for x in order[:k]) for p in family))

    def decide(oracle):
        observed = []
        for k, x in enumerate(order, 1):
            observed.append(oracle(x))
            still_possible = prefixes[k - 1][tuple(observed)]
            if still_possible == 0:
                return False, k
            if still_possible == factorial(SIZE - k):
                return True, k
        raise RuntimeError("query order ended with an ambiguous answer")

    return decide


def audit(order, family):
    decide = compile_policy(order, family)
    inside, outside = Counter(), Counter()
    for p in permutations(INPUTS):
        expected = p in family
        answer, queries = decide(p.__getitem__)
        if answer != expected:
            raise RuntimeError("incorrect membership decision")
        (inside if expected else outside)[queries] += 1
    return dict(order=order, inside=dict(sorted(inside.items())), outside=dict(sorted(outside.items())))


def a2_readout_depths():
    # Pull back individual Boolean output functions through (press + identity).
    gates = [g for g in make_board(2) if g[0] == 2 or not g[1]]
    moves = [[step(x, g) for x in INPUTS] for g in gates]
    bits = [sum(((x >> i) & 1) << x for x in INPUTS) for i in range(3)]
    results = {}
    for name, observables in (("address_bits", bits[:2]), ("lamp_bit", bits[2:]),
                              ("all_coordinate_bits", bits), ("one_hot", [1 << x for x in INPUTS])):
        layer = set(observables)
        sizes = []
        while layer:
            sizes.append(len(layer))
            layer = {f ^ sum(((f >> y) & 1) << x for x, y in enumerate(move))
                     for f in layer for move in moves} - {0}
        results[name] = dict(longest=len(sizes) - 1, nonzero_functions_by_depth=sizes)
    return results


def run():
    gates = make_board(2)
    family = {tuple(execute(gates, word, x) for x in INPUTS) for word in all_behaviors(2, gates)}
    feedback = gates + [(1, (0, 2))]
    full_size = len(all_behaviors(2, feedback))
    assert full_size == factorial(SIZE) and len(family) == 384
    # Independent structural check: an input lamp pair must map to an output lamp pair.
    assert family == {p for p in permutations(INPUTS) if all(p[i] ^ p[i + 4] == 4 for i in range(4))}
    h = stabilizers(family)
    policies = {}
    for name, weight, worst in (("uniform", 1, False), ("balanced", 104, False), ("minimax", 1, True)):
        value, order = optimize(h, weight, worst)
        row = audit(order, family)
        counts = Counter(row["outside"])
        for k, n in row["inside"].items():
            counts[k] += n * weight
        check = max(counts) if worst else sum(k * n for k, n in counts.items())
        assert value == check
        policies[name] = dict(row, objective=value, weight=weight)
    for name, order in (("lamp_off_first", list(INPUTS)),
                        ("paired_first", [0, 4, 1, 5, 2, 6, 3, 7])):
        policies[name] = audit(order, family)

    # Count ambiguity for the actual Round 5 panel and its additional lamp-on guard.
    panels = []
    for panel in ([0, 1, 2, 3], [0, 1, 2, 3, 7]):
        signatures = {tuple(p[x] for x in panel) for p in family}
        compatible = sum(tuple(p[x] for x in panel) in signatures for p in permutations(INPUTS))
        panels.append(dict(inputs=panel, family_signatures=len(signatures),
                           indistinguishable_outsiders=compatible - len(family)))
    return dict(a2_readout_depths=a2_readout_depths(), family_size=len(family), feedback_world_size=full_size,
                fixed_panels=panels, policies=policies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run()
    print(json.dumps(result, indent=2))
    if args.output:
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
