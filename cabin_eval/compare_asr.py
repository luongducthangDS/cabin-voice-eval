"""So hai bộ transcript trên cùng WAV, router và bộ chấm đầu vào."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .audio_eval import measure
from .io import load_cases, unique_rows
from .nlu import DATA, IntentRouter, dataset


def compare(manifest, baseline, candidate, train):
    cases = load_cases(manifest)
    router = IntentRouter(dataset(train))

    def evaluate_file(path):
        hyps = unique_rows(path, lambda row: isinstance(row.get("text"), str))
        return measure(cases, hyps, router)

    before, after = evaluate_file(baseline), evaluate_file(candidate)
    verdicts = ("PASS", "FAIL", "REVIEW")
    matrix = {v: dict.fromkeys(verdicts, 0) for v in verdicts}
    old_by_id = {row["id"]: row for row in before["rows"]}
    clips = []
    for new in after["rows"]:
        old = old_by_id[new["id"]]
        old_verdict = old["asr"]["input_verdict"]
        new_verdict = new["asr"]["input_verdict"]
        matrix[old_verdict][new_verdict] += 1
        clips.append(dict(id=new["id"], reference=new["reference"], gold=new["gold"],
                          old_text=old["transcript"], new_text=new["transcript"],
                          old_edits=old["edits"], new_edits=new["edits"],
                          old_intent=old["asr"]["intent"], new_intent=new["asr"]["intent"],
                          before=old_verdict, after=new_verdict))

    def summary(run):
        verdict_counts = Counter(r["asr"]["input_verdict"] for r in run["rows"])
        return dict(clips=run["clips"], words=run["words"], edits=run["edits"],
                    wer=run["wer"], intent_correct=run["correct_asr"], exact=run["exact"],
                    input_verdicts={v: verdict_counts[v] for v in verdicts})

    return dict(baseline=summary(before), candidate=summary(after),
                input_transitions=matrix, clips=clips)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "baseline", "candidate", "out"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--train", type=Path, default=DATA / "intent_train.jsonl")
    args = p.parse_args()
    result = compare(args.manifest, args.baseline, args.candidate, args.train)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, ensure_ascii=False, indent=2)
        output.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k != "clips"}, indent=2))
