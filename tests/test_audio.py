import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cabin_eval.audio_eval import measure, replay
from cabin_eval.core import evaluate
from cabin_eval.io import load_cases, load_trace
from cabin_eval.nlu import DATA, IntentRouter, TfidfRouter, dataset


class AudioImpactTests(unittest.TestCase):
    def setUp(self):
        self.router = IntentRouter(dataset(DATA / "intent_train.jsonl"))
        self.case = dict(id="ac", command="mở điều hòa", intent="climate.power",
                         actions=["ac=on"], replies=["Đã bật"], sha256="ab")
        self.cases = {"ac": self.case}

    def run_asr(self, text):
        return measure(self.cases, {"ac": dict(text=text, audio_sha256="ab")}, self.router)

    def test_empty_is_scored_as_deletions(self):
        result = self.run_asr("")
        self.assertEqual((result["empty"], result["wer"], result["intent_lost"]), (1, 1, 1))
        self.assertEqual(result["input_transitions"], {"PASS -> FAIL": 1})

    def test_polarity_changes_verdict_while_intent_stays_correct(self):
        result = self.run_asr("tắt điều hòa")
        self.assertEqual(result["correct_asr"], 1)
        self.assertEqual(result["input_transitions"], {"PASS -> FAIL": 1})
        self.assertEqual(result["trace_transitions"], {"REVIEW -> FAIL": 1})

    def test_transcript_drift_with_correct_router_can_need_review(self):
        self.assertEqual(self.run_asr("mở điều hòa abc xyz")["input_transitions"], {"PASS -> REVIEW": 1})

    def test_baseline_failure_is_not_counted_as_asr_loss(self):
        self.router = TfidfRouter(dataset(DATA / "intent_train.jsonl"))
        self.case.update(command="tắt nhạc", intent="media.pause")
        result = self.run_asr("Tắt nhạc!")
        self.assertEqual(result["intent_lost"], 0)
        self.assertEqual(result["input_transitions"], {"FAIL -> FAIL": 1})

    def test_published_audio_benchmark_replays_offline(self):
        source = DATA.parent / "benchmarks" / "vkyc-base"
        for folder, baseline in [("result", True), ("router-fix", False)]:
            with self.subTest(folder=folder), TemporaryDirectory() as tmp:
                expected = json.loads((source / folder / "impact.json").read_text(encoding="utf-8"))
                actual = replay(source / "manifest.jsonl", source / "hypotheses.jsonl",
                                DATA / "intent_train.jsonl", Path(tmp) / "result", tfidf_only=baseline)
                self.assertEqual(actual, expected)

    def test_music_stop_and_cancellation(self):
        for text in ["TẮT NHẠC!", "bạn tắt bài hát đang phát được không", "tắt nhạc giúp mình"]:
            with self.subTest(text=text):
                self.assertEqual(self.router.predict(text), "media.pause")
        for text in ["đừng tắt nhạc", "hủy lệnh tắt nhạc", "không tắt bài hát nhé"]:
            with self.subTest(text=text):
                self.assertEqual(self.router.predict(text), "media.cancel")

    def test_music_rule_preserves_fallback(self):
        original = TfidfRouter(dataset(DATA / "intent_train.jsonl"))
        for text in ["tắt điều hòa", "tắc nhẹ", "bài hát tên tắt nhạc là gì"]:
            self.assertEqual(self.router.predict(text), original.predict(text))
        self.assertEqual(IntentRouter([("nhạc", "custom")]).predict("tắt nhạc"), "custom")

    def test_pairing(self):
        for hyps in ({}, {"ac": {"text": "", "audio_sha256": "cd"}}):
            with self.subTest(hyps=hyps), self.assertRaises(ValueError):
                measure(self.cases, hyps, self.router)

    def test_trace_can_be_replayed_and_keeps_downstream_unknown(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest, hyps = root/"cases", root/"hyp"
            manifest.write_text(json.dumps(self.case), encoding="utf-8")
            hyps.write_text(json.dumps(dict(id="ac", text="mở điều hòa", audio_sha256="ab")), encoding="utf-8")
            result = replay(manifest, hyps, DATA / "intent_train.jsonl", root/"result")
            events = load_trace(root/"result/asr.trace.jsonl", load_cases(manifest))["ac"]
            self.assertEqual(evaluate(self.case, events)["verdict"], "REVIEW")
            self.assertEqual(result["input_transitions"], {"PASS -> PASS": 1})
