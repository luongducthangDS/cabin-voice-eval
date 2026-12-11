import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import wave

from cabin_eval import record_cabin as recorder
from cabin_eval.io import load_cases


class RecorderTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        recorder.write_plan(self.root, "S01", "vị trí cố định", "mic", ["quiet", "fan"])

    def test_balanced_plan(self):
        rows = list(load_cases(self.root / "plan.jsonl").values())
        self.assertEqual(len(rows), 36)
        first, second = rows[:18], rows[18:]
        self.assertEqual([x["command"] for x in first], [x["command"] for x in reversed(second)])
        self.assertEqual(len({x["intent"] for x in first}), 6)
        self.assertEqual(len({x["wav"] for x in rows}), 36)
        intents = {x["command"]: x["intent"] for x in first}
        self.assertEqual(intents["Tắt nhạc"], "media.pause")
        self.assertEqual(intents["Đừng tắt nhạc"], "media.cancel")
        with self.assertRaises(FileExistsError):
            recorder.write_plan(self.root, "S02", "mic 2", "mic", ["rain"])

    @patch.object(recorder.windows_mic, "query_format")
    @patch.object(recorder, "choose_device", return_value=(0, "mic"))
    def test_retry_quit_resume(self, choose, query):
        def session(pcm, keys):
            with patch.object(recorder.windows_mic, "capture", side_effect=pcm), \
                 patch("builtins.input", side_effect=keys), patch("builtins.print"):
                return recorder.record_session(self.root)
        quiet, rejected, accepted = (b"\x00\x00" * 80000, b"\x10\x00" * 80000, b"\x20\x00" * 80000)
        self.assertFalse(session([quiet, rejected, accepted], ["", "", "R", "", "S", "Q"]))
        first = self.root / "wav/B1-P01.wav"
        with wave.open(str(first), "rb") as wav:
            self.assertEqual(wav.getparams()[:4], (1, 2, 16000, 80000))
            self.assertEqual(wav.readframes(80000), accepted)
        frozen = first.read_bytes()
        self.assertFalse(session([rejected], ["", "S", "Q"]))
        self.assertEqual(first.read_bytes(), frozen)
        self.assertTrue((self.root / "wav/B1-P02.wav").exists())
        self.assertEqual(len(list((self.root / "wav").glob("*.wav"))), 2)

    def test_compare_requires_complete_session(self):
        with patch.object(recorder, "transcribe") as decoder:
            with self.assertRaises(FileNotFoundError):
                recorder.run_models(self.root, self.root)
            decoder.assert_not_called()
        self.assertFalse((self.root / "test.jsonl").exists())

    def test_changed_wav_cannot_reuse_frozen_manifest(self):
        plan = self.root / "plan.jsonl"
        row = next(iter(load_cases(plan).values()))
        row["wav"] = "one.wav"
        plan.write_text(json.dumps(row) + "\n", encoding="utf-8")
        for byte in (1, 2):
            with wave.open(str(self.root / "one.wav"), "wb") as wav:
                wav.setparams((1, 2, 16000, 0, "NONE", ""))
                wav.writeframes(bytes([byte, 0]) * 100)
            if byte == 1:
                with self.assertRaises(FileNotFoundError):
                    recorder.run_models(self.root, self.root)
            else:
                with self.assertRaisesRegex(ValueError, "Dữ liệu đã đổi"):
                    recorder.run_models(self.root, self.root)
