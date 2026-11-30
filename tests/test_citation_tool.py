import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools/check_citations.py"


class CitationToolTest(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                              capture_output=True, text=True, timeout=20)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)
        self.ledger = self.work / "ledger.json"
        self.ledger.write_text(json.dumps({"version": 1, "sources": [
            {"id": 1, "url": "https://a.example/x", "title": "X", "accessed": "2026-11-30"},
            {"id": 2, "url": "https://b.example/y", "title": "Y", "accessed": "2026-11-30"},
        ]}), encoding="utf-8")
        self.doc = self.work / "doc.md"

    def test_verify_accepts_exact_citations_and_rejects_unknown(self):
        self.doc.write_text("A claim[1] and another[2][1].\n", encoding="utf-8")
        self.assertEqual(self.run_tool("verify", self.doc, self.ledger).returncode, 0)
        self.doc.write_text("A claim[3].\n", encoding="utf-8")
        failed = self.run_tool("verify", self.doc, self.ledger)
        self.assertEqual(failed.returncode, 1)
        self.assertIn("unknown ids", failed.stderr)

    def test_strict_demands_every_source_be_cited(self):
        self.doc.write_text("One source[1].\n", encoding="utf-8")
        loose = self.run_tool("verify", self.doc, self.ledger)
        strict = self.run_tool("verify", self.doc, self.ledger, "--strict")
        self.assertEqual(loose.returncode, 0)
        self.assertEqual(strict.returncode, 1)
        self.assertIn("never cited", strict.stderr)

    def test_merge_assigns_ids_and_skips_duplicates(self):
        rows = self.work / "new.jsonl"
        rows.write_text("\n".join([
            json.dumps({"url": "https://c.example/z", "title": "Z", "date": "2026-11-30"}),
            json.dumps({"url": "https://a.example/x"}),
            json.dumps({"url": "not-a-url"}),
        ]) + "\n", encoding="utf-8")
        result = self.run_tool("merge", self.ledger, rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.ledger.read_text(encoding="utf-8"))
        self.assertEqual([row["id"] for row in data["sources"]], [1, 2, 3])
        self.assertEqual(json.loads(result.stdout), {"added": 1, "skipped": 2, "total": 3})

    def test_render_lists_sorted_markdown(self):
        block = self.run_tool("render", self.ledger)
        self.assertEqual(block.returncode, 0)
        self.assertRegex(block.stdout, r"\[1\] X <https://a.example/x> \(accessed 2026-11-30\)")
        self.assertLess(block.stdout.index("[1]"), block.stdout.index("[2]"))


if __name__ == "__main__":
    unittest.main()
