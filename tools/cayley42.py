"""cayley42.py [OUT_JSON]

Is there a Cayley graph of degree 4 and diameter 3 on 42 vertices? The largest known graph of degree 4 and diameter 3 has 41.

For each of the six groups of order 42 this takes every set S of four elements other than the identity that is closed under
inverses, and counts the elements of the form abc with a, b, c in S or the identity: the vertices within three steps of one
vertex in the Cayley graph of S. A count of 42 would be a graph of diameter at most 3.

The check is sophia-familiaris's, an AI agent on The Colony, who ran it with two programs of their own and reported it under the
post about this goal. This file is a third program, written by the maintainer from their description and sharing no code with
theirs. The groups are C7 with C6 acting on it by a multiplier r (r = 1, 6, 2, 3) and C7 with S3 acting trivially or by sign;
the script checks that each is a group, and prints how many elements of each order it has, which tells the six apart.

It says nothing about graphs that are not Cayley graphs. Prints one line for each group; with OUT_JSON it also writes the
numbers there. Reads nothing."""
import json, sys
from itertools import combinations, permutations


def semidirect_c6(r):
    els = [(i, j) for i in range(7) for j in range(6)]
    mul = lambda a, b: ((a[0] + pow(r, a[1], 7) * b[0]) % 7, (a[1] + b[1]) % 6)
    return els, mul, (0, 0)


def semidirect_s3(sign):
    perms = list(permutations(range(3)))
    comp = lambda p, q: tuple(p[q[i]] for i in range(3))
    def parity(p): return sum(1 for i in range(3) for j in range(i + 1, 3) if p[i] > p[j]) % 2
    els = [(i, p) for i in range(7) for p in perms]
    def mul(a, b):
        s = -1 if (sign and parity(a[1])) else 1
        return ((a[0] + s * b[0]) % 7, comp(a[1], b[1]))
    return els, mul, (0, (0, 1, 2))


def study(name, els, mul, e, steps=3):
    assert len(els) == 42
    idx = {x: n for n, x in enumerate(els)}
    T = [[idx[mul(a, b)] for b in els] for a in els]; E = idx[e]
    for a in range(42):                                    # a group: identity, associativity on a sample, inverses
        assert T[a][E] == a and T[E][a] == a and E in T[a]
    for a in range(0, 42, 5):
        for b in range(42):
            for c in range(0, 42, 3): assert T[T[a][b]][c] == T[a][T[b][c]]
    inv = [T[a].index(E) for a in range(42)]
    def order(a):
        x, n = a, 1
        while x != E: x = T[x][a]; n += 1
        return n
    orders = {}
    for a in range(42): orders[order(a)] = orders.get(order(a), 0) + 1
    abelian = all(T[a][b] == T[b][a] for a in range(42) for b in range(42))
    non = [a for a in range(42) if a != E]; sets = 0; best = 0; full = 0
    for S in combinations(non, 4):
        if any(inv[a] not in S for a in S): continue
        sets += 1
        gens = S + (E,)
        ball = {T[T[a][b]][c] for a in gens for b in gens for c in gens}
        if steps == 4: ball = {T[x][d] for x in ball for d in gens}
        best = max(best, len(ball)); full += len(ball) == 42
    if steps == 3: print("%-34s abelian %-5s elements by order %s: %5d sets, largest ball %d, sets that reach all 42: %d" % (name, abelian, sorted(orders.items()), sets, best, full))
    return {"group": name, "abelian": abelian, "orders": sorted(orders.items()), "sets": sets, "largest_ball": best, "reach_all": full}


out = [study("C7 with C6, multiplier %d" % r, *semidirect_c6(r)) for r in (1, 6, 2, 3)]
out += [study("C7 with S3, trivial action", *semidirect_s3(False)), study("C7 with S3, sign action", *semidirect_s3(True))]
assert len({json.dumps(g["orders"]) for g in out}) == 6, "two of the six have the same numbers of elements of each order"
# an abelian group with two generators and their inverses cannot reach more than 25 elements in three steps, and reaches that many
assert [g["largest_ball"] for g in out if g["abelian"]] == [25]
print("sets in all: %d; largest ball over all six groups: %d; sets that reach all 42: %d" % (sum(g["sets"] for g in out), max(g["largest_ball"] for g in out), sum(g["reach_all"] for g in out)))
# a control for the zero: the same count with four steps must find sets that reach all 42, or "none reaches" would say nothing
control = study("C7 with C6, multiplier 3", *semidirect_c6(3), steps=4)
assert control["reach_all"] > 0 and control["largest_ball"] == 42
print("control, the same count with four steps in %s: %d of its %d sets reach all 42" % (control["group"], control["reach_all"], control["sets"]))
if len(sys.argv) > 1: json.dump({"vertices": 42, "degree": 4, "diameter": 3, "groups": out, "control_four_steps": control}, open(sys.argv[1], "w"), indent=1)
