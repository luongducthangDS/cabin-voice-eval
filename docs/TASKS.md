# Phần phát triển tiếp

Theo dõi trên [board Cabin Voice Eval](https://cabin-voice-eval.atlassian.net/jira/software/projects/KAN/boards/1). Bốn ticket đã nghiệm thu gồm KAN-4 (replay), KAN-5 (Whisper Base), KAN-6 (so PhoWhisper Small) và KAN-10 (lỗi router).

| Ticket | Phần đã chạy | Điều kiện để đóng |
|---|---|---|
| [KAN-7](https://cabin-voice-eval.atlassian.net/browse/KAN-7) | [Bộ thu Windows, 18 câu × 2 điều kiện và runner hai model](THU_AM_KAN7.md). Đã thử cả hai decoder trên WAV VKYC. | Thu phiên cabin, so WER, intent và các ca đổi verdict trên cùng WAV mới. |
| [KAN-8](https://cabin-voice-eval.atlassian.net/browse/KAN-8) | Replay bốn lượt mô phỏng, giữ được dòng nguồn của từng kết luận. | Có bản xuất quan sát từ thiết bị với ca đúng, lệch giá trị và mất kết nối. |
| [KAN-9](https://cabin-voice-eval.atlassian.net/browse/KAN-9) | Có bộ câu mới, phiếu chấm mù và lệnh so bất đồng theo ID. | Hai người chốt nhãn độc lập và xuất ma trận trên tập đồng thuận. |

Lệnh chạy và quy ước bằng chứng trong [hướng dẫn thực địa](CABIN.md).
