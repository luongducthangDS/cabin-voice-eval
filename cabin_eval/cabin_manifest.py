"""Kiểm tra kế hoạch thu và xuất một split dùng được trực tiếp với transcribe."""
import argparse
import json
import os
from pathlib import Path
import wave

from .io import load_cases, string
from .transcribe import sha


def build(plan, split, out):
    rows = load_cases(plan)
    speakers = {}
    clips = {}
    selected = []
    for key, row in rows.items():
        if not all(string(row.get(k)) for k in ("speaker", "microphone", "noise", "wav")):
            raise ValueError(f"{key}: thiếu speaker, microphone, noise hoặc wav")
        partition = row.get("split")
        if partition not in ("dev", "test"):
            raise ValueError(f"{key}: split phải là dev hoặc test")
        speaker = row["speaker"].strip().casefold()
        if speakers.setdefault(speaker, partition) != partition:
            raise ValueError(f"{key}: người nói xuất hiện ở cả dev và test")
        path = (plan.parent / row["wav"]).resolve(strict=True)
        digest = sha(path)
        if "sha256" in row and row["sha256"] != digest:
            raise ValueError(f"{key}: hash WAV lệch")
        if digest in clips:
            raise ValueError(f"{key}: trùng WAV với {clips[digest]}")
        clips[digest] = key
        with wave.open(str(path), "rb") as stream:
            if (stream.getnchannels(), stream.getsampwidth(), stream.getframerate()) != (1, 2, 16000):
                raise ValueError(f"{key}: cần WAV PCM16 mono 16 kHz")
            frames = stream.getnframes()
            if not frames or len(stream.readframes(frames)) != frames * 2:
                raise ValueError(f"{key}: WAV trống hoặc bị cắt")
        if partition == split:
            try:
                wav = os.path.relpath(path, out.parent)
            except ValueError:  # Windows paths on separate drives
                wav = str(path)
            selected.append(dict(row, wav=Path(wav).as_posix(), sha256=digest))
    if not selected:
        raise ValueError(f"Kế hoạch không có clip cho split {split}")
    with out.open("x", encoding="utf-8") as target:
        for row in selected:
            target.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(selected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--split", required=True, choices=("dev", "test"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(build(args.plan, args.split, args.out), "WAV")
