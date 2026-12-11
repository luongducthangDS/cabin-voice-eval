"""Thu từng câu qua micro Windows và chạy cặp model trên cùng phiên."""
import argparse
from array import array
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4
import wave

from . import windows_mic
from .cabin_manifest import build
from .compare_asr import compare
from .io import load_cases
from .nlu import DATA
from .transcribe import sha, transcribe

ROOT = DATA.parent
PROMPTS = DATA / "cabin" / "reading-list.jsonl"
DEFAULT_SESSION = ROOT / "runs" / "cabin-01"


def ask(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value


@contextmanager
def session_lock(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".session.lock").open("a+b") as handle:
        handle.seek(0)
        if sys.platform == "win32":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield  # Closing the handle also releases its lock after an interruption.


def write_plan(folder, speaker, mic, device_name, conditions):
    prompts = list(load_cases(PROMPTS).values())
    rows = []
    for n, noise in enumerate(conditions, 1):
        for case in prompts if n == 1 else reversed(prompts):
            key = f"B{n}-{case['id']}"
            rows.append(dict(case, id=key, prompt_id=case["id"], block=n, speaker=speaker,
                             microphone=mic, device=device_name, noise=noise, split="test",
                             wav=f"wav/{key}.wav"))
    path = folder / "plan.jsonl"
    with TemporaryDirectory(dir=folder) as temp:
        staged = Path(temp) / "plan.jsonl"
        staged.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                          encoding="utf-8")
        if path.exists():
            raise FileExistsError(path)
        staged.replace(path)


def choose_device():
    items = windows_mic.devices()
    if not items:
        raise OSError("Windows chưa thấy micro. Kiểm tra Settings > Sound > Input.")
    for number, name in items.items():
        print(f"{number}. {name}")
    while True:
        answer = ask("Chọn số micro: ")
        if answer.isdecimal() and int(answer) in items:
            return int(answer), items[int(answer)]


def record_session(folder):
    plan = folder / "plan.jsonl"
    if plan.exists():
        rows = list(load_cases(plan).values())
        if all((folder / row["wav"]).is_file() for row in rows):
            return True
    index, name = choose_device()
    windows_mic.query_format(index)
    if not plan.exists():
        speaker = ask("Mã người nói (ví dụ S01): ")
        mic = ask("Micro đặt ở đâu, cách miệng khoảng bao xa? ")
        quiet = ask("Điều kiện lượt 1 (ví dụ xe đỗ, kính đóng, quạt tắt): ")
        noisy = ask("Điều kiện lượt 2 (ví dụ xe đỗ, kính đóng, quạt mức 3): ")
        write_plan(folder, speaker, mic, name, [quiet, noisy])
    rows = list(load_cases(plan).values())
    if any(row["device"] != name for row in rows):
        raise ValueError("Phiên này dùng micro khác. Chọn đúng micro hoặc dùng --session mới.")
    print(f"Người nói {rows[0]['speaker']} · {rows[0]['microphone']}")
    (folder / "wav").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=folder) as temp:
        preview = Path(temp) / "take.wav"
        for i, row in enumerate(rows, 1):
            target = folder / row["wav"]
            if target.exists():
                continue
            print(f"\n{i}/{len(rows)} · {row['id']} · {row['noise']}\n   {row['command']}")
            while True:
                if input("Chỉnh cabin theo mô tả. Enter để thu, Q để nghỉ: ").strip().upper() == "Q":
                    return False
                pcm = windows_mic.capture(index)
                samples = array("h", pcm)
                peak = max(abs(s) for s in samples)
                if peak == 0:
                    print("Clip toàn số 0. Kiểm tra micro và thu lại.")
                    continue
                clipped = sum(s in (-32768, 32767) for s in samples)
                print(f"Mức đỉnh {peak / 32768:.0%}, {clipped} mẫu chạm ngưỡng.")
                with wave.open(str(preview), "wb") as output:
                    output.setparams((1, 2, 16000, 0, "NONE", ""))
                    output.writeframes(pcm)
                while True:
                    choice = ask("L nghe lại · S lưu nếu đúng câu · R thu lại · Q nghỉ: ").upper()
                    if choice == "L":
                        import winsound
                        winsound.PlaySound(str(preview), winsound.SND_FILENAME)
                    if choice == "Q":
                        return False
                    if choice in ("S", "R"):
                        break
                if choice == "S":
                    preview.replace(target)
                    break
    return True


def run_models(folder, assets):
    plan = folder / "plan.jsonl"
    manifest = folder / "test.jsonl"
    # Stay in the same directory so relative WAV paths survive the atomic rename.
    staged = folder / f".manifest-{uuid4().hex}.jsonl"
    try:
        build(plan, "test", staged)
        if manifest.exists() and staged.read_bytes() != manifest.read_bytes():
            raise ValueError("Dữ liệu đã đổi sau khi chốt manifest. Dùng thư mục phiên mới.")
        staged.replace(manifest)
    finally:
        staged.unlink(missing_ok=True)
    cli = assets / "whisper" / "Release" / "whisper-cli.exe"
    for tag, filename, published, no_time in (
        ("base", "base.bin", "vkyc-base", False),
        ("pho-small", "ggml-phowhisper-small-q5_1.bin", "vkyc-phowhisper-small", True),
    ):
        model = assets / filename
        expected = json.loads((ROOT / "benchmarks" / published / "settings.json").read_text("utf-8"))
        if sha(model) != expected["model_sha256"] or sha(cli) != expected["cli_sha256"]:
            raise ValueError(f"{tag}: SHA-256 của decoder hoặc model khác benchmark")
        print(f"Chạy {tag}", flush=True)
        transcribe(manifest, cli, model, folder / tag, no_timestamps=no_time)
    result = compare(manifest, folder / "base/hypotheses.jsonl", folder / "pho-small/hypotheses.jsonl",
                     DATA / "intent_train.jsonl")
    with TemporaryDirectory(dir=folder) as temp:
        report = Path(temp) / "comparison.json"
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report.replace(folder / report.name)
    for label in ("baseline", "candidate"):
        row = result[label]
        print(f"{label}: WER {row['wer']:.1%}, intent {row['intent_correct']}/{row['clips']}, "
              f"PASS {row['input_verdicts']['PASS']}")
    print("FAIL → PASS:", result["input_transitions"]["FAIL"]["PASS"])
    print(folder / "comparison.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("record", "compare", "devices"), nargs="?", default="record")
    parser.add_argument("--session", type=Path, default=DEFAULT_SESSION)
    parser.add_argument("--assets", type=Path, default=ROOT / "runs/audio-input")
    args = parser.parse_args()
    if args.action == "devices":
        for n, name in windows_mic.devices().items():
            try:
                windows_mic.query_format(n)
                status = "hỗ trợ PCM16 mono 16 kHz"
            except OSError as exc:
                status = str(exc)
            print(f"{n}. {name} — {status}")
        return
    folder = args.session.resolve()
    with session_lock(folder):
        if args.action == "record":
            if not record_session(folder):
                print(f"Đã dừng. Mở lại cùng phiên để thu tiếp: {folder}")
                return
            if input("Đã đủ clip. Enter để chạy hai model, Q để chạy sau: ").strip().upper() == "Q":
                return
        run_models(folder, args.assets.resolve())


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nĐã dừng. Các clip đã lưu vẫn có thể dùng tiếp.")
    except (OSError, ValueError, RuntimeError, wave.Error) as exc:
        sys.exit(f"Lỗi: {exc}")
