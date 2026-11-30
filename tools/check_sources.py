#!/usr/bin/env python3
"""check_sources.py [--registry FILE] [--table FILE] [--tree FILE]

Has a record moved? Each problem `dd_<d>_<k>_gt_<N>` of this goal says that N is the largest number of vertices
known for the pair (d, k). This script reads the two sources again:

  * the registry Leaps in Bounds: literature/bounds/degree-diameter.csv at the head of its main branch, and its
    certificates, which can hold a larger graph than that table has yet (the larger of the two counts);
  * Francesc Comellas's table of the largest known (degree, diameter) graphs;

and compares. It prints one line for each problem. It exits 0 when no source has a larger number than a problem
names, 1 when one has (the problem then asks a question that somebody has answered, and the maintainer has to
add its successor and say so), and 2 when a source could not be read or understood, which is not a clean bill.

With --registry, --table or --tree it reads a saved copy instead of fetching, which is how it is tested.
Standard library only."""
import json, csv, glob, io, os, re, sys, urllib.request

REGISTRY = "https://raw.githubusercontent.com/daniel-munro/leaps-in-bounds/main/literature/bounds/degree-diameter.csv"
TABLE = "https://web.mat.upc.edu/francesc.comellas/delta-d/table_degree_diameter.html"
HERE = os.path.dirname(os.path.abspath(__file__))


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; generic-client)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def fetch_tree():
    """The list of every file of the registry's repository at the head of its main branch, from GitHub's API. The
    registry's certificates are files named <constant>-<lower|upper>-<value>.yml, and a certificate can hold a bound
    that its table of the literature does not have yet."""
    headers = {"User-Agent": "generic-client", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"): headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com/repos/daniel-munro/leaps-in-bounds/git/trees/main?recursive=1", headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def certificates(tree, family, side):
    """The registry's certificates of one family and one side, by constant: every value a certificate claims."""
    out = {}
    for e in tree.get("tree", []):
        m = re.fullmatch(r"certificates/%s/(.+)-%s-(\d+)\.yml" % (re.escape(family), side), e.get("path", ""))
        if m: out.setdefault(m.group(1), []).append(int(m.group(2)))
    return out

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
    try:
        tree = json.loads(open(arg("--tree"), encoding="utf-8").read()) if arg("--tree") else fetch_tree()
    except Exception as e:
        print("the registry's list of files could not be read: %s" % e); return 2
    certs = certificates(tree, "degree-diameter", "lower")
    if tree.get("truncated") or len(certs) < 20:
        print("the registry's list of files was read but not understood: %d constants with a certificate, truncated %s" % (len(certs), tree.get("truncated"))); return 2
    for name, values in certs.items():
        m = re.fullmatch(r"degree-diameter-(\d+)-(\d+)", name)
        if m: key = (int(m.group(1)), int(m.group(2))); reg[key] = max(reg.get(key, 0), max(values))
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
