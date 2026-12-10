# PhoWhisper Small so với Whisper Base trên 36 WAV

**16/30 ca FAIL của Whisper Base chuyển thành PASS** với PhoWhisper Small Q5_1. Hai model nhận cùng 36 WAV từ 12 người nói và được chấm bằng router đã sửa ở commit `1115b50`. WER giảm 50 điểm phần trăm. Số intent đúng tăng thêm 17.

| Chỉ số | Whisper Base Q5_1 | PhoWhisper Small Q5_1 |
|---|---:|---:|
| WER tính theo tiếng | 77/96 (80,2%) | 29/96 (30,2%) |
| Transcript khớp sau chuẩn hóa | 3/36 | 16/36 |
| Intent đúng | 9/36 (25,0%) | 26/36 (72,2%) |
| Test đầu vào PASS / FAIL / REVIEW | 4 / 30 / 2 | 21 / 14 / 1 |

| Whisper Base ↓ / PhoWhisper → | PASS | FAIL | REVIEW |
|---|---:|---:|---:|
| PASS | 3 | 1 | 0 |
| FAIL | 16 | 13 | 1 |
| REVIEW | 2 | 0 | 0 |

Ở clip `mo_dieu_hoa-201`, Base chép “Mỡ đi vừa.” và định tuyến sang chỉnh quạt. PhoWhisper chép “mở điều hòa.” và ca chuyển thành PASS. Chiều ngược lại xảy ra ở `tat_nhac-073`: Base chép đúng “Tắt nhạc”, PhoWhisper nghe thành “tách nhạc.” và router trả `media.cancel`. Do đó trong 14 ca FAIL của PhoWhisper có 13 ca đã FAIL với Base và một ca mới.

Bộ này chỉ gồm ba câu lệnh ngắn lặp qua 12 người nói. Kết quả PASS ở đây đo khâu tiếng nói và hiểu lệnh. Muốn kết luận toàn lượt trên xe cần thêm bằng chứng thực thi, hiển thị và loa. Cả hai lượt chạy dùng cùng CLI, CPU 4 luồng và ngôn ngữ tiếng Việt. PhoWhisper bật tùy chọn giải mã không timestamp theo cấu hình dành cho model.

[Xem đủ 36 cặp transcript, intent và kết quả QC](comparison.json) · [Chạy lại từ WAV hoặc transcript](REPLAY.md) · [Model gốc của VinAI](https://huggingface.co/vinai/PhoWhisper-small)
