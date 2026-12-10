@AGENTS.md

## 2026-12-10 · ASR tiếng Việt trên audio thật

- Đã chạy whisper.cpp CPU v1.8.2 với Base Q5_1 trên 36 WAV VKYC, cùng 12 speaker cho ba lệnh. Mã, nguồn, kết quả và lệnh replay ở `docs/AUDIO.md` và `benchmarks/vkyc-base/REPORT.md`.
- WER 77/96, intent đúng 24/36 → 8/36; 19 test đầu vào PASS → FAIL, 2 PASS → REVIEW. Router có lỗi sẵn với “tắt nhạc”. Chưa có bằng chứng thực thi, hiển thị hoặc loa trên xe.
- Chạy lại bằng `python -m cabin_eval.audio_eval` với manifest và hypotheses đã lưu. WAV, model, JSON gốc của decoder ở `runs/`. Dùng `scripts/prepare_vkyc.py` để dựng lại tập mẫu.
