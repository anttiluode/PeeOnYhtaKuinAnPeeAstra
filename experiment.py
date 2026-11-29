"""Run the deterministic bit-stream reconstruction benchmark with Python 3.10+."""
import argparse
import json
import random
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from statistics import median

from decoder import bidirectional, learn, program_mask

WIDTHS = (4, 6, 8)
DEPTHS = (2, 4, 6, 8)
CASES = 12
EDGE_CAP = 25000


def make_language(width, rng):
    # Secret opcode assignment. A gate flips the payload when its controls are set.
    gates = [()] + [(i,) for i in range(width)] + list(combinations(range(width), 2))
    rng.shuffle(gates)
    return gates


def target_stream(width, gates, program):
    # Ground-truth generator, packed into one bit per address.
    controls = [sum(1 << i for i in gates[op]) for op in program]
    return sum((sum(address & mask == mask for mask in controls) % 2) << address
               for address in range(1 << width))


def replay(width, gates, program, target):
    # Independent scalar interpreter. Execute every opcode on both payload inputs.
    for address in range(1 << width):
        for initial in (0, 1):
            bit = initial
            for opcode in program:
                if all((address >> wire) & 1 for wire in gates[opcode]):
                    bit = 1 - bit
            if bit != (initial ^ ((target >> address) & 1)):
                return False
    return True


def run_width(width, seed):
    gates = make_language(width, random.Random(seed + 100 * width))
    count = len(gates)
    train_rng = random.Random(seed + 100 * width + 1)
    test_rng = random.Random(seed + 100 * width + 2)
    control_rng = random.Random(seed + 100 * width + 3)
    seen = set()
    lengths = defaultdict(int)

    def demonstrations():
        for _ in range(20 * count):
            program = train_rng.sample(range(count), train_rng.choice((2, 3)))
            seen.add(program_mask(program))
            lengths[len(program)] += 1
            yield program, target_stream(width, gates, program)

    signatures, reader, cost = learn(count, demonstrations())
    cost["lengths"] = dict(lengths)
    cost["observed_bits"] = cost["training_programs"] * (1 << width)
    rows = []
    for depth in DEPTHS:
        for _ in range(CASES):
            while True:
                hidden = test_rng.sample(range(count), depth)
                mask = program_mask(hidden)
                if mask not in seen:
                    seen.add(mask)
                    break
            target = target_stream(width, gates, hidden)
            before = reader.row_xors
            candidate = reader.decode(target)
            work = reader.row_xors - before
            good = candidate is not None and replay(width, gates, candidate, target)
            baseline, edges = bidirectional(target, signatures, EDGE_CAP)
            search_good = baseline is not None and replay(width, gates, baseline, target)
            if not good or (baseline is not None and not search_good):
                raise RuntimeError("certificate audit failed")
            if replay(width, gates, candidate[1:], target):
                raise RuntimeError("accepted damaged certificate")
            rows.append(dict(depth=depth, target=hex(target), hidden=hidden,
                             certificate=candidate, verified=good, reader_xors=work,
                             bfs_certificate=baseline, bfs_verified=search_good, bfs_edges=edges))

    controls = []
    for kind in ("random_table", "cubic_perturbation"):
        for j in range(CASES):
            if kind == "random_table":
                target = control_rng.getrandbits(1 << width)
            else:
                triple = control_rng.sample(range(width), 3)
                cubic = target_stream(width, [triple], [0])
                target = int(rows[j]["target"], 16) ^ cubic
            program = reader.decode(target)
            verified = program is not None and replay(width, gates, program, target)
            if program is not None and not verified:
                raise RuntimeError("control produced an invalid certificate")
            controls.append(dict(kind=kind, target=hex(target), certificate=program,
                                 verified=verified))
    return dict(width=width, opcodes=count, training=cost, cases=rows, controls=controls)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20261129)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = dict(seed=args.seed, bfs_edge_cap=EDGE_CAP,
                  widths=[run_width(n, args.seed) for n in WIDTHS])
    for group in report["widths"]:
        print(f"width {group['width']}, training {group['training']}")
        for d in DEPTHS:
            cases = [r for r in group["cases"] if r["depth"] == d]
            print(f"  depth {d}: reader {sum(r['verified'] for r in cases)}/{CASES}, "
                  f"BFS {sum(r['bfs_verified'] for r in cases)}/{CASES}, median work "
                  f"{median(r['reader_xors'] for r in cases):g} row XORs / "
                  f"{median(r['bfs_edges'] for r in cases):g} edges")
        print("  controls with verified certificates:", sum(c["verified"] for c in group["controls"]))
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
