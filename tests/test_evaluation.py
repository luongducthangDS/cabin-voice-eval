import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from cabin_eval.__main__ import DEMO, main
from cabin_eval.core import edits, evaluate, tokens
from cabin_eval.io import load_cases, load_trace
from cabin_eval.nlu import IntentRouter, dataset, score


class TestEvaluation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cases = load_cases(DEMO / "cases.jsonl")

    def invoke(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(list(map(str, args)))

    def test_normalization_and_wer(self):
        self.assertEqual(tokens("TẮT, đèn!"), ["tắt", "đèn"])
        self.assertEqual(edits(["đừng", "bật", "nhạc"], ["bật", "nhạc"]), 1)
        self.assertEqual(edits(["tắt"], ["bật", "nhạc"]), 2)

    def test_gold_and_report(self):
        out = self.root / "round"
        self.assertEqual(self.invoke("--out", out, "--check-gold"), 0)
        report = json.loads((out / "results.json").read_text(encoding="utf8"))
        self.assertEqual(report["benchmark"]["baseline"]["missed_as_pass"], 10)
        self.assertEqual(report["summary"]["asr_observed"], 20)
        rows = {r["id"]: r for r in report["results"]}
        self.assertEqual(rows["V18"]["verdict"], "REVIEW")
        check = next(c for c in rows["V08"]["checks"] if c["status"] == "FAIL")
        line, = check["lines"]
        raw = (DEMO / "trace.jsonl").read_text(encoding="utf8").splitlines()
        self.assertEqual(json.loads(raw[line-1])["value"], "temp=32")
        self.assertIn(f'id="L{line}"', (out / "report.html").read_text(encoding="utf8"))
        self.assertEqual(self.invoke("--out", out), 2)

    def test_empty_trace(self):
        trace = self.root / "empty"
        trace.touch()
        out = self.root / "round"
        self.assertEqual(self.invoke("--cases", DEMO/"cases.jsonl", "--trace", trace, "--out", out), 0)
        data = json.loads((out / "results.json").read_text(encoding="utf8"))
        self.assertEqual(data["summary"]["auto"], {"REVIEW": 22})
        self.assertIsNone(data["summary"]["wer"])
        self.assertNotIn("benchmark", data)

    def test_gold_mismatch_returns_one(self):
        gold = self.root / "labels"
        gold.write_text((DEMO/"gold.jsonl").read_text(encoding="utf8").replace('"PASS"', '"FAIL"', 1),
                        encoding="utf8")
        self.assertEqual(self.invoke("--gold", gold, "--check-gold", "--out", self.root/"out"), 1)

    def test_review_preserves_automatic_evidence(self):
        out = self.root / "round"
        self.assertEqual(self.invoke("--reviews", DEMO/"review.sample.jsonl", "--out", out), 0)
        data = json.loads((out / "results.json").read_text(encoding="utf8"))
        row = next(r for r in data["results"] if r["id"] == "V18")
        self.assertEqual((row["final"], row["verdict"]), ("N/A", "REVIEW"))
        self.assertEqual(data["benchmark"]["verdict"]["correct"], 22)

    def test_broken_input_reports_line(self):
        path = self.root / "trace"
        for bad in ['{"id":"V01","kind":"unknown"}', '{"id":"-","kind":"start"}',
                    '{"id":"V01","kind":"asr","value":123}', '{',
                    '{"id":"V01","kind":"start"}']:
            with self.subTest(bad=bad):
                path.write_text('{"id":"V01","kind":"start"}\n' + bad, encoding="utf8")
                with self.assertRaisesRegex(ValueError, 'L2'):
                    load_trace(path, self.cases)

    def test_partial_positive_error_takes_priority(self):
        events = load_trace(DEMO/"trace.jsonl", self.cases)
        row = evaluate(self.cases["V19"], events["V19"])
        self.assertEqual(row["verdict"], "FAIL")
        self.assertIn("REVIEW", {c["status"] for c in row["checks"]})

    def test_lexically_unrelated_asr_needs_review(self):
        events = load_trace(DEMO/"trace.jsonl", self.cases)["V05"]
        next(e for e in events if e["kind"] == "asr")["value"] = "chào buổi sáng"
        self.assertEqual(evaluate(self.cases["V05"], events)["verdict"], "REVIEW")

    def test_unseen_words_and_splits(self):
        train = dataset(DEMO/"intent_train.jsonl")
        test = dataset(DEMO/"intent_test.jsonl")
        self.assertEqual(IntentRouter(train).predict("xyzzy"), "unknown")
        with self.assertRaises(ValueError):
            score(train, test + [train[0]])
        report = score(train, test)
        self.assertEqual((report["correct"], report["test"]), (14, 18))
        self.assertEqual(report["majority_correct"], 3)


if __name__ == "__main__":
    unittest.main()
