"""Chọn cùng người nói cho ba nhóm lệnh trước khi chạy ASR."""
import argparse
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

GROUPS = {
    "mo_dieu_hoa": ("mở điều hòa", "climate.power", "ac=on", "Đã bật điều hòa."),
    "tat_dieu_hoa": ("tắt điều hòa", "climate.power", "ac=off", "Đã tắt điều hòa."),
    "tat_nhac": ("tắt nhạc", "media.pause", "media=paused", "Đã dừng nhạc."),
}
BLOBS = {"mo_dieu_hoa": "75b88eec5c62f997c416dd3550c8e4ac6e5f7475",
         "tat_dieu_hoa": "895a119498d5445d88d07450774045ca3e8a3c89",
         "tat_nhac": "92b5d92f4fdea1677657b9c370c5d13e5c324b45"}


def rank(value):
    return hashlib.sha256(("cabin-v1/" + value).encode()).digest()


def prepare(archives, out, count):
    with ExitStack() as stack:
        groups = {}
        for group in GROUPS:
            path = archives / (group + ".zip")
            content = path.read_bytes()
            blob = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
            if blob != BLOBS[group]:
                raise ValueError(f"Sai phiên bản của {path}")
            archive = stack.enter_context(ZipFile(path))
            members = defaultdict(list)
            for member in archive.namelist():
                match = re.fullmatch(group + r"/(\d+)_([0-9a-f]+)\.wav", member)
                if match:
                    members[match[1]].append(member)
            groups[group] = (archive, members)
        shared = set.intersection(*(set(m) for _, m in groups.values()))
        if not 1 <= count <= len(shared):
            raise ValueError(f"Cần chọn từ 1 đến {len(shared)} người nói")
        speakers = sorted(shared, key=rank)[:count]
        out.mkdir(parents=True, exist_ok=False)
        with (out / "manifest.jsonl").open("w", encoding="utf-8") as dest:
            for group, (archive, members) in groups.items():
                command, intent, action, reply = GROUPS[group]
                for speaker in speakers:
                    member = min(members[speaker], key=rank)
                    key = f"{group}-{speaker}"
                    audio = archive.read(member)
                    (out / (key + ".wav")).write_bytes(audio)
                    row = dict(id=key, speaker=speaker, command=command, intent=intent,
                               actions=[action], replies=[reply], wav=key + ".wav", member=member,
                               sha256=hashlib.sha256(audio).hexdigest())
                    dest.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--speakers", type=int, default=12)
    args = parser.parse_args()
    prepare(args.archives, args.out, args.speakers)
