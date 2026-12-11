"""Đổi bản xuất sự kiện của thiết bị sang trace QC, giữ số dòng nguồn."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .io import load_cases, load_trace, records

EVENTS = {"turn.open": "start", "asr.final": "asr", "intent.selected": "intent",
          "action.applied": "action", "display.observed": "display",
          "speaker.observed": "playback", "turn.closed": "end"}


def convert(cases_path, observations, out):
    cases = load_cases(cases_path)
    with TemporaryDirectory(dir=out.parent) as scratch:
        staged = Path(scratch) / "trace.jsonl"
        previous = 0
        with staged.open("w", encoding="utf-8") as target:
            for line, obs in records(observations):
                event = obs.get("event")
                if not isinstance(event, str) or event not in EVENTS:
                    raise ValueError(f"{observations}, L{line}: event chưa khai báo")
                row = dict(id=obs.get("turn_id"), kind=EVENTS[event])
                if row["kind"] not in ("start", "end"):
                    row["value"] = obs.get("value")
                target.write("\n" * (line - previous - 1))
                target.write(json.dumps(row, ensure_ascii=False) + "\n")
                previous = line
        if not previous:
            raise ValueError("Tệp quan sát rỗng")
        load_trace(staged, cases)
        with out.open("xb") as target:
            target.write(staged.read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cases", "observations", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    convert(args.cases, args.observations, args.out)
