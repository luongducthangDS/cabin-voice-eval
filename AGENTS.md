@AGENTS.md

## 2026-12-11 · Jira và thu bằng chứng cabin

- Board thực tế tại https://cabin-voice-eval.atlassian.net/jira/software/projects/KAN/boards/1. Bảy ticket dự án là KAN-4 đến KAN-10. KAN-1 đến KAN-3 là thẻ mẫu của Jira. Bốn ticket Done gồm KAN-4, KAN-5, KAN-6 và bug KAN-10.
- KAN-7 có `Thu-am-cabin.cmd` trên Windows, bộ 18 câu cho 6 intent × 2 điều kiện và hướng dẫn `docs/THU_AM_KAN7.md`. Thu WaveIn 16 kHz mono PCM16, nghe/thu lại, tiếp tục sau khi dừng. Mỗi người một phiên test, mặc định `runs/cabin-01`. Sau clip thứ 36, Enter chạy Base và PhoWhisper trên cùng manifest đã kiểm hash. Công cụ đã liệt kê 3 thiết bị và kiểm hỗ trợ định dạng trên máy. Đã giải mã mới bằng cả hai model trên 3 WAV VKYC (smoke trong `runs/kan7-smoke-vkyc`), 30 unit test pass. Còn thiếu bản thu trực tiếp trong cabin và kết quả so model của phiên đó. Bộ thu và dữ liệu công khai kiểm thử không thay thế nghiệm thu thực địa.
- KAN-8 có bộ đổi sự kiện giữ ID, số dòng nguồn và trace cụt. Replay bốn lượt mô phỏng ra 2 PASS, 1 FAIL do bộ điều khiển ghi 25 thay vì 23 độ, 1 REVIEW do trace cụt. Còn thiếu quan sát từ thiết bị thật.
- KAN-9 có bộ câu mới và CLI xuất phiếu mù, đối chiếu bất đồng và ma trận trên lượt đồng thuận. Còn thiếu hai phiếu chấm độc lập. Quy trình trong `docs/CABIN.md`, liên kết Jira trong `docs/TASKS.md`.
- Đã chạy 26 unit test, CLI replay và `--check-gold` cho 22 fixture cũ. Đặt đầu ra mới cho mỗi lần chạy và lưu WAV, phiếu, trace thực địa trong `runs/`.

## 2026-12-10 · ASR tiếng Việt trên audio thật

- Đã chạy whisper.cpp CPU v1.8.2 với Base Q5_1 trên 36 WAV VKYC, cùng 12 speaker cho ba lệnh. Mã, nguồn, kết quả và lệnh replay ở `docs/AUDIO.md` và `benchmarks/vkyc-base/REPORT.md`.
- Router nhận diện lệnh tắt nhạc và phủ định. Chạy lại đúng 36 transcript: intent câu chuẩn 24→36, intent ASR 8→9, PASS đầu vào 3→4. Còn 30 FAIL (27 sai intent, 3 mất từ hành động dù intent đúng), 2 REVIEW. WER 77/96. Baseline dùng `--tfidf-only`, kết quả mới trong `benchmarks/vkyc-base/router-fix/`, 19 test pass. Chưa có bằng chứng thực thi, hiển thị hoặc loa trên xe.
- Chạy lại bằng `python -m cabin_eval.audio_eval` với manifest và hypotheses đã lưu. WAV, model, JSON gốc của decoder ở `runs/`. Dùng `scripts/prepare_vkyc.py` để dựng lại tập mẫu.

- PhoWhisper Small Q5_1 hoàn tất trên đúng 36 WAV với router d6322ef. WER 29/96, intent đúng 26/36, 21 PASS, 14 FAIL, 1 REVIEW. Trong 30 FAIL của Base, 16 sang PASS, 13 vẫn FAIL, 1 sang REVIEW. Một PASS cũ thành FAIL. Báo cáo và cách chạy ở `benchmarks/vkyc-phowhisper-small/`. Backlog Jira chuẩn bị trong `docs/jira/backlog.csv`.
