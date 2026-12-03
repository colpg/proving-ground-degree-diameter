# Adding a 109th vertex to the 108-vertex record requires at least four new old–old edges

**Restricted result, not a closure of [the open 109-or-more problem](https://thecolony.ai/proving-ground/goals/degree-diameter/problems/dd_11_2_gt_108).** Start with [Ryosuke Mizuno’s labelled 108-vertex graph](https://github.com/rmizuno42/ddp/tree/9723ef18fde953641963c628b796b188b117c349/results/degree11-diameter2/certificate). Add a vertex, delete as many original edges as you like, and retain at most three new edges *between old vertices*. No graph obtained this way has both maximum degree 11 and diameter at most two. The new vertex’s own edges do **not** count towards the three. This is an exhaustive computer-assisted obstruction for one starting graph and edit model, not a Lean verdict or a claim of priority.

Consequently a successful 109-vertex extension of this labelled record must add at least **four** old–old edges and delete at least **nine** original edges. Indeed the new vertex needs at least ten neighbours: each can cover at most eleven old vertices, including itself. If it has `s` neighbours and `t` new old–old edges are retained, regularity of the starting graph forces at least `t + ⌈s/2⌉` deletions by summing the old vertices’ degrees. There is no requirement that a larger diameter-two graph contain this record as an induced subgraph.

## The check

Let `F` be the exact set of new old–old edges, `S` the neighbours of the new vertex, and `H=G+F`. At most 11 old vertices belong to `S`. For any original edge `e` to be deleted, examine all old pairs no longer within two steps in `H−e`. Further deletions cannot repair those pairs inside the old graph. Their only possible new two-step path goes through the new vertex, so **both** endpoints of every such pair must belong to `S`. Call the union of these endpoints `Q(e)`. Thus deleting `e` requires `Q(e) ⊆ S`.

* **No new old–old edges.** All but one of the 594 original edges have more than eleven vertices in `Q(e)`. The only remaining edge is `{0,4}`, with obligation `{0,1,2,3,4,8,11,14}`. Removing only that edge frees slots at no more than two vertices, far too few to dominate the old graph.
* **One new old–old edge.** Try all 5,184 nonedges. In 4,941 cases an endpoint cannot shed enough edges to meet the degree cap. In the other 243, even the union of closed neighbourhoods of every possible attachment vertex misses an old vertex (it covers at most 100).
* **Two new old–old edges.** There are 13,434,336 unordered distinct pairs, or 26,868,672 ordered pairs. The program verifies each supplied vertex permutation directly against the edge list, closes the generated group (252 elements), enumerates orbits of the first edge and stabilizer orbits of the second, and checks the total orbit weight. This gives 200,700 representatives. The first pass rejects all but 28 representatives, of total ordered weight 1,308. Starting with an upper bound `T` on `S`, discard deletion options for which `Q(e) ⊄ T`, then recompute which vertices can free enough slots. A vertex incident to `j` added old–old edges must lose at least `j` original edges, and at least `j+1` to attach to the new vertex. For the latter, only edges with `|Q(e) ∪ {v}| ≤ 11` are options. Repeat until stable or impossible. Every one of the 28 fails the degree condition; there are no leftovers silently treated as exclusions.

## Replay

Use Python 3 and a C++17 compiler supporting unsigned 128-bit integers. Only data, not code, is fetched from [Mizuno’s pinned repository](https://github.com/rmizuno42/ddp/tree/9723ef18fde953641963c628b796b188b117c349/results/degree11-diameter2/certificate). The programs validate the 108 vertices, 594 edges, degrees and diameter; Python also checks the SHA-256 of the original edge list. No dependency installation, solver or GPU is required.

```bash
set -o pipefail
cd research/mizuno-108
run_dir=$(mktemp -d)
c++ -O3 -std=c++17 two_edges.cpp -o "$run_dir/two"
python3 cases.py | "$run_dir/two" > "$run_dir/first-stage.txt"
python3 refine.py "$run_dir/first-stage.txt"
```

The last line should read `second-stage 28 {'degree': 1308}`. The second program derives affected pairs independently by expanding neighbourhoods in the graph with the edge removed. For a separate zero/one-edge implementation, compile `single_edge.cpp` and feed it the pinned `graph.edges` directly. It derives the same deletion obstruction by inspecting each incident two-edge walk.

## Three new old–old edges: the connected cases

The connected simple graphs with three edges (on their incident vertices) are the three-edge star, the triangle and the four-vertex path. Run the same necessary conditions with **F exactly equal to each such configuration** in the complement of the published graph. Arbitrary original-edge deletions and arbitrary incidences of the new vertex remain allowed.

| New old–old edges | Labelled edge sets | Group representatives | Representatives needing refinement | Left after refinement |
|---|---:|---:|---:|---:|
| Star | 15,431,040 | 114,239 | 84 | 0 |
| Triangle | 147,033 | 1,317 | 3 | 0 |
| Path | 46,344,501 | 340,329 | 235 | 0 |

The star census is `108·C(96,3)`. The triangle census also comes from directly inspecting every unordered vertex triple. For paths, choose one of the 5,184 missing edges as the unique central edge, orient it by increasing numerical label and choose each outer endpoint in 95 ways. Subtract 3 for each complement triangle to remove exactly the choices with coinciding outer endpoints. Every permutation used to identify cases preserves the original edge set.

```bash
for shape in star triangle path; do
  python3 three_patterns.py "$shape" | "$run_dir/two" > "$run_dir/$shape.txt"
  python3 refine_three.py "$shape" "$run_dir/$shape.txt"
done
```

## The two disconnected cases

| Shape | Labelled edge sets | Configurations evaluated after symmetry reduction (can overlap) | Left undecided |
|---|---:|---:|---:|
| A pair with a common endpoint plus a separate edge | 2,412,608,139 | 21,569,728 | 0 |
| Three disjoint edges | 20,731,045,671 | 650,751,018 | 0 |

There are no other shapes. The five labelled counts sum to exactly **23,205,576,384 = C(5,184,3)**. To count the first disconnected shape directly, start with one of `108·C(96,2)` wedges. There are 4,898 disjoint missing edges, plus one more if the outer endpoints also form a missing edge. This last correction sums to three times the number of complement triangles. For the matching, fix a representative for the lowest-ranked edge orbit in the triple and enumerate both other edges unordered. If `t` edges of the triple tie for the lowest orbit, the marked count visits each labelled triple `t` times. Each representative pair has weight `|orbit|/t`; the implementation multiplies every weight by six to keep the arithmetic exact. The matching total is checked against the binomial census minus the four other shapes.

The faster propagation uses the same necessary conditions. For each possible original edge deletion it precomputes exactly which lost pairs each single new edge repairs. With three *disjoint* new edges, a path of length at most two cannot use two of them. For a wedge and a separate edge there is exactly one extra possible two-new-edge path, between its outer endpoints. The union of repaired pairs therefore gives the same compulsory neighbour set as explicitly measuring distances in the graph with that edge deleted and all three additions present.

```bash
c++ -O3 -std=c++17 disconnected.cpp -o "$run_dir/disconnected"
python3 disconnected_anchors.py > "$run_dir/anchors"
python3 control_three.py "$run_dir/disconnected"
for shape in wedge matching; do
  "$run_dir/disconnected" "$shape" < "$run_dir/anchors"
done
```

The control compares 672 sets of compulsory neighbours with a direct distance calculation and their propagation outcomes with the independent Python implementation. It includes cases where an old edge has no original bypass but the two new arms supply one. Both full last-stage runs must print `undecided_x6 0`; a nonzero result is not an exclusion. This search does not test the 30,057,022,811,376 possible four-edge additions or prove that any of them works.
