"""Chạy whisper.cpp trên WAV PCM16 mono 16 kHz, giữ bằng chứng từng clip."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import wave

from .io import load_cases


def sha(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def transcribe(manifest, cli, model, out, *, no_timestamps=False):
    cases = load_cases(manifest)
    cli, model = cli.resolve(strict=True), model.resolve(strict=True)
    settings = dict(engine="whisper.cpp", cli_sha256=sha(cli), model_sha256=sha(model),
                    language="vi", threads=4, gpu=False)
    if no_timestamps:
        settings["no_timestamps"] = True
    out.mkdir(parents=True, exist_ok=True)
    signature = dict(**settings, manifest_sha256=sha(manifest))
    signature_path = out / "settings.json"
    if signature_path.exists():
        if json.loads(signature_path.read_text(encoding="utf-8")) != signature:
            raise ValueError("Thư mục này chứa lần chạy có đầu vào khác")
    elif any(out.iterdir()):
        raise ValueError("Thư mục đầu ra đã chứa tệp của lần chạy khác")
    else:
        signature_path.write_text(json.dumps(signature, indent=2), encoding="utf-8")
    rows = []
    for i, (key, case) in enumerate(cases.items(), 1):
        wav = manifest.parent / case["wav"]
        digest = sha(wav)
        if digest != case["sha256"]:
            raise ValueError(f"Hash audio lệch cho {key}")
        with wave.open(str(wav), "rb") as w:
            if (w.getsampwidth(), w.getnchannels(), w.getframerate()) != (2, 1, 16000):
                raise ValueError(f"{key}: cần WAV PCM 16-bit mono 16 kHz")
            duration = w.getnframes() / w.getframerate()
        prefix = out / f"clip-{i:04d}"
        raw = prefix.with_suffix(".json")
        if not raw.exists():
            with TemporaryDirectory(dir=out) as scratch:
                temp = Path(scratch) / "result"
                cmd = [str(cli), "-m", str(model), "-l", "vi", "-ng", "-t", "4",
                       "-oj", "-of", str(temp), "-f", str(wav)]
                if no_timestamps:
                    cmd.append("-nt")
                proc = subprocess.run(cmd, capture_output=True, timeout=180)
                if proc.returncode:
                    detail = proc.stderr.decode("utf-8", errors="replace")[-1200:]
                    raise RuntimeError(f"{key}: whisper-cli ({proc.returncode}) {detail}")
                temp.with_suffix(".json").replace(raw)
        doc = json.loads(raw.read_text(encoding="utf-8-sig"))
        transcript = " ".join(s["text"].strip() for s in doc["transcription"]).strip()
        rows.append(dict(id=key, text=transcript, audio_sha256=digest, seconds=duration,
                         raw_file=raw.name, raw_sha256=sha(raw)))
        print(f"{i}/{len(cases)} {key}", flush=True)
    with TemporaryDirectory(dir=out) as scratch:
        tmp = Path(scratch) / "hypotheses.tmp"
        tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        tmp.replace(out / "hypotheses.jsonl")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest", "cli", "model", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--no-timestamps", action="store_true", help="Tắt timestamp khi giải mã PhoWhisper")
    args = p.parse_args()
    transcribe(args.manifest, args.cli, args.model, args.out, no_timestamps=args.no_timestamps)
