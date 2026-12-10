import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cabin_eval.compare_asr import compare
from cabin_eval.nlu import DATA


class CompareAsrTests(unittest.TestCase):
    def test_counts_rescues_even_when_total_pass_does_not_change(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)

            def file(name, rows):
                path = root / name
                path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
                return path

            cases = file("cases", [dict(id=k, sha256=k, command="tắt nhạc", intent="media.pause",
                                         actions=["media=paused"], replies=["Đã dừng"])
                                   for k in ("a", "b")])
            baseline = file("base", [dict(id="b", audio_sha256="b", text="tắt nhạc"),
                                     dict(id="a", audio_sha256="a", text="")])
            candidate = file("new", [dict(id="a", audio_sha256="a", text="tắt nhạc"),
                                     dict(id="b", audio_sha256="b", text="")])
            report = compare(cases, baseline, candidate, DATA / "intent_train.jsonl")
            self.assertEqual(report["input_transitions"]["FAIL"]["PASS"], 1)
            self.assertEqual(report["input_transitions"]["PASS"]["FAIL"], 1)
            self.assertEqual(report["candidate"]["wer"], 0.5)
            self.assertEqual(report["baseline"]["input_verdicts"], report["candidate"]["input_verdicts"])
