import unittest

from cabin_eval.__main__ import DEMO
from cabin_eval.cascade import compare
from cabin_eval.io import load_cases, load_trace
from cabin_eval.nlu import IntentRouter, dataset


class TestCascade(unittest.TestCase):
    def test_compares_same_turns_and_detects_changed_intent(self):
        cases = load_cases(DEMO / "cases.jsonl")
        events = load_trace(DEMO / "trace.jsonl", cases)
        router = IntentRouter(dataset(DEMO / "intent_train.jsonl"))
        before = compare(cases, events, router)
        self.assertEqual(before["paired"], 20)
        self.assertEqual(before["missing"], ["V18", "V22"])
        e = next(e for e in events["V01"] if e["kind"] == "asr")
        e["value"] = "tạm dừng bài hát"
        after = compare(cases, events, router)
        self.assertEqual(after["lost"], ["V01"])
        self.assertEqual(after["correct_asr"], before["correct_asr"] - 1)
        self.assertEqual(after["correct_reference"], before["correct_reference"])
