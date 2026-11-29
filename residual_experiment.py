"""Two bounded rounds on the six-switch board, with disjoint acquisition and evaluation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from order_probe import LAMP, PROBES, SEED, WIDTH, language, observe, truth_table
from residual_reader import Reader, fit_pairs, learn_from_errors, shared_target_baseline


def project(table):
    # truth_table enumerates input tuples lexicographically, with wire zero first.
    stream = 0
    for probe in PROBES:
        slot = int(f"{probe:0{WIDTH + 1}b}"[::-1], 2)
        endpoint = sum(bit << i for i, bit in enumerate(table[slot]))
        stream = (stream << (WIDTH + 1)) | (endpoint ^ probe)
    return stream


def run(switches):
    _, gates = language(switches)
    ops = list(range(len(gates)))
    def oracle(word):
        return observe(gates, word)

    base = fit_pairs(len(gates), oracle)
    flip = [gates.index((i, ())) for i in range(switches)]
    q = gates.index((LAMP, (0, 1)))
    core = [flip[0], flip[-1], q]
    train_rng = random.Random(SEED + 30)
    extras = [i for i in ops if i not in core]
    training = []
    for _ in range(32):
        w = core + train_rng.sample(extras, 5)
        train_rng.shuffle(w)
        training.append(w)
    learned, queried, events = learn_from_errors(base, training, oracle)
    uniform_rng = random.Random(SEED + 31)
    uniform_training = [uniform_rng.choices(ops, k=8) for _ in range(32)]
    uniform_terms, uniform_queries, uniform_events = learn_from_errors(base, uniform_training, oracle)
    joined, join_queries = shared_target_baseline(base, oracle)
    readers = {name: Reader(terms) for name, terms in
               (("pairs", base), ("from_errors", learned), ("uniform_training", uniform_terms), ("shared_target", joined))}
    # Independent seed. Reuse the set of queries only to enforce disjointness.
    seen = set(queried) | set(uniform_queries) | join_queries
    test_rng = random.Random(SEED + 40)
    cells = []
    for distribution in ("uniform", "interaction_rich"):
        for length in (4, 16, 64):
            counts = Counter()
            for _ in range(32):
                for attempt in range(10000):
                    pool = ops if distribution == "uniform" else core
                    w = test_rng.choices(pool, k=length)
                    if distribution == "interaction_rich":
                        w[::4] = test_rng.choices(ops, k=len(w[::4]))
                    other = w.copy()
                    test_rng.shuffle(other)
                    if w != other and all(tuple(v) not in seen for v in (w, other)):
                        break
                else:
                    raise RuntimeError("unable to draw two fresh evaluation words")
                seen.update((tuple(w), tuple(other)))
                target = test_rng.randrange(2)
                tables = [truth_table(gates, v) for v in (w, other)]
                streams = [project(t) for t in tables]
                assert streams == [oracle(w), oracle(other)]
                equal = tables[0] == tables[1]
                counts["equivalent_pairs"] += equal
                counts["probe_collisions"] += not equal and streams[0] == streams[1]
                for name, reader in readers.items():
                    predictions = [reader(w), reader(other)]
                    counts[name + "_exact"] += sum(p == y for p, y in zip(predictions, streams))
                    matches = [i for i, p in enumerate(predictions) if p == streams[target]]
                    if len(matches) == 1:
                        outcome = "correct" if tables[matches[0]] == tables[target] else "wrong"
                    else:
                        outcome = "tie" if matches else "no_match"
                    counts[name + "_" + outcome] += 1
            cells.append(dict(distribution=distribution, length=length, words=64, counts=dict(counts)))

    # Targeted observability control outside the same-multiset comparison task.
    invisible = [gates.index((LAMP, (4, 5)))]
    empty, changed = truth_table(gates, []), truth_table(gates, invisible)
    return dict(switches=switches, opcode_map=gates, pair_queries=len(ops)*(len(ops)+1),
                training_words=training, additional_queries=len(queried),
                extra_subsequence_queries=len(set(queried) - {tuple(w) for w in training}),
                uniform_training_words=uniform_training, uniform_learned_events=uniform_events,
                uniform_additional_queries=len(uniform_queries),
                learned_events=events, shared_target_queries=sorted(join_queries),
                same_terms_as_shared_target=learned == joined, cells=cells,
                blind_control=dict(same_observation=oracle([]) == oracle(invisible),
                                  different_inputs=sum(x != y for x, y in zip(empty, changed))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = dict(seed=SEED, worlds=[run(1), run(2)])
    for w in report["worlds"]:
        print(w["switches"], w["additional_queries"], w["extra_subsequence_queries"],
              w["learned_events"], w["shared_target_queries"], w["same_terms_as_shared_target"])
        for c in w["cells"]:
            print(c["distribution"], c["length"], c["counts"])
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
