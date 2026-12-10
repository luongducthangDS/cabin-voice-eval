"""Baseline định tuyến intent tiếng Việt, đánh giá theo câu giữ riêng."""
import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from .core import tokens
from .io import records, string

DATA = Path(__file__).resolve().parents[1] / "examples"


def dataset(path):
    rows = []
    for n, obj in records(path):
        if not string(obj.get("text")) or not tokens(obj["text"]) or not string(obj.get("intent")):
            raise ValueError(f"{path}, L{n}: cần text và intent")
        rows.append((obj["text"], obj["intent"]))
    if not rows:
        raise ValueError("Bộ câu trống")
    return rows


def features(sentence):
    words = tokens(sentence)
    return Counter(words + [" ".join(pair) for pair in zip(words, words[1:])])


class TfidfRouter:
    def __init__(self, train):
        term_docs = Counter()
        for text, _ in train:
            term_docs.update(features(text).keys())
        self.idf = {t: math.log((1 + len(train)) / (1 + df)) + 1 for t, df in term_docs.items()}
        groups = defaultdict(Counter)
        for text, intent in train:
            groups[intent].update(self.vector(text))
        self.centers = {k: self.normalize(v) for k, v in groups.items()}

    @staticmethod
    def normalize(vector):
        norm = math.sqrt(sum(v * v for v in vector.values()))
        return {t: v / norm for t, v in vector.items()} if norm else {}

    def vector(self, text):
        return self.normalize({t: n * self.idf[t] for t, n in features(text).items() if t in self.idf})

    def predict(self, text):
        vector = self.vector(text)
        scores = {label: sum(weight * center.get(t, 0) for t, weight in vector.items())
                  for label, center in self.centers.items()}
        best = max(sorted(scores), key=scores.get)
        return best if scores[best] > 0 else "unknown"



# Khớp trọn câu để giữ phạm vi phủ định và bỏ qua lệnh được nhắc trong câu khác.
_STOP_MUSIC = re.compile(
    r"(?:(?:bạn|làm ơn|vui lòng) )?"
    r"(?P<cancel>đừng |không |hủy lệnh |bỏ lệnh )?"
    r"tắt (?:nhạc|bài hát)(?: đang phát)?"
    r"(?: (?:đi|nhé|giúp (?:tôi|mình)|được không))?"
)


class IntentRouter(TfidfRouter):
    def predict(self, text):
        command = _STOP_MUSIC.fullmatch(" ".join(tokens(text)))
        if command:
            intent = "media.cancel" if command["cancel"] else "media.pause"
            if intent in self.centers:
                return intent
        return super().predict(text)


def score(train, test):
    train_text = {tuple(tokens(t)) for t, _ in train}
    test_text = {tuple(tokens(t)) for t, _ in test}
    if train_text & test_text or len(test_text) != len(test) or len(train_text) != len(train):
        raise ValueError("Trùng câu sau chuẩn hóa trong hoặc giữa hai tập")
    labels = sorted({label for _, label in train})
    if set(labels) != {label for _, label in test}:
        raise ValueError("Hai tập cần cùng các intent")
    router = IntentRouter(train)
    predictions = [(text, gold, router.predict(text)) for text, gold in test]
    counts = Counter((gold, pred) for _, gold, pred in predictions)
    majority = Counter(label for _, label in train).most_common(1)[0][0]
    f1 = {}
    for label in labels:
        true = counts[label, label]
        support = sum(n for (g, _), n in counts.items() if g == label)
        predicted = sum(n for (_, p), n in counts.items() if p == label)
        f1[label] = 2 * true / (support + predicted)
    return dict(train=len(train), test=len(test), correct=sum(counts[k, k] for k in labels),
                majority_correct=sum(g == majority for _, g in test),
                macro_f1=sum(f1.values()) / len(f1), per_intent_f1=f1,
                errors=[dict(text=t, gold=g, predicted=p) for t, g, p in predictions if g != p])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=DATA / "intent_train.jsonl")
    parser.add_argument("--test", type=Path, default=DATA / "intent_test.jsonl")
    parser.add_argument("--predict", help="Chạy router trên một câu nhập tự do")
    args = parser.parse_args()
    try:
        train = dataset(args.train)
        if args.predict is not None:
            print(IntentRouter(train).predict(args.predict))
        else:
            print(json.dumps(score(train, dataset(args.test)), ensure_ascii=True, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
