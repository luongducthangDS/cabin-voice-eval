"""Chấm từng lượt bằng bằng chứng quan sát được trong trace."""
import re
import unicodedata
from collections import Counter


def tokens(text):
    text = unicodedata.normalize("NFC", text).casefold()
    return re.findall(r"[^\W_]+", text, re.UNICODE)


def edits(reference, actual):
    """Khoảng cách Levenshtein trên từ, dùng một hàng bộ nhớ."""
    row = list(range(len(actual) + 1))
    for i, word in enumerate(reference, 1):
        previous = row
        row = [i]
        for j, candidate in enumerate(actual, 1):
            row.append(min(row[-1] + 1, previous[j] + 1,
                           previous[j - 1] + (word != candidate)))
    return row[-1]


def evaluate(case, events):
    by_kind = {}
    for event in events:
        by_kind.setdefault(event["kind"], []).append(event)
    checks = []
    complete = bool(by_kind.get("start") and by_kind.get("end"))
    bounds = [e["line"] for e in events if e["kind"] in {"start", "end"}]

    def check(stage, status, message, lines):
        checks.append(dict(stage=stage, status=status, message=message, lines=lines))

    def compare(kind, predicate, note):
        observed = by_kind.get(kind, [])
        if observed:
            ok = all(predicate(e["value"]) for e in observed)
            check(kind, "PASS" if ok else "FAIL", note, [e["line"] for e in observed])
        else:
            check(kind, "FAIL" if complete else "REVIEW", "Thiếu sự kiện " + kind, bounds)

    check("capture", "PASS" if complete else "REVIEW",
          "Đủ mốc đầu/cuối" if complete else "Trace thiếu mốc đầu hoặc cuối", bounds)
    ref = tokens(case["command"])
    heard = by_kind.get("asr", [])
    distance = edits(ref, tokens(heard[0]["value"])) if heard else None
    # WER là chỉ số chẩn đoán. Quy tắc dưới đây bảo vệ các từ đổi nghĩa lệnh.
    critical = {"bật", "tắt", "tăng", "giảm", "mở", "đóng", "đừng", "không", "hủy"}
    compare("asr", lambda s: [w for w in tokens(s) if w in critical] ==
            [w for w in ref if w in critical], "Đối chiếu từ hành động và phủ định")
    if distance is not None and distance / len(ref) > 0.5:
        check("asr_alignment", "REVIEW", "Hơn nửa số từ lệch, cần nghe lại",
              [heard[0]["line"]])
    compare("intent", lambda s: s == case["intent"], "Đối chiếu intent")
    actions = by_kind.get("action", [])
    actual = [e["value"] for e in actions]
    if actual == case["actions"]:
        action_status = "PASS" if complete else "REVIEW"
    elif not complete and actual == case["actions"][:len(actual)]:
        action_status = "REVIEW"
    else:
        action_status = "FAIL"
    check("action", action_status, "Đối chiếu thứ tự, giá trị và số lần thực thi",
          [e["line"] for e in actions] or bounds)
    alternatives = [tokens(s) for s in case["replies"]]
    for kind in ("display", "playback"):
        compare(kind, lambda s: tokens(s) in alternatives, "Đối chiếu câu trả lời được chấp nhận")
    statuses = {c["status"] for c in checks}
    verdict = "FAIL" if "FAIL" in statuses else "REVIEW" if "REVIEW" in statuses else "PASS"
    baseline = "PASS" if any(tokens(e["value"]) in alternatives
                             for e in by_kind.get("display", [])) else "FAIL"
    return dict(id=case["id"], command=case["command"], verdict=verdict,
                baseline=baseline, checks=checks, events=events,
                word_errors=distance, reference_words=len(ref))


def benchmark(rows, labels):
    scores = {}
    for key in ("baseline", "verdict"):
        matrix = Counter((labels[r["id"]], r[key]) for r in rows)
        fails = sum(n for (gold, _), n in matrix.items() if gold == "FAIL")
        scores[key] = dict(correct=sum(n for (g, p), n in matrix.items() if g == p),
                           cases=len(rows), gold_fails=fails, caught=matrix["FAIL", "FAIL"],
                           missed_as_pass=matrix["FAIL", "PASS"],
                           confusion={g: {p: matrix[g, p] for p in ("PASS", "FAIL", "REVIEW")}
                                      for g in ("PASS", "FAIL", "REVIEW")})
    return scores
