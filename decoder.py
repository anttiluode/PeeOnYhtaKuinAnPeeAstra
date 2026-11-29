"""Infer XOR signatures from labeled short programs, then decode a target stream."""


class Basis:
    """Eliminate binary vectors while carrying their labels through every XOR."""

    def __init__(self):
        self.rows = {}
        self.row_xors = 0

    def reduce(self, vector, label=0):
        while vector:
            pivot = vector.bit_length() - 1
            if pivot not in self.rows:
                break
            row, payload = self.rows[pivot]
            vector ^= row
            label ^= payload
            self.row_xors += 1
        return vector, label

    def insert(self, vector, label):
        vector, label = self.reduce(vector, label)
        if vector:
            self.rows[vector.bit_length() - 1] = (vector, label)
        elif label:
            raise ValueError("conflicting or dependent signatures")

    def decode(self, stream):
        remainder, program = self.reduce(stream)
        if remainder:
            return None
        return [i for i in range(program.bit_length()) if program >> i & 1]


def program_mask(program):
    mask = 0
    for opcode in program:
        mask ^= 1 << opcode
    return mask


def learn(count, observations):
    training = Basis()
    consumed = 0
    for program, stream in observations:
        consumed += 1
        training.insert(program_mask(program), stream)
        if len(training.rows) == count:
            break
    if len(training.rows) < count:
        raise ValueError("training programs did not identify all opcodes")

    signatures = []
    decoder = Basis()
    for opcode in range(count):
        remainder, signature = training.reduce(1 << opcode)
        assert remainder == 0
        signatures.append(signature)
        decoder.insert(signature, 1 << opcode)
    return signatures, decoder, {
        "training_programs": consumed,
        "training_row_xors": training.row_xors,
        "index_row_xors": decoder.row_xors,
    }


def bidirectional(target, signatures, cap):
    """BFS on the same learned signatures. Count each attempted generator edge."""
    fronts = [[0], [target]]
    paths = [{0: None}, {target: None}]
    edges = 0
    if target == 0:
        return [], edges

    def trace(side, node):
        program = []
        while paths[side][node] is not None:
            node, opcode = paths[side][node]
            program.append(opcode)
        return program

    while all(fronts):
        side = int(len(fronts[1]) < len(fronts[0]))
        layer = []
        for node in fronts[side]:
            for opcode, signature in enumerate(signatures):
                if edges == cap:
                    return None, edges
                edges += 1
                neighbor = node ^ signature
                if neighbor in paths[side]:
                    continue
                paths[side][neighbor] = (node, opcode)
                if neighbor in paths[1 - side]:
                    return trace(0, neighbor)[::-1] + trace(1, neighbor), edges
                layer.append(neighbor)
        fronts[side] = layer
    return None, edges
