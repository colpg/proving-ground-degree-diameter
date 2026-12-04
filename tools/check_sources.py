#!/usr/bin/env python3
"""Watch the current strict thresholds N(d,k) > R, in both directions.

0: no settlement found in these sources; 1: a threshold appears settled;
2: incomplete or conflicting evidence. No verdict or standing is changed here.
Use --registry FILE --tree FILE --table FILE to replay saved inputs offline.
"""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from http.client import HTTPException
import io
import json
import os
from pathlib import Path
import re
import sys
import tomllib
import urllib.request

REGISTRY = "https://raw.githubusercontent.com/daniel-munro/leaps-in-bounds/main/literature/bounds/degree-diameter.csv"
TREE = "https://api.github.com/repos/daniel-munro/leaps-in-bounds/git/trees/main?recursive=1"
TABLE = "https://web.mat.upc.edu/francesc.comellas/delta-d/table_degree_diameter.html"
PROBLEMS = Path(__file__).resolve().parents[1] / "proving-ground" / "problems"


@dataclass
class Bounds:
    lower: int | None = None
    upper: int | None = None

    def add(self, lower=None, upper=None):
        if lower is not None:
            self.lower = lower if self.lower is None else max(self.lower, lower)
        if upper is not None:
            self.upper = upper if self.upper is None else min(self.upper, upper)

    def __str__(self):
        return f"{self.lower or '?'}..{self.upper or '?'}"


def read_source(path, url):
    if path:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    headers = {"User-Agent": "degree-diameter-source-check"}
    if url == TREE and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def literature_records(text):
    records = {}
    rows = csv.DictReader(io.StringIO(text))
    if not {"constant", "lower_bound", "upper_bound"}.issubset(rows.fieldnames or []):
        raise ValueError("registry CSV is missing its bound columns")
    for row in rows:
        m = re.fullmatch(r"degree-diameter-(\d+)-(\d+)", row["constant"])
        if m:
            pair = tuple(map(int, m.groups()))
            lo, hi = (row[col].strip() for col in ("lower_bound", "upper_bound"))
            records.setdefault(pair, Bounds()).add(int(lo) if lo else None, int(hi) if hi else None)
    return records


def certificate_records(tree):
    if tree.get("truncated") is not False or not isinstance(tree.get("tree"), list):
        raise ValueError("missing or truncated registry certificate tree")
    records = {}
    for e in tree["tree"]:
        m = re.fullmatch(r"certificates/degree-diameter/degree-diameter-(\d+)-(\d+)-(lower|upper)-(\d+)\.yml",
                         e["path"])
        if m and e.get("type", "blob") == "blob":
            d, k, side, value = m.groups()
            records.setdefault((int(d), int(k)), Bounds()).add(**{side: int(value)})
    return records


class ComellasTable(HTMLParser):
    """Only bold record digits inside a general-graph table cell denote optimality.

    Both <b><a>10</a></b> and <a><b>15</b></a> occur. A bold label or Cayley
    asterisk beside a plain number is not an upper bound.
    """
    def __init__(self):
        super().__init__()
        self.records = {}
        self.in_cell = False
        self.bold = 0
        self.pair = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            self.in_cell, self.bold, self.pair = True, 0, None
        elif self.in_cell and tag in ("b", "strong"):
            self.bold += 1
        elif self.in_cell and tag == "a":
            href = (dict(attrs).get("href") or "").strip()
            m = re.fullmatch(r"(?:\./)?desc_g/desc_g(\d+)\.html#(\d+)", href, re.I)
            if m:
                k, anchor = m.groups()
                if anchor.endswith(k) and len(anchor) > len(k):
                    self.pair = (int(anchor[:-len(k)]), int(k))
                    self.parts = []

    def handle_data(self, data):
        if self.pair:
            self.parts.append((data, self.bold > 0))

    def handle_endtag(self, tag):
        if tag == "a" and self.pair:
            number = "".join("".join(s.split()) for s, _ in self.parts).strip("*∗")
            if not re.fullmatch(r"[0-9]+", number):
                raise ValueError(f"unrecognised Comellas record for {self.pair}")
            optimal = all(bold for s, bold in self.parts if any(c.isdigit() for c in s))
            self.records.setdefault(self.pair, Bounds()).add(int(number), int(number) if optimal else None)
            self.pair = None
        elif tag in ("b", "strong") and self.in_cell:
            self.bold = max(0, self.bold - 1)
        elif tag == "td":
            self.in_cell, self.bold, self.pair = False, 0, None


def table_records(text):
    legend = " ".join(re.sub("<[^>]*>", " ", text).lower().split())
    if "entries in boldface are optimal" not in legend:
        raise ValueError("Comellas table no longer identifies boldface entries as optimal")
    parser = ComellasTable()
    parser.feed(text)
    parser.close()
    return parser.records


def thresholds(paths):
    top = {}
    for path in paths:
        m = re.fullmatch(r"dd_(\d+)_(\d+)_gt_(\d+)\.toml", path.name)
        d, k, n = map(int, m.groups())
        if (d, k) not in top or n > top[d, k][0]:
            with path.open("rb") as f:
                manifest = tomllib.load(f)
            # Choose the newest threshold BEFORE checking its standing/withdrawal.
            # Otherwise retiring it could bring an older target back every day.
            level = manifest.get("level")
            standing = manifest.get("standing", "open" if level == "open" else "known")
            if (level not in ("open", "warm-up", "solid", "hard") or standing not in ("known", "open")
                    or (level == "open" and standing != "open")):
                raise ValueError(f"{path.name}: unrecognised level/standing {level!r}/{standing!r}")
            top[d, k] = n, standing == "open" and not manifest.get("withdrawn")
    if not top:
        raise ValueError("no record problem found")
    return {pair: n for pair, (n, active) in top.items() if active}


def compare(top, literature, certs, table):
    settled = errors = 0
    for (d, k), target in sorted(top.items()):
        pair = d, k
        lit, cert, tab = (source.get(pair, Bounds()) for source in (literature, certs, table))
        known = Bounds()
        for bounds in (lit, cert, tab):
            known.add(bounds.lower, bounds.upper)
        lo, hi = known.lower, known.upper
        problem = f"dd_{d}_{k}_gt_{target}"
        detail = f"{problem}: literature {lit}; certificates {cert}; Comellas {tab}"
        missing = []
        if lo is None or lo < target:
            missing.append("no source corroborates the stated record")
        if lit.upper is None and cert.upper is None:
            missing.append("no registry upper bound")
        if 3 <= d <= 16 and 2 <= k <= 10 and tab.lower is None:
            missing.append("expected Comellas cell missing")
        if missing:
            print(f"INCOMPLETE {detail}: {'; '.join(missing)}")
            errors += 1
        if hi is not None and hi < max(target, lo or 0):
            state, reason = "CONFLICT", f"upper {hi} is below a recorded graph; do not infer a verdict"
            errors += 1
        elif lo is not None and lo > target:
            state, reason = "MOVED", f"a graph of order {lo} exceeds {target}"
            if lo == hi:
                reason += "; its new order is also reported optimal (no successor)"
            settled += 1
        elif hi == target and lo == target:
            state, reason = "OPTIMAL", f"upper {hi} matches the record; no larger graph (no successor)"
            settled += 1
        else:
            if not missing:
                print(f"UNCHANGED {detail}")
            continue
        print(f"{state} {detail}: {reason}. https://leapsinbounds.org/constants/degree-diameter-{d}-{k}/")
    print(f"{settled} of {len(top)} thresholds appear settled; data problems: {errors}")
    return 2 if errors else 1 if settled else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("registry", "table", "tree"):
        parser.add_argument("--" + name, metavar="FILE")
    args = parser.parse_args()
    print("Source check at", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
    try:
        top = thresholds(PROBLEMS.glob("dd_*_gt_*.toml"))
    except (OSError, ValueError) as e:
        print(f"INCOMPLETE goal manifests: {e}")
        return 2
    sources = []
    for label, path, url, parse in (
        ("registry literature", args.registry, REGISTRY, literature_records),
        ("registry certificates", args.tree, TREE, lambda text: certificate_records(json.loads(text))),
        ("Comellas", args.table, TABLE, table_records),
    ):
        try:
            source = parse(read_source(path, url))
            if len(source) < 20 or source.get((3, 2)) != Bounds(10, 10):
                raise ValueError("expected at least 20 pairs and the known Petersen optimum (3,2)=10")
            sources.append(source)
        except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError, csv.Error) as e:
            print(f"INCOMPLETE {label}: {e}")
            sources.append({})
    code = compare(top, *sources)
    return code if all(sources) else 2  # still report credible findings from the other source


if __name__ == "__main__":
    sys.exit(main())
