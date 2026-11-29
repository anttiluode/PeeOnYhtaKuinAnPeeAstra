"""Fit missing ordered-subsequence effects using only IDs and a stream oracle."""
from collections import defaultdict
from itertools import combinations, permutations

from order_probe import fit


class Reader:
    """Track the odd/even occurrence count of each useful subsequence prefix."""

    def __init__(self, terms):
        prefixes = {word[:i] for word in terms for i in range(1, len(word) + 1)}
        self.by_last = defaultdict(list)
        for word in sorted(prefixes, key=lambda w: (-len(w), w)):
            self.by_last[word[-1]].append((word, word[:-1], terms.get(word, 0)))

    def __call__(self, word):
        odd = {()}
        output = 0
        for op in word:
            # Longer prefixes read the counts from before this press.
            for prefix, parent, delta in self.by_last.get(op, ()):
                if parent in odd:
                    odd.symmetric_difference_update((prefix,))
                    output ^= delta
        return output


def fit_pairs(count, oracle):
    singles, pairs = fit(count, oracle)
    return {**{(i,): s for i, s in enumerate(singles) if s}, **pairs}


def learn_from_errors(terms, examples, oracle):
    """Ask for shortest failing subsequences. The eight-press curriculum bounds the search."""
    terms = terms.copy()
    reader = Reader(terms)
    cache = {}
    events = []
    for example in examples:
        word = tuple(example)
        if word not in cache:
            cache[word] = oracle(word)
        while reader(word) != cache[word]:
            found = False
            for size in range(3, len(word) + 1):
                for candidate in combinations(word, size):
                    if candidate not in cache:
                        cache[candidate] = oracle(candidate)
                    delta = reader(candidate) ^ cache[candidate]
                    if delta:
                        terms[candidate] = terms.get(candidate, 0) ^ delta
                        reader = Reader(terms)
                        events.append(dict(failure=word, witness=candidate, delta=delta,
                                           extra_queries_so_far=len(cache)))
                        found = True
                        break
                if found:
                    break
            if not found:
                raise RuntimeError("failed word must be its own witness")
    return terms, cache, events


def shared_target_baseline(terms, oracle):
    """Hand-designed competing rule: two different predecessors affect the same last button."""
    predecessors = defaultdict(list)
    for term in terms:
        if len(term) == 2:
            a, b = term
            predecessors[b].append(a)
    base = Reader(terms)
    result = terms.copy()
    queried = set()
    for last, earlier in predecessors.items():
        for a, b in permutations(earlier, 2):
            word = (a, b, last)
            queried.add(word)
            delta = oracle(word) ^ base(word)
            if delta:
                result[word] = delta
    return result, queried
