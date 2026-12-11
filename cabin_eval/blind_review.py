"""Xuất phiếu chấm mù và so nhãn độc lập với bộ chấm theo ID."""
import argparse
import json
from pathlib import Path

from .core import benchmark, evaluate
from .io import load_cases, load_trace, string, unique_rows
from .transcribe import sha

VERDICTS = ("PASS", "FAIL", "REVIEW")


def packet(cases, trace, out):
    spec = load_cases(cases)
    events = load_trace(trace, spec)
    source = {"cases": sha(cases), "trace": sha(trace)}
    with out.open("x", encoding="utf-8") as target:
        for key, case in spec.items():
            row = {field: case[field] for field in ("id", "command", "intent", "actions", "replies")}
            row.update(context=case.get("context", ""), observations=events[key], source=source,
                       reviewer="", gold="", reason="")
            target.write(json.dumps(row, ensure_ascii=False) + "\n")


def compare(cases, trace, first, second):
    spec = load_cases(cases)
    events = load_trace(trace, spec)
    source = {"cases": sha(cases), "trace": sha(trace)}
    raters = []
    names = []
    for path in (first, second):
        labels = unique_rows(path, lambda r: r.get("gold") in VERDICTS and
                             string(r.get("reason")) and string(r.get("reviewer")) and
                             r.get("source") == source)
        if labels.keys() != spec.keys():
            raise ValueError(f"{path}: cần chấm đủ cùng bộ ID")
        identities = {r["reviewer"].strip().casefold() for r in labels.values()}
        if len(identities) != 1 or identities.intersection(names):
            raise ValueError("Mỗi phiếu cần một mã người chấm riêng biệt")
        names.append(identities.pop())
        raters.append(labels)
    agreed = {}
    differences = {}
    for key in spec:
        a, b = (ratings[key]["gold"] for ratings in raters)
        if a == b:
            agreed[key] = a
        else:
            differences[key] = dict(zip(names, (a, b)))
    scores = benchmark([evaluate(spec[key], events[key]) for key in agreed], agreed)
    return dict(total=len(spec), agreed=len(agreed), reviewers=names,
                disagreement=differences, agreed_scores=scores["verdict"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name in ("packet", "compare"):
        sub = commands.add_parser(name)
        for arg in ("cases", "trace", "out") if name == "packet" else ("cases", "trace", "first", "second", "out"):
            sub.add_argument("--" + arg, type=Path, required=True)
    args = cli.parse_args()
    if args.command == "packet":
        packet(args.cases, args.trace, args.out)
    else:
        report = compare(args.cases, args.trace, args.first, args.second)
        with args.out.open("x", encoding="utf-8") as target:
            json.dump(report, target, ensure_ascii=False, indent=2)
