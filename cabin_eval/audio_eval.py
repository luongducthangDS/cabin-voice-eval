"""Đo tác động ASR trên cùng clip, cố định router và quy tắc QC."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .core import edits, evaluate, tokens
from .io import load_cases, unique_rows
from .nlu import DATA, IntentRouter, TfidfRouter, dataset


def score_input(case, text, router):
    intent = router.predict(text)
    events = []
    if text.strip():
        events.append(dict(kind="asr", value=text, line=1))
    events.append(dict(kind="intent", value=intent, line=len(events) + 1))
    result = evaluate(case, events)
    checks = {c["stage"]: c["status"] for c in result["checks"]
              if c["stage"] in {"intent", "asr", "asr_alignment"}}
    if not text.strip():
        # Decoder completed with no words, unlike a missing or corrupt run.
        checks["asr"] = "FAIL"
    status = "FAIL" if "FAIL" in checks.values() else "REVIEW" if "REVIEW" in checks.values() else "PASS"
    return dict(intent=intent, tests=checks, input_verdict=status, trace_verdict=result["verdict"])


def measure(cases, hypotheses, router):
    if cases.keys() != hypotheses.keys():
        raise ValueError("Mỗi clip phải có đúng một kết quả ASR, kể cả kết quả rỗng")
    rows = []
    for key, case in cases.items():
        hyp = hypotheses[key]
        if not case.get("sha256") or hyp.get("audio_sha256") != case["sha256"]:
            raise ValueError(f"{key}: kết quả ASR thuộc audio khác")
        ref, text = case["command"], hyp["text"]
        clean, noisy = score_input(case, ref, router), score_input(case, text, router)
        rows.append(dict(id=key, reference=ref, transcript=text, gold=case["intent"],
                         reference_words=len(tokens(ref)), edits=edits(tokens(ref), tokens(text)),
                         clean=clean, asr=noisy))
    words = sum(r["reference_words"] for r in rows)
    errors = sum(r["edits"] for r in rows)
    def transitions(field):
        return dict(Counter(f'{r["clean"][field]} -> {r["asr"][field]}' for r in rows))
    return dict(clips=len(rows), empty=sum(not r["transcript"].strip() for r in rows),
                exact=sum(r["edits"] == 0 for r in rows), words=words, edits=errors, wer=errors/words,
                correct_reference=sum(r["clean"]["intent"] == r["gold"] for r in rows),
                correct_asr=sum(r["asr"]["intent"] == r["gold"] for r in rows),
                intent_lost=sum(r["clean"]["intent"] == r["gold"] != r["asr"]["intent"] for r in rows),
                intent_recovered=sum(r["asr"]["intent"] == r["gold"] != r["clean"]["intent"] for r in rows),
                intent_changed=sum(r["asr"]["intent"] != r["clean"]["intent"] for r in rows),
                input_transitions=transitions("input_verdict"), trace_transitions=transitions("trace_verdict"),
                rows=rows)


def jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def replay(manifest, hypotheses, train, out, *, tfidf_only=False):
    cases = load_cases(manifest)
    hyps = unique_rows(hypotheses, lambda r: isinstance(r.get("text"), str))
    router_type = TfidfRouter if tfidf_only else IntentRouter
    report = measure(cases, hyps, router_type(dataset(train)))
    out.mkdir(parents=True, exist_ok=False)
    (out / "impact.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    for arm, text_col in [("asr", "transcript"), ("clean", "reference")]:
        events = []
        for row in report["rows"]:
            if row[text_col].strip():
                events.append(dict(id=row["id"], kind="asr", value=row[text_col]))
            events.append(dict(id=row["id"], kind="intent", value=row[arm]["intent"]))
        jsonl(out / (arm + ".trace.jsonl"), events)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--hypotheses", type=Path, required=True)
    p.add_argument("--train", type=Path, default=DATA / "intent_train.jsonl")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--tfidf-only", action="store_true", help="Chạy lại baseline trước bản sửa lệnh nhạc")
    args = p.parse_args()
    report = replay(args.manifest, args.hypotheses, args.train, args.out, tfidf_only=args.tfidf_only)
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))
