"""Dependency-free checks for the workbook and its command-line interface."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent-harness"))
from cli_anything.papercard.core import review

SAMPLE = ROOT / "examples"


class ReviewTests(unittest.TestCase):
    def test_common_cases(self):
        fixtures = Path(__file__).with_name("review-cases.json")
        for case in json.loads(fixtures.read_text(encoding="utf-8")):
            with self.subTest(note=case["note"]):
                doc = {"title": "Test", "notes": [case["note"]]}
                result = review.evaluate(case["source"], doc)
                self.assertEqual(result["results"], [{"index": 1, **case["expect"]}])
                self.assertEqual(result["ok"], case["expect"]["status"] == "matched")

    def test_invalid_inputs(self):
        example = {"type": "result", "claim": "a", "quote": "a"}
        for patch in [{"line": True}, {"line": 0}, {"type": "unknown"}, {"quote": 3}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                review.evaluate("a", {"title": "Test", "notes": [{**example, **patch}]})
        for invalid in [{}, {"title": "x", "notes": []}, {"title": "", "notes": [example]}]:
            with self.assertRaises(ValueError):
                review.evaluate("a", invalid)
        with self.assertRaises(ValueError):
            review.evaluate("", {"title": "x", "notes": [example]})

    def test_reproducible_sample(self):
        doc = json.loads((SAMPLE / "notes.json").read_text(encoding="utf-8"))
        text = (SAMPLE / "example.txt").read_text(encoding="utf-8")
        self.assertTrue(doc["practice"])
        self.assertEqual(review.evaluate(text, doc)["matched"], 3)
        self.assertEqual(review.render(text, doc).encode(), (SAMPLE / "Review.html").read_bytes())

    def test_source_stays_text(self):
        text = '</script><img src="file:///example">&{{data}}'
        doc = {"title": text, "notes": [{"type": "result", "claim": text, "quote": text}]}
        html = review.render(text, doc)
        self.assertNotIn(text, html)
        self.assertNotIn("innerHTML", html)
        data = html.split('id="dataset" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(data), {"source": text, "document": doc})

    def test_script_works_from_any_directory(self):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/review.py"), "notes.json", "--source", "example.txt"],
            capture_output=True, text=True, cwd=SAMPLE, check=True,
        )
        self.assertEqual(json.loads(result.stdout)["matched"], 3)


if __name__ == "__main__":
    unittest.main()
