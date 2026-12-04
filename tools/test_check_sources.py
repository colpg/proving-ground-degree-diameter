import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import check_sources as watch
from check_sources import Bounds
from report_source_findings import report

LEGEND = "<p>Entries in <b>boldface</b> are optimal.</p>"
PAIR = (11, 2)


def cell(d, k, value, before="", after=""):
    return f'<td>{before}<a href="desc_g/desc_g{k}.html#{d}{k}">{value}</a>{after}</td>'


def compare(lit, cert, tab):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = watch.compare({PAIR: 108}, {PAIR: lit}, {PAIR: cert}, {PAIR: tab} if tab else {})
    return rc, out.getvalue()


class SourceParsers(unittest.TestCase):
    def test_literature_takes_strongest_each_way_and_ignores_other_families(self):
        data = ("constant,lower_bound,upper_bound,source\n"
                "degree-diameter-11-2,106,,a\ndegree-diameter-11-2,,120,b\n"
                "degree-diameter-11-2,108,119,c\n"
                "degree-diameter-cayley-11-2,,99,d\n")
        self.assertEqual(watch.literature_records(data), {PAIR: Bounds(108, 119)})
        with self.assertRaises(ValueError):
            watch.literature_records(data.replace("upper_bound", "changed_header"))

    def test_certificate_sides_are_not_interchangeable(self):
        paths = [f"certificates/degree-diameter/degree-diameter-11-2-{s}.yml"
                 for s in ["lower-108", "upper-122", "upper-108"]]
        paths += ["certificates/degree-diameter-cayley/degree-diameter-11-2-upper-99.yml",
                  "certificates/degree-diameter/degree-diameter-11-2-upper-97.s6"]
        tree = {"truncated": False, "tree": [{"path": p} for p in paths]}
        self.assertEqual(watch.certificate_records(tree), {PAIR: Bounds(108, 108)})
        with self.assertRaises(ValueError):
            watch.certificate_records(dict(tree, truncated=True))

    def test_optimality_belongs_to_the_digits_not_to_the_cell_colour_or_star(self):
        text = LEGEND + cell(3, 2, "10", "<B>", "</B>") + cell(4, 2, "<b>15</b>")
        text += cell(13, 2, "<b>&lowast;</b> 1 62") + cell(11, 2, "108", "<b>label</b>")
        text += cell(8, 2, "<strong>5</strong>7") + cell(3, 4, "<strong>38</strong>")
        self.assertEqual(watch.table_records(text), {
            (3, 2): Bounds(10, 10), (4, 2): Bounds(15, 15), (13, 2): Bounds(162),
            PAIR: Bounds(108), (8, 2): Bounds(57), (3, 4): Bounds(38, 38)})
        with self.assertRaises(ValueError):
            watch.table_records(text.replace("are optimal", "are recent"))


class Verdicts(unittest.TestCase):
    def test_both_directions_and_non_settling_improvements(self):
        cases = [
            (Bounds(108, 119), Bounds(108, 122), Bounds(108), 0, "UNCHANGED"),
            (Bounds(108, 109), Bounds(108, 110), Bounds(108), 0, "UNCHANGED"),
            (Bounds(108, 119), Bounds(110, 122), Bounds(108), 1, "MOVED"),
            (Bounds(108, 119), Bounds(108, 122), Bounds(110), 1, "MOVED"),
            (Bounds(106, 108), Bounds(108, 122), Bounds(108), 1, "OPTIMAL"),
            (Bounds(108, 119), Bounds(None, 108), Bounds(108), 1, "OPTIMAL"),
            (Bounds(108, 119), Bounds(108, 122), Bounds(108, 108), 1, "OPTIMAL"),
            (Bounds(108, 119), Bounds(108, 122), Bounds(110, 110), 1, "MOVED"),
        ]
        for lit, cert, tab, expected, status in cases:
            with self.subTest(lit=lit, cert=cert, tab=tab):
                rc, out = compare(lit, cert, tab)
                self.assertEqual(rc, expected)
                self.assertTrue(out.startswith(status + " "), out)
                if tab == Bounds(110, 110):
                    self.assertIn("no successor", out)

    def test_contradiction_is_not_a_settlement_in_either_direction(self):
        for lit, tab in [(Bounds(108, 107), Bounds(108)), (Bounds(108, 108), Bounds(109))]:
            rc, out = compare(lit, Bounds(), tab)
            self.assertEqual(rc, 2)
            self.assertTrue(out.startswith("CONFLICT "), out)
            self.assertIn("0 of 1 thresholds appear settled", out)

    def test_missing_evidence_cannot_go_green_or_hide_an_unrelated_signal(self):
        for lit, tab in [(Bounds(106, 119), Bounds(106)), (Bounds(108), Bounds(108)),
                         (Bounds(108, 119), None)]:
            rc, out = compare(lit, Bounds(), tab)
            self.assertEqual(rc, 2)
            self.assertIn("INCOMPLETE", out)
        rc, out = compare(Bounds(108, 108), Bounds(), None)
        self.assertEqual(rc, 2)
        self.assertIn("OPTIMAL dd_11_2_gt_108", out)

    def test_withdrawn_predecessor_never_returns_even_if_successor_is_known(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            old, new = (p / f"dd_11_2_gt_{n}.toml" for n in (106, 108))
            old.write_text('level = "open"\n')
            new.write_text('level = "hard"\nstanding = "open"\n')
            self.assertEqual(watch.thresholds([new, old]), {PAIR: 108})
            new.write_text('level = "hard"\nstanding = "known"\n')
            self.assertEqual(watch.thresholds([old, new]), {})
            new.write_text('level = "open"\nwithdrawn = "Optimality confirmed elsewhere"\n')
            self.assertEqual(watch.thresholds([new, old]), {})
            new.write_text('level = "open"\nstanding = "typo"\n')
            with self.assertRaises(ValueError):
                watch.thresholds([new, old])

    def test_offline_cli_exit_codes_controls_and_partial_outage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "dd_11_2_gt_108.toml").write_text('level = "open"\n')
            csv_path, tree_path, table_path = (p / n for n in ("records.csv", "tree.json", "table.html"))
            # Petersen is the real positive control used at runtime; filler rows
            # exercise the format/coverage guard without contacting any host.
            data = [(3, 2, 10, 10), (11, 2, 108, 119)] + [(d, 3, 100, 120) for d in range(4, 23)]
            csv_path.write_text("constant,lower_bound,upper_bound\n" + "".join(
                f"degree-diameter-{d}-{k},{lo},{hi}\n" for d, k, lo, hi in data))
            paths = [f"certificates/degree-diameter/degree-diameter-{d}-{k}-{side}-{value}.yml"
                     for d, k, lo, hi in data for side, value in (("lower", lo), ("upper", hi))]
            tree_path.write_text(json.dumps({"truncated": False, "tree": [{"path": s} for s in paths]}))
            table = LEGEND + "".join(cell(d, k, f"<b>{lo}</b>" if lo == hi else str(lo))
                                     for d, k, lo, hi in data)
            argv = ["watch", "--registry", str(csv_path), "--tree", str(tree_path), "--table", str(table_path)]
            with patch.object(watch, "PROBLEMS", p), patch("sys.argv", argv):
                for markup, expected, marker in [(table, 0, "UNCHANGED"),
                        (table.replace(">108</a>", "><b>108</b></a>"), 1, "OPTIMAL"),
                        (table.replace(">108</a>", ">109</a>"), 1, "MOVED"),
                        (table.replace("<b>10</b>", "10"), 2, "INCOMPLETE Comellas")]:
                    table_path.write_text(markup)
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        self.assertEqual(watch.main(), expected, out.getvalue())
                    self.assertIn(marker, out.getvalue())
                table_path.write_text(table.replace(">108</a>", "><b>108</b></a>"))
                tree_path.write_text('{"truncated": true, "tree": []}')
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(watch.main(), 2)
                self.assertIn("INCOMPLETE registry certificates", out.getvalue())
                self.assertIn("OPTIMAL dd_11_2_gt_108", out.getvalue())


class ReviewIssues(unittest.TestCase):
    def test_create_repeat_add_second_finding_then_correct_existing_issue(self):
        issues, writes = {}, []

        def fake(*args):
            if args[0] == "api":
                return json.dumps([list(issues.values())])
            op = args[1]
            body = args[args.index("--body") + 1].replace("\n", "\r\n") + "\r\n"
            if op == "create":
                number = len(issues) + 1
                issues[number] = {"number": number, "title": args[args.index("--title") + 1], "body": body}
            elif op == "edit":
                issues[int(args[2])]["body"] = body
            else:
                self.fail(op)
            writes.append(op)

        one = "MOVED dd_11_2_gt_108: a larger graph"
        two = "OPTIMAL dd_13_2_gt_162: matching upper bound"
        for day, lines in enumerate(([one], [one], [one, two], [two, one.replace("MOVED", "CONFLICT")]), 1):
            report("owner/repo", [f"Source check at 2026-12-0{day} 05:23 UTC", *lines],
                   run=fake, run_id=day)
        self.assertEqual(writes, ["create", "create", "edit"])
        self.assertIn("do not change standing", issues[1]["body"])
        self.assertIn("2026-12-04 05:23 UTC](https://github.com/owner/repo/actions/runs/4)", issues[1]["body"])
        self.assertIn("without a successor", issues[2]["body"])
        self.assertIn("actions/runs/3)", issues[2]["body"])

    def test_no_issues_for_clean_runs_or_unavailable_sources_alone(self):
        report("owner/repo", ["UNCHANGED dd_11_2_gt_108: 108..119",
               "INCOMPLETE Comellas: unavailable"], run=lambda *a: self.fail(a))
