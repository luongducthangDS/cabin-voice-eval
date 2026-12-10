"""Chấm trace JSONL hoặc chạy bộ demo đi kèm."""
import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

from .core import benchmark, evaluate
from .io import load_cases, load_labels, load_reviews, load_trace
from .report import summary, write_report

DEMO = Path(__file__).resolve().parents[1] / "examples"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--gold", type=Path, help="Nhãn chuẩn để đo bộ chấm")
    parser.add_argument("--reviews", type=Path, help="Quyết định human review JSONL")
    parser.add_argument("--out", type=Path, help="Thư mục kết quả mới")
    parser.add_argument("--check-gold", action="store_true", help="Trả mã 1 nếu lệch gold")
    args = parser.parse_args(argv)
    if bool(args.cases) != bool(args.trace):
        parser.error("--cases và --trace đi cùng nhau")
    cases_path = args.cases or DEMO / "cases.jsonl"
    trace_path = args.trace or DEMO / "trace.jsonl"
    gold_path = args.gold or (DEMO / "gold.jsonl" if not args.cases else None)
    if args.check_gold and not gold_path:
        parser.error("--check-gold cần nhãn gold")
    try:
        cases = load_cases(cases_path)
        events = load_trace(trace_path, cases)
        reviews = load_reviews(args.reviews, cases) if args.reviews else {}
        rows = []
        for key, case in cases.items():
            row = evaluate(case, events[key])
            row["expected"] = {k: case[k] for k in ("intent", "actions", "replies")}
            if key in reviews:
                row["review"] = {k: reviews[key][k] for k in ("reviewer", "decision", "reason")}
            row["final"] = reviews[key]["decision"] if key in reviews else row["verdict"]
            rows.append(row)
        paths = {"cases": cases_path, "trace": trace_path, "gold": gold_path, "reviews": args.reviews}
        data = dict(schema="cabin-eval/1", summary=summary(rows), results=rows,
                    sha256={k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in paths.items() if v})
        if gold_path:
            data["benchmark"] = benchmark(rows, load_labels(gold_path, cases))
        folder = args.out or Path("runs") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        write_report(folder, data)
        print(json.dumps(data["summary"], ensure_ascii=True))
        print(folder / "report.html")
        if args.check_gold and data["benchmark"]["verdict"]["correct"] != len(rows):
            return 1
        return 0
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
