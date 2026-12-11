import json
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from cabin_eval.blind_review import compare, packet
from cabin_eval.cabin_manifest import build
from cabin_eval.core import evaluate
from cabin_eval.evidence import convert
from cabin_eval.io import load_cases, load_trace, records
from cabin_eval.transcribe import sha


EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "cabin"
CASES = EXAMPLES / "cases.jsonl"
BENCH = EXAMPLES / "bench-observations.jsonl"


def write_rows(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


class FieldworkTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = self.root / "plan.jsonl"
        self.rows = list(load_cases(EXAMPLES / "plan.template.jsonl").values())
        for i, row in enumerate(self.rows, 1):
            row.update(wav=f"{i}.wav", microphone="test mic", noise="fixture")
            with wave.open(str(self.root / row["wav"]), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", ""))
                wav.writeframes(bytes([i, 0]) * 160)
        write_rows(self.plan, self.rows)
        self.out = self.root / "output.jsonl"

    def test_split_and_relocated_paths(self):
        folder = self.root / "manifests"
        folder.mkdir()
        out = folder / "test.jsonl"
        self.assertEqual(build(self.plan, "test", out), 2)
        selected = load_cases(out)
        self.assertEqual(set(selected), {"C03", "C04"})
        for row in selected.values():
            self.assertEqual(sha(folder / row["wav"]), row["sha256"])
        with self.assertRaises(FileExistsError):
            build(self.plan, "test", out)

    def test_reject_leakage_bad_metadata_and_hash_before_export(self):
        for replacement in ({"speaker": " s01 "}, {"wav": "1.wav"}, {"sha256": "bad"}, {"noise": None}):
            with self.subTest(replacement=replacement):
                rows = self.rows.copy()
                rows[-1] = dict(rows[-1], **replacement)
                write_rows(self.plan, rows)
                with self.assertRaises(ValueError):
                    build(self.plan, "dev", self.out)
                self.assertFalse(self.out.exists())

    def test_truncated_wav(self):
        wav = self.root / self.rows[-1]["wav"]
        wav.write_bytes(wav.read_bytes()[:-10])
        with self.assertRaisesRegex(ValueError, "bị cắt"):
            build(self.plan, "test", self.out)

    def test_bench_evidence_and_source_lines(self):
        convert(CASES, BENCH, self.out)
        spec = load_cases(CASES)
        groups = load_trace(self.out, spec)
        results = {k: evaluate(v, groups[k]) for k, v in spec.items()}
        self.assertEqual([r["verdict"] for r in results.values()], ["PASS", "PASS", "FAIL", "REVIEW"])
        bad = next(c for c in results["C03"]["checks"] if c["status"] == "FAIL")
        original = dict(records(BENCH))
        self.assertEqual(original[bad["lines"][0]]["value"], "temp=25")
        self.assertNotIn("end", [e["kind"] for e in groups["C04"]])

    def test_reject_unknown_event_and_invalid_order(self):
        raw = self.root / "raw.jsonl"
        for names in (["action.requested"], ["turn.closed", "turn.open"]):
            write_rows(raw, [dict(turn_id="C01", event=n) for n in names])
            with self.assertRaises(ValueError):
                convert(CASES, raw, self.out)
            self.assertFalse(self.out.exists())

    def test_agreement_is_blind_and_excludes_disagreements(self):
        convert(CASES, BENCH, self.out)
        a, b = self.root / "a.jsonl", self.root / "b.jsonl"
        packet(CASES, self.out, a)
        rows = [row for _, row in records(a)]
        self.assertTrue(all(not r["gold"] and "verdict" not in r for r in rows))
        for r, label in zip(rows, ("PASS", "PASS", "FAIL", "REVIEW")):
            r.update(gold=label, reviewer="A", reason="test")
        write_rows(a, rows)
        with self.assertRaises(ValueError):
            compare(CASES, self.out, a, a)
        for row in rows:
            row["reviewer"] = "B"
        rows[1]["gold"] = "REVIEW"
        write_rows(b, reversed(rows))
        report = compare(CASES, self.out, a, b)
        self.assertEqual(report["agreed"], 3)
        self.assertEqual(set(report["disagreement"]), {"C02"})
        self.assertEqual(report["agreed_scores"]["correct"], 3)
        write_rows(b, rows[:-1])
        with self.assertRaises(ValueError):
            compare(CASES, self.out, a, b)
        self.out.write_bytes(self.out.read_bytes() + b"\n")
        write_rows(b, rows)
        with self.assertRaises(ValueError):
            compare(CASES, self.out, a, b)
