"""Reconstruct a quadratic lamp update and an affine address update from endpoints."""
import argparse
from collections import deque
from itertools import combinations
import json
from pathlib import Path
import random

from decoder import Basis
from order_probe import SEED


def make_board(n):
    terms = [()] + [(i,) for i in range(n)] + list(combinations(range(n), 2))
    gates = [(n, term) for term in terms] + [(i, ()) for i in range(n)]
    gates += [(i, (j,)) for i in range(n) for j in range(n) if i != j]
    random.Random(SEED + n).shuffle(gates)
    return gates


def step(state, gate):
    target, controls = gate
    return state ^ (1 << target) if all(state >> j & 1 for j in controls) else state


def execute(gates, word, state):
    for i in word:
        state = step(state, gates[i])
    return state


def replay_table(n, gates, word):
    # Independent bit-plane interpreter. One bit per initial configuration.
    size = 1 << (n + 1)
    wires = [sum(((s >> i) & 1) << s for s in range(size)) for i in range(n + 1)]
    for op in word:
        target, controls = gates[op]
        trigger = (1 << size) - 1
        for j in controls:
            trigger &= wires[j]
        wires[target] ^= trigger
    return tuple(wires)


def fit(n, count, primitive, order):
    """primitive(op, state) is the only access to the board in calibration."""
    lamp = 1 << n
    mask = lamp - 1
    cache = {}

    def responses(x):
        if x not in cache:
            cache[x] = [primitive(op, x) for op in range(count)]
        return cache[x]

    # Every supplied lamp monomial triggers at the all-ones address.
    lamp_ops = [i for i, y in enumerate(responses(mask)) if y & lamp]
    sensor_basis = Basis()
    panel = []
    for x in order:
        endpoints = responses(x)
        row = sum(bool(endpoints[op] & lamp) << j for j, op in enumerate(lamp_ops))
        if sensor_basis.reduce(row)[0]:
            sensor_basis.insert(row, 0)
            panel.append(x)
        if len(panel) == len(lamp_ops):
            break
    if len(panel) != len(lamp_ops):
        raise ValueError("lamp effects could not be separated")

    lamp_basis = Basis()
    for op in lamp_ops:
        signature = sum(bool(responses(x)[op] & lamp) << j for j, x in enumerate(panel))
        lamp_basis.insert(signature, 1 << op)

    address_basis = Basis()
    for j, x in enumerate(panel):
        if address_basis.reduce(lamp | x)[0]:
            address_basis.insert(lamp | x, 1 << j)
    coeff = [address_basis.decode(lamp | x) for x in [0] + [1 << j for j in range(n)]]
    if any(c is None for c in coeff):
        raise ValueError("panel does not determine an affine map")

    moves = {}
    for op in range(count):
        if op not in lamp_ops:
            effect = tuple((responses(x)[op] & mask) ^ x for x in panel)
            moves[effect] = op
    flips = [moves[(1 << i,) * len(panel)] for i in range(n)]
    adds = {(j, i): moves[tuple(((x >> j) & 1) << i for x in panel)]
            for i in range(n) for j in range(n) if i != j}
    return panel, lamp_basis, coeff, flips, adds, len(cache) * count


def synthesize(n, model, outputs):
    panel, lamp_basis, coeff, flips, adds, _ = model
    if len(outputs) != len(panel):
        raise ValueError("one endpoint per panel address is required")
    mask = (1 << n) - 1
    script = lamp_basis.decode(sum((y >> n) << i for i, y in enumerate(outputs)))
    if script is None:
        return None
    images = []
    for indices in coeff:
        value = 0
        for index in indices:
            value ^= outputs[index] & mask
        images.append(value)
    offset = images[0]
    columns = [v ^ offset for v in images[1:]]
    rows = [sum(((col >> i) & 1) << j for j, col in enumerate(columns)) for i in range(n)]
    undo = []

    def add(source, dest):
        rows[dest] ^= rows[source]
        undo.append(adds[source, dest])

    for i in range(n):
        if not rows[i] >> i & 1:
            pivot = next((j for j in range(i + 1, n) if rows[j] >> i & 1), None)
            if pivot is None:
                return None
            add(pivot, i)
        for j in range(n):
            if j != i and rows[j] >> i & 1:
                add(i, j)
    # Reject a non-affine address mapping visible on the panel.
    for x, y in zip(panel, outputs):
        addr = offset
        for j, col in enumerate(columns):
            if x >> j & 1:
                addr ^= col
        if addr != y & mask:
            return None
    return script + undo[::-1] + [op for j, op in enumerate(flips) if offset >> j & 1]


def all_behaviors(n, gates):
    ident = tuple(range(1 << (n + 1)))
    perms = [tuple(step(s, g) for s in ident) for g in gates]
    words = {ident: ()}
    queue = deque([ident])
    while queue:
        p = queue.popleft()
        for i, g in enumerate(perms):
            q = tuple(g[y] for y in p)
            if q not in words:
                words[q] = words[p] + (i,)
                queue.append(q)
    return words.values()


def run(n):
    gates = make_board(n)
    mask = (1 << n) - 1
    sensor_rng = random.Random(SEED + 100 * n)

    def addresses():
        visited = set()
        while len(visited) <= mask:
            x = sensor_rng.randrange(1 << n)
            if x not in visited:
                visited.add(x)
                yield x

    model = fit(n, len(gates), lambda op, x: step(x, gates[op]), addresses())
    panel = model[0]
    # Class-aware competitor. Empty, singleton and pair addresses form a full-rank panel.
    low_weight = [sum(1 << j for j in term) for d in range(3)
                  for term in combinations(range(n), d)]
    fixed = fit(n, len(gates), lambda op, x: step(x, gates[op]), low_weight)
    rng = random.Random(SEED + 200 * n)
    words = list(all_behaviors(n, gates)) if n == 2 else [
        rng.choices(range(len(gates)), k=length) for length in (8, 32, 96) for _ in range(24)]
    correct = [0, 0]
    max_script = 0
    for word in words:
        expected = replay_table(n, gates, word)
        for i, reader in enumerate((model, fixed)):
            outputs = [execute(gates, word, x) for x in reader[0]]
            script = synthesize(n, reader, outputs)
            ok = script is not None and replay_table(n, gates, script) == expected
            correct[i] += ok
            if not ok:
                raise RuntimeError("in-family certificate mismatch")
            max_script = max(max_script, len(script))

    # One real invisible program for each possible single-probe deletion.
    witnesses = []
    for j in range(len(panel)):
        word = model[1].decode(1 << j)
        actual = [execute(gates, word, x) ^ x for x in panel]
        if actual != [(1 << n) if i == j else 0 for i in range(len(panel))]:
            raise RuntimeError("invalid deletion witness")
        witnesses.append(word)

    row = dict(deletion_witnesses=witnesses, width=n, opcodes=len(gates), selected_addresses=panel,
               calibration_calls=model[-1], fixed_calibration_calls=fixed[-1],
               panel_size=len(panel), input_states=2 << n, targets=len(words),
               verified=correct[0], fixed_verified=correct[1], max_certificate=max_script)
    if n == 2:
        # Opus C adds a move controlled by both address 0 and the lamp.
        feedback = len(gates)
        extended = gates + [(1, (0, n))]
        flip0 = gates.index((0, ()))
        controls = []
        for word in ([feedback], [flip0, feedback, flip0]):
            outputs = [execute(extended, word, x) for x in panel]
            script = synthesize(n, model, outputs)
            guard = mask | (1 << n)
            agree = execute(extended, word, guard) == execute(gates, script, guard)
            a, b = replay_table(n, extended, word), replay_table(n, gates, script)
            differences = 0
            for av, bv in zip(a, b):
                differences |= av ^ bv
            controls.append(dict(word=word, certificate=script, guard_agrees=agree,
                                 mismatching_inputs=differences.bit_count()))
        row["feedback_controls"] = controls
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = [run(n) for n in (2, 4, 6, 8)]
    for r in report:
        print(r["width"], r["panel_size"], r["calibration_calls"], r["fixed_calibration_calls"],
              r["verified"], r.get("feedback_controls", []))
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
