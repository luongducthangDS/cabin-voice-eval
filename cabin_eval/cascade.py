"""So cùng router trên câu chuẩn và câu ASR của từng lượt đã thu được."""
import argparse
import json

from .__main__ import DEMO
from .core import edits, tokens
from .io import load_cases, load_trace
from .nlu import IntentRouter, dataset


def compare(cases, trace, router):
    rows = []
    missing = []
    for key, case in cases.items():
        heard = next((e for e in trace[key] if e["kind"] == "asr"), None)
        if heard is None:
            missing.append(key)
            continue
        gold = case["intent"]
        ref = tokens(case["command"])
        clean = router.predict(case["command"])
        noisy = router.predict(heard["value"])
        rows.append(dict(id=key, line=heard["line"], expected=gold, reference_intent=clean,
                         asr_intent=noisy, edits=edits(ref, tokens(heard["value"])), words=len(ref)))
    return dict(paired=len(rows), missing=missing,
                correct_reference=sum(r["reference_intent"] == r["expected"] for r in rows),
                correct_asr=sum(r["asr_intent"] == r["expected"] for r in rows),
                lost=[r["id"] for r in rows if r["reference_intent"] == r["expected"] != r["asr_intent"]],
                recovered=[r["id"] for r in rows if r["asr_intent"] == r["expected"] != r["reference_intent"]],
                rows=rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--train", default=DEMO / "intent_train.jsonl")
    p.add_argument("--cases", default=DEMO / "cases.jsonl")
    p.add_argument("--trace", default=DEMO / "trace.jsonl")
    args = p.parse_args()
    try:
        cases = load_cases(args.cases)
        report = compare(cases, load_trace(args.trace, cases), IntentRouter(dataset(args.train)))
        print(json.dumps(report, ensure_ascii=True, indent=2))
    except (OSError, ValueError) as exc:
        p.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
