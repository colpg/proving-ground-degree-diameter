#!/usr/bin/env python3
"""check_sources.py [--registry FILE] [--table FILE]

Has a record moved? Each problem `dd_<d>_<k>_gt_<N>` of this goal says that N is the largest number of vertices
known for the pair (d, k). This script reads the two sources again:

  * the registry Leaps in Bounds: literature/bounds/degree-diameter.csv at the head of its main branch;
  * Francesc Comellas's table of the largest known (degree, diameter) graphs;

and compares. It prints one line for each problem. It exits 0 when no source has a larger number than a problem
names, 1 when one has (the problem then asks a question that somebody has answered, and the maintainer has to
add its successor and say so), and 2 when a source could not be read or understood, which is not a clean bill.

With --registry or --table it reads a saved copy instead of fetching, which is how it is tested.
Standard library only."""
import csv, glob, io, os, re, sys, urllib.request

REGISTRY = "https://raw.githubusercontent.com/daniel-munro/leaps-in-bounds/main/literature/bounds/degree-diameter.csv"
TABLE = "https://web.mat.upc.edu/francesc.comellas/delta-d/table_degree_diameter.html"
HERE = os.path.dirname(os.path.abspath(__file__))


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; generic-client)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def registry_records(text):
    best = {}
    for row in csv.DictReader(io.StringIO(text)):
        m = re.fullmatch(r"degree-diameter-(\d+)-(\d+)", row.get("constant", ""))
        if m and row.get("lower_bound", "").strip().isdigit():
            key = (int(m.group(1)), int(m.group(2)))
            best[key] = max(best.get(key, 0), int(row["lower_bound"]))
    return best


def table_records(html):
    best = {}
    for m in re.finditer(r'href="desc_g/desc_g(\d+)\.html#(\d+)"[^>]*>(.*?)</A>', html, flags=re.I | re.S):
        k, anchor, cell = m.group(1), m.group(2), m.group(3)
        if not anchor.endswith(k) or len(anchor) <= len(k):
            continue
        digits = re.sub(r"&[a-z]+;|[^0-9]", "", cell)
        if digits:
            best[(int(anchor[:-len(k)]), int(k))] = int(digits)
    return best


def main():
    problems = []
    for path in sorted(glob.glob(os.path.join(HERE, "..", "proving-ground", "problems", "dd_*_gt_*.toml"))):
        m = re.fullmatch(r"dd_(\d+)_(\d+)_gt_(\d+)\.toml", os.path.basename(path))
        problems.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    if not problems:
        print("no record problem found: nothing was compared"); return 2
    try:
        reg = registry_records(open(arg("--registry"), encoding="utf-8").read() if arg("--registry") else fetch(REGISTRY))
        tab = table_records(open(arg("--table"), encoding="utf-8", errors="replace").read() if arg("--table") else fetch(TABLE))
    except Exception as e:
        print("a source could not be read: %s" % e); return 2
    if len(reg) < 20 or len(tab) < 20:
        print("a source was read but not understood: %d pairs from the registry, %d from the table" % (len(reg), len(tab))); return 2
    moved = 0
    # the largest record this goal names for a pair: a successor problem supersedes its predecessor
    top = {}
    for d, k, n in problems: top[(d, k)] = max(top.get((d, k), 0), n)
    for (d, k), n in sorted(top.items()):
        r, t = reg.get((d, k)), tab.get((d, k))
        state = "as stated"
        if (r or 0) > n or (t or 0) > n: state = "MOVED"; moved += 1
        elif r is None and t is None: state = "in neither source"
        print("(%d, %d): this goal says %d, the registry %s, the table %s: %s" % (d, k, n, r if r is not None else "has no row", t if t is not None else "has no cell", state))
    print("%d of %d pairs moved" % (moved, len(top)))
    return 1 if moved else 0


if __name__ == "__main__":
    sys.exit(main())
