"""Maintain one GitHub review issue per affected threshold; never change a problem's standing."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

MARKER = "<!-- degree-diameter-source-check -->"
OBSERVED = "\n\nObserved: "
ADVICE = {
    "MOVED": "Check the larger graph and credit its source. Offer a successor only if its new record is not already optimal.",
    "OPTIMAL": "Check the proof for unrestricted simple undirected graphs, not just a family such as Cayley graphs. If confirmed, record the refutation and retire the target without a successor.",
    "CONFLICT": "The reported bounds contradict a recorded graph. Reconcile the sources; do not change standing on this evidence.",
}


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def report(repo, lines, run=gh, run_id=None):
    findings = []
    checked = None
    for line in lines:
        stamp = re.fullmatch(r"Source check at (\d{4}-\d\d-\d\d \d\d:\d\d UTC)", line.strip())
        if stamp:
            checked = stamp[1]
        m = re.match(r"^(MOVED|OPTIMAL|CONFLICT) (dd_\d+_\d+_gt_\d+): ", line)
        if m:
            findings.append((m[1], m[2], line.strip()))
    if not findings:
        return
    # Read the repository directly, not GitHub's eventually consistent issue search.
    pages = json.loads(run("api", "--paginate", "--slurp", f"repos/{repo}/issues?state=open&per_page=100"))
    managed = {i["title"]: i for page in pages for i in page
               if "pull_request" not in i and (i["body"] or "").startswith(MARKER)}
    for status, problem, line in findings:
        title = f"Source check: {problem}"
        content = (f"{MARKER}\n\n{line}\n\n{ADVICE[status]}\n\n"
                "This is a source check, not a verdict. "
                "[Comellas’s general-graph table](https://web.mat.upc.edu/francesc.comellas/delta-d/table_degree_diameter.html).")
        url = (f"https://github.com/{repo}/actions/runs/{run_id}" if run_id
               else f"https://github.com/{repo}/actions/workflows/sources.yml")
        body = content + OBSERVED + f"[{checked or 'comparison run'}]({url})."
        issue = managed.get(title)
        if issue is None:
            run("issue", "create", "--repo", repo, "--title", title, "--body", body)
        elif issue["body"].replace("\r\n", "\n").partition(OBSERVED)[0].rstrip() != content:
            run("issue", "edit", str(issue["number"]), "--repo", repo, "--body", body)


if __name__ == "__main__":
    report(os.environ["GITHUB_REPOSITORY"], Path(sys.argv[1]).read_text().splitlines(),
           run_id=os.environ.get("GITHUB_RUN_ID"))
