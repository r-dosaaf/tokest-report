import json
import tempfile
import unittest
from pathlib import Path

from tokest import cli, estimator, store


class EstimatorTest(unittest.TestCase):
    def test_models_are_registered(self):
        self.assertIn("heuristic-v1", estimator.available_models())

    def test_empty_text_still_costs_one(self):
        for name in estimator.available_models():
            self.assertGreaterEqual(estimator.get_heuristic(name)(""), 1)

    def test_chars4_scales_with_length(self):
        fn = estimator.get_heuristic("chars4")
        self.assertLess(fn("short"), fn("a much longer body of text " * 4))

    def test_unknown_model_raises(self):
        with self.assertRaises(KeyError):
            estimator.get_heuristic("nope")


class StoreTest(unittest.TestCase):
    def test_record_and_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = store.connect(Path(tmp) / "runs.db")
            total = store.record_run(
                conn, "chars4", Path("docs"), [("a.md", 10), ("b.md", 5)]
            )
            self.assertEqual(total, 15)
            self.assertEqual(store.totals_by_model(conn), [("chars4", 15)])
            conn.close()

    def test_rerun_updates_instead_of_duplicating(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = store.connect(Path(tmp) / "runs.db")
            store.record_run(conn, "words", Path("docs"), [("a.md", 10)])
            store.record_run(conn, "words", Path("docs"), [("a.md", 12)])
            self.assertEqual(store.totals_by_model(conn), [("words", 12)])
            self.assertEqual(len(store.run_history(conn)), 2)
            conn.close()


class CliTest(unittest.TestCase):
    def test_collect_skips_cache_dirs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "keep.md").write_text("hello", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "skip.md").write_text("x", encoding="utf-8")
            self.assertEqual([p.name for p in cli.collect_files(root)], ["keep.md"])

    def test_report_shape(self):
        report = cli.build_report(Path("docs"), "chars4", [("docs/a.md", 8)])
        self.assertEqual(report["total"], 8)
        self.assertEqual(report["files"][0]["path"], "docs/a.md")
        self.assertEqual(json.loads(json.dumps(report))["model"], "chars4")

    def test_missing_path_exits_two(self):
        self.assertEqual(cli.main(["does-not-exist"]), 2)

    def test_unknown_model_exits_two(self):
        self.assertEqual(cli.main([".", "--model", "nope"]), 2)
