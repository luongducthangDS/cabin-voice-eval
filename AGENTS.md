@AGENTS.md

## 2026-12-10 · ASR tiếng Việt trên audio thật

- Đã chạy whisper.cpp CPU v1.8.2 với Base Q5_1 trên 36 WAV VKYC, cùng 12 speaker cho ba lệnh. Mã, nguồn, kết quả và lệnh replay ở `docs/AUDIO.md` và `benchmarks/vkyc-base/REPORT.md`.
- Router nhận diện lệnh tắt nhạc và phủ định. Chạy lại đúng 36 transcript: intent câu chuẩn 24→36, intent ASR 8→9, PASS đầu vào 3→4. Còn 30 FAIL (27 sai intent, 3 mất từ hành động dù intent đúng), 2 REVIEW. WER 77/96. Baseline dùng `--tfidf-only`, kết quả mới trong `benchmarks/vkyc-base/router-fix/`, 19 test pass. Chưa có bằng chứng thực thi, hiển thị hoặc loa trên xe.
- Chạy lại bằng `python -m cabin_eval.audio_eval` với manifest và hypotheses đã lưu. WAV, model, JSON gốc của decoder ở `runs/`. Dùng `scripts/prepare_vkyc.py` để dựng lại tập mẫu.

- PhoWhisper Small Q5_1 hoàn tất trên đúng 36 WAV với router 1115b50. WER 29/96, intent đúng 26/36, 21 PASS, 14 FAIL, 1 REVIEW. Trong 30 FAIL của Base, 16 sang PASS, 13 vẫn FAIL, 1 sang REVIEW. Một PASS cũ thành FAIL. Báo cáo và cách chạy ở `benchmarks/vkyc-phowhisper-small/`. Backlog Jira chuẩn bị trong `docs/jira/backlog.csv`.
