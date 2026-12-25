import tempfile
import unittest
from pathlib import Path

from tokest import store


class StoreRoundtripTest(unittest.TestCase):
    def test_models_stay_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "runs.db"
            conn = store.connect(db)
            rows = [("docs/a.md", 8), ("docs/b.md", 4)]
            store.record_run(conn, "chars4", Path("docs"), rows)
            store.record_run(conn, "words", Path("docs"), rows)
            conn.close()
            conn = store.connect(db)
            self.assertEqual(
                store.totals_by_model(conn), [("chars4", 12), ("words", 12)]
            )
            conn.close()
