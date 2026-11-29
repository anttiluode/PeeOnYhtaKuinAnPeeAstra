"""A bounded order-sensitivity experiment. Run with Python 3.10+."""
import argparse
from collections import Counter
from functools import reduce
from itertools import combinations, product
import json
from operator import xor
from pathlib import Path
import random

WIDTH = 6
LAMP = WIDTH
PROBES = [0] + [1 << i for i in range(WIDTH)]
SEED = 20261129
CASES = 96


def observe(gates, word):
    """Pack endpoint deltas at seven initial states into one observable."""
    observation = 0
    for initial in PROBES:
        state = initial
        for op in word:
            target, controls = gates[op]
            if all(state & (1 << i) for i in controls):
                state ^= 1 << target
        observation = (observation << (WIDTH + 1)) | (state ^ initial)
    return observation


def truth_table(gates, word):
    """Scoring only. Separate wire-list interpreter on all 128 input states."""
    table = []
    for initial in product((0, 1), repeat=WIDTH + 1):
        bits = list(initial)
        for op in word:
            target, controls = gates[op]
            if all(bits[i] for i in controls):
                bits[target] = 1 - bits[target]
        table.append(tuple(bits))
    return table


def fit(opcodes, oracle):
    singles = [oracle([a]) for a in range(opcodes)]
    corrections = {}
    for a, b in product(range(opcodes), repeat=2):
        residual = oracle([a, b]) ^ singles[a] ^ singles[b]
        if residual:
            corrections[a, b] = residual
    return singles, corrections


def predict(word, singles, corrections):
    base = reduce(xor, (singles[op] for op in word), 0)
    ordered = base
    for pair in combinations(word, 2):
        ordered ^= corrections.get(pair, 0)
    return base, ordered


def language(switch_count):
    lamps = [()] + [(i,) for i in range(WIDTH)] + list(combinations(range(WIDTH), 2))
    gates = [(LAMP, term) for term in lamps] + [(i, ()) for i in range(switch_count)]
    random.Random(SEED).shuffle(gates)
    return lamps, gates


def run(switch_count):
    lamps, gates = language(switch_count)
    singles, corrections = fit(len(gates), lambda word: observe(gates, word))
    quadratic = gates.index((LAMP, (0, 1)))
    flips = [gates.index((i, ())) for i in range(switch_count)]
    extras = [gates.index((LAMP, term)) for term in lamps if term != (0, 1)]
    # The same semantic lamp extras, placements and target coin flips in both worlds.
    rng = random.Random(SEED + 1)
    rows = []
    summary = Counter()
    for _ in range(CASES):
        word = [flips[0], flips[-1], quadratic] + rng.sample(extras, 5)
        rng.shuffle(word)
        other = word.copy()
        rng.shuffle(other)
        options = [word, other]
        target_side = rng.randrange(2)
        observed = [observe(gates, w) for w in options]
        predicted = [predict(w, singles, corrections) for w in options]
        tables = [truth_table(gates, w) for w in options]
        equivalent = tables[0] == tables[1]
        summary["equivalent_pairs"] += equivalent
        summary["aliased_distinct_pairs"] += not equivalent and observed[0] == observed[1]
        scores = {}
        for model, name in enumerate(("xor", "ordered_pairs")):
            outputs = [p[model] for p in predicted]
            summary[name + "_exact_streams"] += sum(x == y for x, y in zip(outputs, observed))
            matches = [i for i in range(2) if outputs[i] == observed[target_side]]
            if len(matches) == 1:
                outcome = "correct" if tables[matches[0]] == tables[target_side] else "wrong"
            else:
                outcome = "tie" if matches else "no_match"
            summary[name + "_" + outcome] += 1
            scores[name] = outcome
        rows.append(dict(options=options, target_side=target_side, equivalent=equivalent,
                         observed=observed, predicted=predicted, outcomes=scores))

    return dict(address_flips=switch_count, opcode_map=gates, probes=PROBES,
                training_queries=len(gates) * (len(gates) + 1),
                nonzero_ordered_pairs=len(corrections), summary=dict(summary), cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    output = parser.parse_args().output
    report = dict(seed=SEED, worlds=[run(k) for k in (1, 2)])
    for world in report["worlds"]:
        print(world["address_flips"], world["training_queries"],
              world["nonzero_ordered_pairs"], world["summary"])
    if output:
        output.write_text(json.dumps(report, separators=(",", ":")) + "\n", encoding="utf-8")
