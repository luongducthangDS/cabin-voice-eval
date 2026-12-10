"""Đọc hợp đồng JSONL v1. Số dòng tính cả dòng trống."""
import json
from pathlib import Path

from .core import tokens


def records(path):
    with Path(path).open(encoding="utf-8-sig") as source:
        for line, raw in enumerate(source, 1):
            if raw.strip():
                try:
                    obj = json.loads(raw)
                    if not isinstance(obj, dict):
                        raise ValueError("cần một object")
                except ValueError as exc:
                    raise ValueError(f"{path}, L{line}: {exc}") from exc
                yield line, obj


def string(value):
    return isinstance(value, str) and bool(value.strip())


def unique_rows(path, validate):
    items = {}
    for line, obj in records(path):
        key = obj.get("id")
        if not string(key) or key in items or not validate(obj):
            raise ValueError(f"{path}, L{line}: ID trùng hoặc nội dung sai schema")
        items[key] = obj
    if not items:
        raise ValueError(f"{path}: tệp trống")
    return items


def load_cases(path):
    def valid(obj):
        return (string(obj.get("command")) and bool(tokens(obj["command"]))
                and string(obj.get("intent")) and isinstance(obj.get("actions"), list)
                and all(string(v) for v in obj["actions"])
                and isinstance(obj.get("replies"), list) and bool(obj["replies"])
                and all(string(v) and tokens(v) for v in obj["replies"]))
    return unique_rows(path, valid)


def load_trace(path, cases):
    grouped = {key: [] for key in cases}
    singleton = {"start", "asr", "intent", "end"}
    kinds = singleton | {"action", "display", "playback"}
    seen = {key: set() for key in cases}
    for line, obj in records(path):
        key, kind = obj.get("id"), obj.get("kind")
        if not string(key) or key not in cases or not string(kind) or kind not in kinds:
            raise ValueError(f"{path}, L{line}: ID hoặc sự kiện chưa khai báo")
        previous = seen[key]
        if "end" in previous or (kind == "start" and previous) or (kind in singleton and kind in previous):
            raise ValueError(f"{path}, L{line}: sai ranh giới lượt hoặc trùng sự kiện")
        if kind not in {"start", "end"} and not string(obj.get("value")):
            raise ValueError(f"{path}, L{line}: thiếu value")
        previous.add(kind)
        grouped[key].append(dict(kind=kind, value="" if kind in {"start", "end"} else obj["value"], line=line))
    return grouped


def load_labels(path, cases):
    rows = unique_rows(path, lambda r: r.get("gold") in ("PASS", "FAIL", "REVIEW"))
    if rows.keys() != cases.keys():
        raise ValueError("Gold và bộ ca cần cùng tập ID")
    return {k: r["gold"] for k, r in rows.items()}


def load_reviews(path, cases):
    def valid(r):
        return (r.get("decision") in ("PASS", "FAIL", "N/A")
                and string(r.get("reviewer")) and string(r.get("reason")))
    rows = unique_rows(path, valid)
    if not rows.keys() <= cases.keys():
        raise ValueError("Review tham chiếu ID ngoài bộ ca")
    return rows
